"""End-to-end API tests on an isolated SQLite DB.

Each test run gets a fresh temp DB via the SHOPFLOOR_DB env var, set BEFORE the
app module is imported so startup seeds into the temp file.
"""
import importlib
import os
import sys
import tempfile

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    os.environ["SHOPFLOOR_DB"] = tmp.name
    os.environ["SHOPFLOOR_DISABLE_EMBED"] = "1"  # force TF-IDF for determinism
    # Reload app fresh so it binds to the temp DB.
    for mod in list(sys.modules):
        if mod == "app" or mod.startswith("app."):
            del sys.modules[mod]
    main = importlib.import_module("app.main")
    importlib.reload(main)
    with TestClient(main.app) as c:
        yield c
    # Close the module-level SQLite connection so Windows can delete the file.
    try:
        main.conn.close()
    except Exception:
        pass
    try:
        os.unlink(tmp.name)
    except PermissionError:
        pass


# ---- Task 1: seed ----------------------------------------------------------
def test_health_and_seed(client):
    r = client.get("/health").json()
    assert r["status"] == "ok"
    assert r["counts"]["machines"] == 12
    assert r["counts"]["tickets"] >= 10
    machines = client.get("/machines").json()
    assert any(m["id"] == "CNC-3" for m in machines)


# ---- Task 2: retrieval returns a source ------------------------------------
def test_diagnose_returns_sourced_fix(client):
    r = client.post("/diagnose", json={
        "transcript": "Anna, CNC 3 la spindle la vibration sound varudhu, coolant um leak aagudhu",
        "confidence": 0.95,
    }).json()
    assert r["action"] == "diagnose"
    assert r["sources"], "must cite at least one source"
    top = r["sources"][0]["source"]
    assert "2026-03-12" in top or "CNC-3" in top  # the 12 March ticket
    assert "41" in r["reply"]            # manual page cited
    assert "bearing" in r["reply"].lower()


# ---- Task 3: escalation ----------------------------------------------------
def test_danger_escalates_without_draft(client):
    r = client.post("/diagnose", json={
        "transcript": "CNC 6 panel la smoke varudhu, spark adikkudhu",
        "confidence": 0.9,
    }).json()
    assert r["action"] == "escalate"
    assert r.get("session_id") is None
    assert client.get("/workorders").json() == []  # nothing filed


# ---- Task 3: disambiguation ------------------------------------------------
def test_low_confidence_asks_instead_of_guessing(client):
    r = client.post("/diagnose", json={
        "transcript": "Anna CNC la vibration sound varudhu",
        "confidence": 0.4,
    }).json()
    assert r["action"] == "clarify"
    assert "CNC" in r["question"]
    assert len(r["candidates"]) >= 2


# ---- Task 4: no write before confirm, then commit reserves + notifies ------
def test_no_write_before_confirm_then_commit(client):
    d = client.post("/diagnose", json={
        "transcript": "CNC 3 la spindle vibration, coolant leak",
        "confidence": 0.95,
    }).json()
    sid = d["session_id"]

    before = client.get("/inventory").json()
    brg_before = next(p for p in before if p["sku"] == "BRG-6205")["stock"]
    assert client.get("/workorders").json() == []  # draft only, no write

    # correction changes priority
    c = client.post("/correct", json={"session_id": sid,
                                       "correction": "Illa, medium priority"}).json()
    assert c["draft"]["priority"] == "medium"

    done = client.post("/confirm", json={"session_id": sid}).json()
    assert done["action"] == "committed"
    assert done["work_order"]["priority"] == "medium"

    wos = client.get("/workorders").json()
    assert len(wos) == 1
    after = client.get("/inventory").json()
    brg_after = next(p for p in after if p["sku"] == "BRG-6205")["stock"]
    assert brg_after == brg_before - 1          # part reserved
    assert client.get("/whatsapp").json()       # technician notified


def test_session_gone_after_confirm(client):
    d = client.post("/diagnose", json={
        "transcript": "CNC 3 spindle vibration coolant leak", "confidence": 0.95,
    }).json()
    sid = d["session_id"]
    client.post("/confirm", json={"session_id": sid})
    # second confirm must fail (session consumed) -> no double write
    again = client.post("/confirm", json={"session_id": sid})
    assert again.status_code == 404


# ---- Task 5: learning loop -------------------------------------------------
def test_knowledge_only_retrievable_after_approval(client):
    symptom_query = "LOOM 1 la motor bearing hot aagudhu getting warm"
    # unique fix not present in seed data
    submit = client.post("/knowledge/submit", json={
        "machine_id": "LOOM-1",
        "symptom": "motor bearing overheating",
        "what_worked": "Regreased the zmxmotor bearing and it stopped overheating",
        "parts_used": "",
    }).json()
    kid = submit["knowledge_id"]

    pre = client.post("/diagnose", json={"transcript": symptom_query,
                                         "confidence": 0.95}).json()
    pre_sources = " ".join(s["source"] for s in pre.get("sources", []))
    assert "Approved knowledge" not in pre_sources

    client.post("/knowledge/approve", json={"knowledge_id": kid})

    post = client.post("/diagnose", json={"transcript": symptom_query,
                                          "confidence": 0.95}).json()
    post_sources = " ".join(s["source"] for s in post.get("sources", []))
    assert "Approved knowledge" in post_sources
