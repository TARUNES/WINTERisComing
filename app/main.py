"""ShopFloor Voice - FastAPI app (API + static front-end in one process).

Dialog state machine:
    diagnose -> (escalate | clarify | draft) -> correct* -> confirm -> commit
Writes (work order, part reservation, WhatsApp) happen ONLY on /confirm.
"""
from __future__ import annotations

import os
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import db
from .dialog import Draft, apply_correction, compose_reply, seed_draft
from .intent import extract
from .models import (ApproveIn, ConfirmIn, CorrectIn, DiagnoseIn, DraftIn,
                     KnowledgeIn)
from .notify import send_whatsapp
from .retrieval import RetrievalService
from .safety import assess

STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(title="ShopFloor Voice", version="1.0")

# In-memory session store (prototype only). A draft lives here until /confirm.
SESSIONS: dict[str, dict] = {}

conn = db.connect()
db.init_db(conn)
retriever = RetrievalService(conn)


def _confidence_threshold() -> float:
    try:
        return float(os.environ.get("CONFIDENCE_THRESHOLD", "0.6"))
    except ValueError:
        return 0.6


def _machine(machine_id: str | None):
    if not machine_id:
        return None
    row = conn.execute("SELECT * FROM machines WHERE id=?", (machine_id,)).fetchone()
    return dict(row) if row else None


# ----------------------------------------------------------------------------
# Core dialog: diagnose
# ----------------------------------------------------------------------------
@app.post("/diagnose")
def diagnose(body: DiagnoseIn):
    intent = extract(body.transcript, body.confidence)
    # Allow a resolved machine id (from a disambiguation answer) to override.
    if body.machine_id:
        intent.machine_id = body.machine_id
        intent.machine_type = body.machine_id.split("-")[0]

    machine = _machine(intent.machine_id)

    # 1) SAFETY first -------------------------------------------------------
    verdict = assess(intent, machine)
    if verdict.escalate:
        return {
            "action": "escalate",
            "reasons": verdict.reasons,
            "reply": ("Idhu safety issue. Naan supervisor ku udane flag "
                      "panren, machine la velai pannaadheenga. "
                      "A human supervisor has been alerted."),
            "intent": _intent_public(intent),
        }

    # 2) DISAMBIGUATE if machine unclear or transcript confidence low -------
    threshold = _confidence_threshold()
    if not intent.has_clear_machine or body.confidence < threshold:
        candidates = _candidate_machines(intent.machine_type)
        if len(candidates) != 1 or body.confidence < threshold:
            if candidates:
                opts = " ah, ".join(c["id"] for c in candidates[:2]) + " ah?"
                question = f"Enna machine? {opts}"
            else:
                question = "Enna machine sollunga? (eg CNC 3)"
            return {
                "action": "clarify",
                "question": question,
                "candidates": candidates,
                "intent": _intent_public(intent),
            }

    # 3) RETRIEVE + draft ---------------------------------------------------
    query = body.transcript
    matches = retriever.search(query, machine_type=intent.machine_type,
                               machine_id=intent.machine_id, top_k=3)
    if not matches:
        return {"action": "none",
                "reply": "Sorry, matching fix kidaikala. Supervisor ah koopdunga.",
                "intent": _intent_public(intent)}

    best = matches[0]
    part_stock, part_name = _part_info(best.doc.part_sku)
    reply = compose_reply(best, part_stock, part_name)
    draft = seed_draft(intent, best, conn)

    sid = body.session_id or uuid.uuid4().hex[:8]
    SESSIONS[sid] = {"draft": draft, "intent": _intent_public(intent)}

    return {
        "action": "diagnose",
        "session_id": sid,
        "reply": reply,
        "sources": [{"kind": m.doc.source and m.doc.kind, "source": m.doc.source,
                     "score": round(m.score, 3), "fix": m.doc.fix} for m in matches],
        "suggested_draft": draft.to_dict(),
        "intent": _intent_public(intent),
    }


# ----------------------------------------------------------------------------
# draft / correct / confirm
# ----------------------------------------------------------------------------
@app.post("/draft")
def make_draft(body: DraftIn):
    sess = _session(body.session_id)
    draft: Draft = sess["draft"]
    return {"action": "draft", "session_id": body.session_id,
            "read_back": draft.read_back(), "draft": draft.to_dict()}


@app.post("/correct")
def correct(body: CorrectIn):
    sess = _session(body.session_id)
    draft: Draft = sess["draft"]
    apply_correction(draft, body.correction, conn)
    return {"action": "correct", "session_id": body.session_id,
            "read_back": draft.read_back(), "draft": draft.to_dict()}


@app.post("/confirm")
def confirm(body: ConfirmIn):
    sess = _session(body.session_id)
    draft: Draft = sess["draft"]

    # 1) create work order
    created = datetime.now().isoformat(timespec="seconds")
    cur = conn.execute(
        "INSERT INTO work_orders (created_at, machine_id, symptom, priority, "
        "technician, part_sku, manual_page, status) VALUES (?,?,?,?,?,?,?,?)",
        (created, draft.machine_id, draft.symptom, draft.priority,
         draft.technician, draft.part_sku, draft.manual_page, "open"),
    )
    wo_id = cur.lastrowid

    # 2) reserve the spare part (decrement stock, bump reserved)
    reservation = None
    if draft.part_sku:
        part = conn.execute("SELECT * FROM parts WHERE sku=?",
                            (draft.part_sku,)).fetchone()
        if part and part["stock"] > 0:
            conn.execute(
                "UPDATE parts SET stock=stock-1, reserved=reserved+1 WHERE sku=?",
                (draft.part_sku,))
            reservation = {"sku": draft.part_sku, "name": draft.part_name,
                           "remaining": part["stock"] - 1}

    # 3) mark machine down + notify technician via WhatsApp (mock by default)
    conn.execute("UPDATE machines SET status='down', down_since=COALESCE(down_since,?) "
                 "WHERE id=? AND status!='down'", (created, draft.machine_id))
    conn.commit()

    notification = None
    if draft.technician:
        tech = conn.execute("SELECT * FROM technicians WHERE name=?",
                            (draft.technician,)).fetchone()
        if tech:
            body_msg = (f"WO#{wo_id} {draft.machine_id}: {draft.symptom} "
                        f"[{draft.priority}]. Fix: {draft.fix} "
                        f"(ref {draft.source}). Part: {draft.part_name or 'n/a'}.")
            notification = send_whatsapp(conn, tech["whatsapp"], tech["name"], body_msg)

    result = {
        "action": "committed",
        "work_order": {"id": wo_id, "machine_id": draft.machine_id,
                       "symptom": draft.symptom, "priority": draft.priority,
                       "technician": draft.technician, "part_sku": draft.part_sku,
                       "manual_page": draft.manual_page, "status": "open",
                       "created_at": created},
        "reservation": reservation,
        "notification": notification,
        "reply": (f"Work order #{wo_id} create pannachu, {draft.part_name or 'part'} "
                  f"reserve pannachu, {draft.technician or 'technician'} ku WhatsApp "
                  f"anuppiduchu. Repair mudinjadhum sollunga."),
    }
    SESSIONS.pop(body.session_id, None)
    return result


# ----------------------------------------------------------------------------
# Learning loop
# ----------------------------------------------------------------------------
@app.post("/knowledge/submit")
def knowledge_submit(body: KnowledgeIn):
    machine = _machine(body.machine_id)
    mtype = machine["type"] if machine else None
    created = datetime.now().isoformat(timespec="seconds")
    cur = conn.execute(
        "INSERT INTO knowledge (created_at, machine_id, machine_type, symptom, "
        "what_worked, parts_used, author, approved) VALUES (?,?,?,?,?,?,?,0)",
        (created, body.machine_id, mtype, body.symptom, body.what_worked,
         body.parts_used, body.author),
    )
    conn.commit()
    return {"action": "knowledge_pending", "knowledge_id": cur.lastrowid,
            "message": "Supervisor approval kaaga wait aagudhu."}


@app.post("/knowledge/approve")
def knowledge_approve(body: ApproveIn):
    row = conn.execute("SELECT * FROM knowledge WHERE id=?",
                       (body.knowledge_id,)).fetchone()
    if not row:
        raise HTTPException(404, "knowledge not found")
    conn.execute("UPDATE knowledge SET approved=1 WHERE id=?", (body.knowledge_id,))
    conn.commit()
    retriever.reindex()  # now searchable
    return {"action": "knowledge_approved", "knowledge_id": body.knowledge_id,
            "message": "Knowledge base la join aayiduchu. Next shift ku useful."}


# ----------------------------------------------------------------------------
# Read-only views
# ----------------------------------------------------------------------------
@app.get("/health")
def health():
    counts = {t: conn.execute(f"SELECT COUNT(*) c FROM {t}").fetchone()["c"]
              for t in ("machines", "parts", "tickets", "manual_excerpts",
                        "chats", "technicians", "work_orders", "knowledge")}
    return {"status": "ok", "embedder": bool(retriever._embedder), "counts": counts}


@app.get("/machines")
def machines():
    return db.rows_to_dicts(conn.execute("SELECT * FROM machines ORDER BY id"))


@app.get("/inventory")
def inventory():
    return db.rows_to_dicts(conn.execute("SELECT * FROM parts ORDER BY sku"))


@app.get("/tickets")
def tickets():
    return db.rows_to_dicts(conn.execute("SELECT * FROM tickets ORDER BY date DESC"))


@app.get("/workorders")
def workorders():
    return db.rows_to_dicts(
        conn.execute("SELECT * FROM work_orders ORDER BY id DESC"))


@app.get("/whatsapp")
def whatsapp():
    return db.rows_to_dicts(
        conn.execute("SELECT * FROM whatsapp_log ORDER BY id DESC"))


@app.get("/knowledge")
def knowledge():
    return db.rows_to_dicts(
        conn.execute("SELECT * FROM knowledge ORDER BY id DESC"))


@app.get("/technicians")
def technicians():
    return db.rows_to_dicts(conn.execute("SELECT * FROM technicians ORDER BY id"))


@app.get("/demo/scenarios")
def scenarios():
    return DEMO_SCENARIOS


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
def _session(sid: str) -> dict:
    sess = SESSIONS.get(sid)
    if not sess:
        raise HTTPException(404, "session not found or already committed")
    return sess


def _part_info(sku: str):
    if not sku:
        return None, ""
    row = conn.execute("SELECT stock, name FROM parts WHERE sku=?", (sku,)).fetchone()
    if not row:
        return None, ""
    return row["stock"], row["name"]


def _candidate_machines(machine_type: str | None):
    # Down machines are the likely culprits, so offer them first.
    order = "ORDER BY (status='down') DESC, id"
    if machine_type:
        rows = conn.execute(f"SELECT id, name, status FROM machines WHERE type=? "
                            f"{order} LIMIT 3", (machine_type,)).fetchall()
    else:
        rows = conn.execute(f"SELECT id, name, status FROM machines {order} "
                            f"LIMIT 3").fetchall()
    return db.rows_to_dicts(rows)


def _intent_public(intent) -> dict:
    return {"machine_id": intent.machine_id, "machine_type": intent.machine_type,
            "symptoms": intent.symptoms, "danger": intent.danger,
            "priority": intent.priority, "confidence": intent.confidence}


DEMO_SCENARIOS = [
    {"id": "normal", "label": "Normal fix (CNC-3 spindle vibration)",
     "transcript": "Anna, CNC 3 la spindle la vibration sound varudhu, coolant um leak aagudhu",
     "confidence": 0.95, "correction": "Illa, medium priority"},
    {"id": "noisy", "label": "Noisy / ambiguous machine name",
     "transcript": "Anna CNC la vibration sound varudhu, number clear ah kekkala",
     "confidence": 0.45, "correction": None},
    {"id": "danger", "label": "Dangerous -> escalate",
     "transcript": "CNC 6 panel la smoke varudhu, spark um adikkudhu!",
     "confidence": 0.9, "correction": None},
]


# Serve the static SPA last so API routes take precedence.
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")
