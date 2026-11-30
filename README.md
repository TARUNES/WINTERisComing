# 🛠️ ShopFloor Voice

A **voice-first factory maintenance agent**. A machine operator speaks a fault
in **Tanglish** (Tamil + English), the agent retrieves a **sourced** fix from
manuals, past tickets and repair chats, **reads it back before acting**, then
files a work order, reserves a spare part, and notifies a technician. It
**escalates hazards** to a human, **asks instead of guessing** when the machine
name is unclear, and **learns** from supervisor-approved repairs.

Built for operators in small/mid auto-parts, pump and textile units around
Chennai / Hosur / Coimbatore — gloves, grease, ~85 dB noise, supervisor not
nearby.

---

## ✨ Quick start (easiest path)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

On macOS/Linux use `.venv/bin/python` instead. Then open
**http://127.0.0.1:8000** (or whatever port uvicorn prints).

> No mic? Click **▶ Play 2-min demo** for a hands-free walkthrough, or use the
> three scenario buttons.

### Optional: Docker

```bash
docker compose up --build   # serves on http://localhost:8000
```

### Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

---

## 🎨 Design — the "Whisper" theme

Light, airy, frosted-glass UI: soft lavender/teal gradient canvas, glass
panels, gentle shadows, a calm indigo accent. Large touch targets and a big
push-to-talk orb keep it usable on a noisy shop floor. A voice console sits on
the left; live shop-floor data (machines, inventory, work orders, WhatsApp log,
approvals) on the right.

---

## 🧱 Architecture

```
Browser (Web Speech STT/TTS + Whisper-theme UI)
   │  transcript + confidence (JSON)
   ▼
FastAPI ── IntentExtractor ── RetrievalService (TF-IDF default / optional embeddings)
   │            │                     │
   │        SafetyGuard           KnowledgeBase (SQLite, seeded from data/*.json)
   │            │
   └── Dialog state machine ── diagnose → draft → correct → confirm → commit
                                   │                    (writes happen ONLY here)
              WorkOrders · Inventory reservation · WhatsApp log (SQLite)
```

One FastAPI process serves both the JSON API and the static front-end. The
dialog is a deterministic state machine; the branches are `escalate` (hazard /
down-too-long), `clarify` (low confidence / ambiguous machine), and the normal
`diagnose → draft → correct* → confirm → commit` path.

### Key endpoints

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/diagnose` | transcript → safety → disambiguation → sourced fix + draft |
| POST | `/draft` | read-back of the current draft |
| POST | `/correct` | apply a spoken correction ("Illa, medium priority") |
| POST | `/confirm` | **commit**: work order + reserve part + notify technician |
| POST | `/knowledge/submit` · `/knowledge/approve` | learning loop |
| GET | `/machines` `/inventory` `/workorders` `/whatsapp` `/knowledge` | views |
| GET | `/demo/scenarios` · `/health` | demo data + status |

---

## 🎬 Record a 2-minute demo video

1. Start the server and open the app in a maximised browser window.
2. Start your screen recorder (Windows: **Win + Alt + R** via Xbox Game Bar, or OBS).
3. Click **▶ Play 2-min demo**. It runs all three scenarios hands-free with
   on-screen captions and auto-switches the data tabs — about 2 minutes.
4. Stop recording. A full shot-by-shot script with voiceover is in
   [`docs/demo_script.md`](docs/demo_script.md).

Tip: reset to a clean state first with `make reset` (or delete `shopfloor.db`).

---

## ✅ What's real vs. 🟡 mocked (honest list)

**Real in this prototype**
- FastAPI backend, SQLite storage, seeded shop-floor data.
- Hybrid retrieval that always returns a **cited source** (TF-IDF, pure Python).
- Tanglish keyword/intent extraction (machine id, symptoms, danger, priority).
- Safety escalation, machine disambiguation, confirm-before-commit.
- Work-order creation, part reservation, learning loop with approval.
- Browser Web Speech API for STT + TTS (where the browser supports it).

**🟡 Mocked / simplified (clearly marked in code)**
- **STT/TTS**: browser Web Speech API. Production → push-to-talk + noise-robust
  ASR tuned for ~85 dB, with word-level confidence (see `app/static/app.js`).
- **Embeddings**: TF-IDF by default; `sentence-transformers` is used only if
  already installed locally. Production → a real vector DB (`app/retrieval.py`).
- **WhatsApp**: writes to a mock `whatsapp_log` and prints. Real Twilio/WhatsApp
  Business API hook is behind `ENABLE_WHATSAPP` (see `app/notify.py`).
- **Tanglish NLU**: rule/keyword based, not a trained model — new spellings or
  phrasings may be missed (limits documented in `app/intent.py`).
- No auth, no multi-tenancy, no telephony — by design for the prototype.

---

## ⚙️ Configuration (`.env`, all optional)

| Var | Default | Meaning |
|-----|---------|---------|
| `ENABLE_WHATSAPP` | `false` | `true` + Twilio creds to send real messages |
| `DOWN_TOO_LONG_MINUTES` | `120` | auto-escalate if a machine is down longer |
| `CONFIDENCE_THRESHOLD` | `0.6` | below this, always confirm / disambiguate |

See `.env.example`.
