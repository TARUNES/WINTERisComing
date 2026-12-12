# ShopFloor Voice

A **voice-first factory maintenance agent** for machine operators in small
auto-parts, pump and textile units around Chennai, Hosur and Coimbatore:
gloves, grease, about 85 dB of noise, supervisor not nearby.

The operator speaks the fault in **Tanglish, Hindi/Hinglish, English, Telugu,
Kannada or Malayalam**. In one conversation the agent:

1. finds the likely fix in English manuals, past tickets and repair chats and
   **cites the source** ("12 March ticket, manual page 41, two spare bearings");
2. **reads the work order back**; the operator can interrupt ("Illa, medium
   priority") and it corrects itself;
3. only after a spoken yes **files the work order, reserves the spare and
   messages the technician**, atomically;
4. **escalates hazards** (sparks, smoke, fire, hot oil, shock) and long
   downtime to a human, and **asks instead of guessing** ("CNC 3 ah, CNC 8 ah?");
5. after the repair, records what worked; a **supervisor approves** it and it
   joins the knowledge base.

**Gemini understands and speaks. The application decides what may happen.**

---

## Run it

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app
```

or `docker compose up --build`, or `make run` / `.\tasks.ps1 run`.

| Task | What it does |
|---|---|
| `.\tasks.ps1 demo` | builds the synthetic demo DB `var/demo.db`, serves it, opens both screens |
| `.\tasks.ps1 serve` | restarts the server if it exits (hidden window; log `var/server.log`, PID `var/server.pid`); `-Db`, `-Port`, `-HostName` optional |
| `.\tasks.ps1 phone` | starts a Cloudflare tunnel for the phone QR, saves the URL to `var/phone_url.txt` (needs `winget install Cloudflare.cloudflared`) |
| `.\tasks.ps1 manuals` | downloads the six maker manuals into `var/manuals/` (about 42 MB), verifies each sha256, checks every highlight is on its page |

| Screen | URL |
|---|---|
| Operator: live call, chat, push-to-talk | http://127.0.0.1:8000 |
| Supervisor console | http://127.0.0.1:8000/console |
| Presenter mode (captioned steps) | http://127.0.0.1:8000/console?present |
| Pre-demo readiness checks | http://127.0.0.1:8000/preflight |
| Machine QR stickers | http://127.0.0.1:8000/qr/sheet |

The operator screen is a voice call: one orb, one line from the agent, and
three buttons. **Mic** starts a live call when live voice is available;
otherwise press and hold it to talk. **Chat** opens the chat. **⋯** holds the
language, speak-aloud, demo scenarios and export. The orb is a live 3D sphere
(`app/static/orb.js`, [three.js](https://threejs.org) r187, MIT, vendored in
`app/static/vendor/three/` so it works offline); without WebGL the CSS rings
show instead. The read-back and the hazard stop open full-screen over the orb.

The console fills the window. Tabs: Overview, Live, Floor, Calls, Approvals,
Alerts, **Safety**, Gaps, Stock, Docs, Evaluation and Start. Overview has the
Attention card, MTTR, at-machine fix rate, a 14-day trend and the language mix.
**Safety** is the evidence screen: hazards stopped, writes the gate blocked
(by reason, with the transcript), refusals and supervisor acknowledgement time. **ⓘ** buttons explain
how each figure is computed. **Start** has the Phone QR (paste the tunnel URL
into *Base URL*, and into `PUBLIC_BASE_URL` in `.env`) and the preflight.
`?present` opens presenter mode: eight captioned steps over the tabs.

### Maker manuals on screen

When a fault gets a verified fix, the operator also sees the **real maker
manual page** for it, with the exact sentences boxed. The card sits under the
orb and inside the read-back. Tapping it opens a viewer with:
- the page (Prev, Next, Zoom);
- short steps that jump to their pages;
- **Fixed before**: past tickets and resolved work orders for the same fault,
  same machine first;
- an FAQ;
- the maker's own videos and guides, as links.

A speaker button reads the steps aloud. The console has the same viewer, with
full-text search, under **Docs → Maker manuals** and in every machine's panel.

| Machines | Model shown | Manual (publisher) | Kind |
|---|---|---|---|
| CNC-3, 4, 6, 8 | Haas VF-2 | Mill Operator's Manual 96-8200 Rev B, 2014 (Haas Automation) | maker |
| CNC-1, 2, 5, 7 | Haas SL-20 | Lathe Operator's Manual 96-8700 Rev U, 2008 (Haas Automation) | maker |
| PUMP-1 | Grundfos CRT 8 | Service instructions, CRT 8 and 16 (Grundfos) | maker |
| PUMP-2 | Bucher M-Series power unit | M Series Power Unit Manual (Bucher Hydraulics, via AutomationDirect) | maker |
| LOOM-1, 2 | Laxmi underpick shuttle loom | Shuttle loom specifications (Laxmi Textile Stores, via Textiles Committee, Govt. of India); Weaving, WOOL482/582 (Australian Wool Education Trust) | brochure + reference |

Notes on these sources:
- **Machine models are assigned for the demo** so each machine has a real
  manual. The plant's own procedure excerpts (`data/manuals.json`, cited as
  "manual page 41" and so on) stay as the plant SOP, so the eval is unchanged.
- **The manuals are copyrighted by their publishers.** They are downloaded at
  setup and are never committed or redistributed. Every view names the
  publisher and links to the source.
- **No proper power-loom repair manual was found online.** The looms show the
  maker's spec sheet and a university weaving text, labelled as brochure and
  reference. Their fixes come from the plant SOP and past tickets.
- **Grundfos and Bucher publish no official videos that I could verify**, so
  those manuals have no video links.

**When the plant has no past fix, the maker manual answers.** "Pump 2 la konjam
noisy ah iruku" has no ticket or SOP in this plant, so the plant retriever
refuses. The Bucher troubleshooting chart (page 8) covers it, so the agent
says so, gives the chart's steps with the page cited, and drafts a work order
for Saravanan through the same read-back gate. The gap is still logged so the
plant can record its own fix.

Two rules keep this from turning into guessing:
- A guide may answer on its own only for the symptoms listed in its
  `answers` field. A bare "noise" on a CNC does not open the spindle guide.
- All 28 off-topic eval queries still refuse through the full diagnosis path
  (`tests/test_manual_answers.py`).

Retrieval now also filters by machine family, so a CNC ticket is never offered
as the fix for a pump.

How lookup works (`app/manuals.py`, data in `data/manual_library.json`):
1. The report's words, after the same six-language synonym mapping as
   diagnosis, pick a curated guide for that machine's manual.
2. If no guide matches, it falls back to the manual page whose text matches
   best.
3. Highlights come from pdfium text search, so each box is on the exact words
   on the page.
4. This path never feeds the verified-fix retriever: the 80-query eval gives
   identical results.

**Demo data is synthetic.** `.\tasks.ps1 demo` creates it deterministically
(`python -m app.demo_seed --db var/demo.db`) and marks the DB, so the console
labels it as demo data. The ₹ downtime figure uses `DOWNTIME_COST_INR_PER_MIN`,
an assumption you set, not a measurement.
Without any keys everything runs offline: a scripted agent drives the chat,
push-to-talk uses browser speech, retrieval uses TF-IDF. Copy `.env.example` to
`.env` for Gemini:

- `GEMINI_API_KEY` enables grounded replies, audio clips and Gemini embeddings.
- `LIVE_BACKEND=genai` adds the real-time voice call. Run
  `python scripts/live_smoke.py` first to find a Live model your key can use.

## Voice fallback ladder

| Rung | What the operator does | Needs |
|---|---|---|
| 1. Live call | talks naturally, can interrupt mid-sentence | Gemini Live + mic |
| 2. Chat window | types in the same session; replies can be read aloud | nothing |
| 3. Push-to-talk | holds the mic button; Gemini clip or browser speech | mic |
| 4. Scenarios | taps a demo scenario in the ⋯ sheet | nothing |

All four use the same server code path, read-back gate and commit. The mode
pill on the operator screen shows the active rung and switches down
automatically when live voice, the mic or the WebSocket is unavailable.

## Languages

| Language | Hazard words | "No" words that never confirm | Spoken machine numbers | Eval queries |
|---|---|---|---|---|
| Tanglish / Tamil | pugai, theepori, sudu oil (+ Tamil script) | illa, venam, இல்ல | moonu / munu | 26 |
| Hindi / Hinglish | aag, dhuaan, chingari, current laga, garam tel (+ native script) | nahi, ruko, galat, नहीं | teen, तीन | 11 |
| English | smoke, sparks, fire, hot oil, shock | no, wait, stop, wrong | three | 11 |
| Telugu | nippu, pogalu, current kottindi, vedi nune (+ native script) | vaddu, kaadu, వద్దు | moodu | 11 |
| Kannada | benki, hoge, current hodeyitu, bisi enne (+ native script) | beda, alla, ಬೇಡ | mooru | 11 |
| Malayalam | thee, pukayundu, current adichu, choodu enna (+ native script) | venda, alla, വേണ്ട | moonnu | 10 |

Gemini Live replies in whatever language mix the operator uses; the language
selector only sets the default and the UI copy.

## Architecture

```mermaid
flowchart LR
  OP[Operator phone<br/>QR /m/CNC-3] -->|16 kHz PCM WS · chat · clip| GW
  SUP[Supervisor console] -->|SSE + REST| API
  subgraph APP[ShopFloor Voice · one FastAPI service]
    GW[Call controller<br/>Live relay · captions · barge-in<br/>hazard scan on every utterance]
    TOOLS[Voice tools]
    SVC[app/service.py<br/>one code path for HTTP, chat, voice]
    GATE[Write gate<br/>digest · spoken read-back · operator reply<br/>negative words · hazard latch]
    DB[(SQLite<br/>sessions · work orders · stock · events · transcripts)]
    BUS[Event bus → SSE]
    GW --> TOOLS --> SVC --> GATE --> DB
    API[REST] --> SVC
    SVC --> BUS
  end
  GW <-->|audio + tool calls| LIVE[Gemini Live]
  SVC --> EMB[Gemini embeddings / TF-IDF]
  SVC --> MSG[Telegram / WhatsApp hook / mock log]
```

Rules enforced in code, not only in the prompt:

| Rule | Where |
|---|---|
| No fix without a source above the relevance floor | `app/retrieval.py`, `service.diagnose` |
| No write before the read-back is spoken and answered | `app/gate.py` (`readback_not_spoken`, `no_operator_reply`) |
| A correction invalidates the old confirmation | draft version + digest (`stale_confirmation`) |
| "No" words never confirm, in six languages | `app/languages.py`, `app/gate.py` |
| A hazard latches and blocks every write in the session | `service.latch_session_hazard`, `voice/call.py` |
| No duplicate work orders, no overselling stock | idempotency key + `BEGIN IMMEDIATE` + `stock>0` |
| New knowledge needs approval; rejected notes are never searchable | `service.approve_knowledge` / `reject_knowledge` |

Sessions, work orders, transcripts and metrics are in SQLite with a `plant_id`
on every row, so a restart or a second worker continues a call's gate state.
The live event stream is per process (see *Limits*).

## Measured results (11 Dec 2026, bundled corpus)

`python -m app.eval --by-language`:

| Measure | Offline TF-IDF | Gemini embeddings (`gemini-embedding-001`, floor 0.75) |
|---|---|---|
| Expected source in top 3 (80 queries, 6 languages) | **80 / 80** | **80 / 80** |
| Off-topic queries refused (28) | **28 / 28** | **28 / 28** |
| Spoken machine numbers resolved (71) | **71 / 71** | **71 / 71** |
| Hazard cases missed (45, 6 languages) | **0** | **0** |
| False hazard alarms | **0** | **0** |

Real Gemini Live, through the app's own WebSocket
(`scripts/live_call_check.py`, model `gemini-2.5-flash-native-audio-preview-12-2025`):

- Tanglish: cited the 12 March ticket, read back, filed WO#1 for CNC-3 to Murugan
  after "aamaam".
- Hindi: answered in Hinglish, filed PUMP-1 to Saravanan after "haan, theek hai".
- `scripts/live_smoke.py`: audio reply and a correct `resolve_machine` tool call.

These are regression numbers on a corpus written alongside the queries, not
field accuracy. A plant should upload its own documents, add held-out queries
and re-run the evaluation (also available on the console).

Runtime KPIs (mean time to repair, downtime per line, repeat-fault rate, share
fixed at the machine, cited resolutions, sessions per shift, reply and
first-voice latency, ₹ per call) come from `/api/kpis` and appear on the
console Overview.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q      # 170 tests
.\.venv\Scripts\python.exe -m ruff check app tests scripts
```

The voice tests drive the real WebSocket, controller, router, gate, service and
SQLite with only the model scripted: happy path, corrections, a model that tries
to confirm without the spoken read-back or without an operator reply, hazards
on the first sentence and mid-read-back, Hindi and Telugu calls, button
confirm, close-out, bad token, wrong origin, oversized frames, concurrency cap,
Live outage and session cap. CI (`.github/workflows/ci.yml`) runs lint, tests,
the offline evaluation and a Docker health check.

<<<<<<< HEAD
## Real vs mocked vs not verified
=======
## 🎨 Design 
>>>>>>> 013997808b37b9c490bc78c50ac800cf8e2cecd7

**Real and tested:** everything in the rules table; six-language safety and
numbers; Gemini text, embeddings and audio clips; Gemini Live call through the
app (Tamil, Hindi) with the key used in development; SSE dashboard; QR entry;
document ingest (PDF, CSV/JSON, WhatsApp export); KPIs; Docker image (non-root,
healthcheck); security headers, rate limits, log redaction, prod config check.

**Mocked by default:** technician and supervisor messages go to a log table.
Telegram sends for real once `TELEGRAM_BOT_TOKEN` and chat ids are set (no chat
id was available, so no real message was sent). The WhatsApp/Twilio block in
`app/notify.py` is a marked hook. The CMMS is the SQLite schema here.

**Not verified:** microphone capture, playback and barge-in on a physical
Android or iOS phone; recognition accuracy at a real 85 dB; time-to-first-voice
on a factory network; Telugu, Kannada and Malayalam spoken through Live (they
pass text and safety tests); live model availability for other keys and regions.

<<<<<<< HEAD
## Limits
=======
```
Browser (Web Speech STT/TTS)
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
>>>>>>> 013997808b37b9c490bc78c50ac800cf8e2cecd7

- Hazard and intent rules are keyword lists. They err toward false alarms;
  extend `app/languages.py` and `data/eval/hazards.json` together.
- The live event stream and call registry are per process. Durable state is in
  SQLite; for several instances use Postgres and Redis/Pub/Sub behind the same
  interfaces, and a gateway rate limiter.
- No user accounts by design for this prototype: put the console behind the
  plant's identity provider before production.
- This is decision support, not a safety system. A supervisor owns every
  escalation; never rely on it for lock-out/tag-out.

## Configuration

See `.env.example`; every variable is documented there. The important ones:
`GEMINI_API_KEY`, `LIVE_BACKEND`, `LIVE_MODEL`, `SESSION_SECRET` (required when
`APP_ENV=prod`), `RETRIEVAL_MIN_SCORE`, `RETRIEVAL_MIN_SEMANTIC`,
`CONFIDENCE_THRESHOLD`, `DOWN_TOO_LONG_MINUTES`, `MAX_SESSION_SECONDS`,
`MAX_CONCURRENT_CALLS`, `RATE_LIMIT_PER_MINUTE`, `TELEGRAM_*`,
`COST_INR_PER_MILLION_TOKENS_IN/OUT`.

<<<<<<< HEAD
Demo script and rehearsal checklist: [docs/demo_script.md](docs/demo_script.md).
What is synthetic in the demo database, and how each KPI is computed: [docs/DEMO_DATA.md](docs/DEMO_DATA.md).
=======

## ⚙️ Configuration (`.env`, all optional)

| Var | Default | Meaning |
|-----|---------|---------|
| `ENABLE_WHATSAPP` | `false` | `true` + Twilio creds to send real messages |
| `DOWN_TOO_LONG_MINUTES` | `120` | auto-escalate if a machine is down longer |
| `CONFIDENCE_THRESHOLD` | `0.6` | below this, always confirm / disambiguate |

See `.env.example`.
>>>>>>> 013997808b37b9c490bc78c50ac800cf8e2cecd7
