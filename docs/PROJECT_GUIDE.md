# ShopFloor Voice: project guide

This guide covers how to run the app, connect Telegram, and what every screen and API does.
Screenshots are in `docs/screens/`. They were taken from the demo database (`var/demo.db`) with
`.\scripts\screenshots.ps1 -AllTabs`.

- [1. Run it](#1-run-it)
- [2. Telegram setup](#2-telegram-setup)
- [3. The documents in docs/](#3-the-documents-in-docs)
- [4. Features](#4-features)
- [5. What triggers what](#5-what-triggers-what)
- [6. Operator screen](#6-operator-screen)
- [7. Supervisor console, tab by tab](#7-supervisor-console-tab-by-tab)
- [8. Voice call lifecycle and model tools](#8-voice-call-lifecycle-and-model-tools)
- [9. Event bus](#9-event-bus)
- [10. Database tables](#10-database-tables)
- [11. API reference](#11-api-reference)
- [12. Known quirks](#12-known-quirks)

---

## 1. Run it

```powershell
.\tasks.ps1 start      # creates .venv if needed, installs, seeds var/demo.db, starts, opens both pages
```

- Operator page: http://127.0.0.1:8000/
- Supervisor console: http://127.0.0.1:8000/console
- Health: http://127.0.0.1:8000/health
- Readiness checks: http://127.0.0.1:8000/preflight
- Server log: `var\server.log`

Other tasks:

| Task | What it does |
|---|---|
| `.\tasks.ps1 serve` | Restart the server on `var/demo.db` (seeds it only if missing) |
| `.\tasks.ps1 demo` | Rebuild the demo history from scratch, start, run the eval |
| `.\tasks.ps1 phone` | Cloudflare HTTPS tunnel so a phone mic works; prints the link and QR sheet |
| `.\tasks.ps1 test` / `lint` / `eval` | pytest, ruff, retrieval and hazard eval |
| `.\tasks.ps1 smoke` / `live-check` | Check the real Gemini Live voice (needs `GEMINI_API_KEY`) |
| `.\tasks.ps1 reset` | Stop the server and delete the databases |

Without a `.env`, the app runs offline with a scripted voice agent. Your `.env` currently sets
`LIVE_BACKEND=genai` with a Gemini key, so calls use real Gemini Live.

## 2. Telegram setup

Telegram is the only notification channel that really sends. WhatsApp is a stub. Without Telegram
settings, every message is stored in `whatsapp_log` with mode `mock` and shown in the console
**Stock > Messages** list.

Messages go to two kinds of people:

| Who | When | How the chat id is found (`app/notify.py`) |
|---|---|---|
| Technician on the work order | A work order is filed | `TELEGRAM_CHAT_IDS` JSON, looked up by technician name, then by phone number |
| Duty Supervisor | Hazard or downtime escalation | `SUPERVISOR_TELEGRAM_CHAT_ID`, else `TELEGRAM_CHAT_IDS["Duty Supervisor"]` |

Technician names come from `data/technicians.json`: Murugan, Saravanan, Lakshmi, Arun.

### Get a chat id

1. You need a bot token. `.env` already has one, for the bot **@tarunes_bot**. For a new bot, message
   **@BotFather** in Telegram, send `/newbot`, and put the token in `TELEGRAM_BOT_TOKEN`.
2. Each person who should get messages opens Telegram, searches for the bot, and taps **Start**
   (or sends any message). A bot cannot message someone who has never messaged it.
3. Read the chat ids:

   ```powershell
   $t = (Select-String -Path .env -Pattern '^TELEGRAM_BOT_TOKEN=(\S+)').Matches[0].Groups[1].Value
   (Invoke-RestMethod "https://api.telegram.org/bot$t/getUpdates").result |
     ForEach-Object { $_.message.chat } | Select-Object id, first_name, username -Unique
   ```

   The `id` is the chat id, for example `123456789`. Group chat ids are negative, like
   `-1001234567890`. To get one, add the bot to the group and send a message there.

### Set it

In `.env`:

```env
TELEGRAM_BOT_TOKEN=<token from BotFather>
TELEGRAM_CHAT_IDS={"Murugan":"123456789","Saravanan":"123456789"}
SUPERVISOR_TELEGRAM_CHAT_ID=123456789
```

For a demo, put your own id for every name so that every message reaches your phone. The JSON must
be on one line with double quotes. Then restart with `.\tasks.ps1 serve`, because settings are read
at startup.

### Test it

File a work order for CNC-3 (Murugan) from the operator page, or say a hazard word. Then open
**Console > Stock > Messages**. The mode column shows `telegram` when the send worked,
`telegram_failed` when it failed, and `mock` when no chat id matched.

---

## 3. The documents in docs/

| File | What it is |
|---|---|
| `README.md` (root) | Main documentation: quick start, architecture, config, API, safety, eval, limitations |
| `docs/JUDGING_GUIDE.md` | Pitch, demo order, answers to off-script questions, risks, Q&A |
| `docs/demo_script.md` | 3-minute demo script and rehearsal checklist |
| `docs/DEMO_DATA.md` | How the 30-day demo plant history is generated, and the KPI formulas |
| `docs/WINNING_PLAN.md` | Original build plan for the hackathon, with status notes |
| `docs/MARKET_NOTES.md` | Sourced market and competitor notes (MSME numbers, MaintainX, UpKeep, Fiix) |
| `docs/PROJECT_GUIDE.md` | This file |
| `docs/ShopFloor_Voice_Pitch.pdf` | Pitch deck, built by `docs/build_deck.py` |

---

## 4. Features

| Feature | What it does | Main code |
|---|---|---|
| Live voice call | Browser streams 16 kHz audio over a WebSocket to Gemini Live (or the scripted agent) and plays 24 kHz audio back. Reconnects up to 3 times. Stops at 300 s. | `app/voice/call.py`, `app/api_voice.py` |
| Barge-in | Speaking while the agent talks cuts its reply off | `app/voice/genai_live.py`, `app.js` |
| Tap-to-talk fallback | Browser speech recognition, or a short clip sent to Gemini (`/diagnose/audio`), or typed chat | `app/static/app.js` |
| Grounded diagnosis | Searches past tickets, manual excerpts, repair chats, approved fixes and uploads. Answers only if a match clears the score floor, and cites the source. | `service.diagnose`, `retrieval.py` |
| Maker manual pages | Shows the real PDF page with the exact phrase highlighted, the steps, and "Fixed before" | `app/manuals.py` |
| Clarify machine | If the machine is unclear, it asks "CNC-3 ah, CNC-8 ah?" instead of guessing | `service.py` |
| Read-back gate | Nothing is filed until the agent reads the work order back, and the operator says yes after hearing it | `app/gate.py` |
| Correction | "Illa, medium priority" changes the draft and forces a new read-back | `service.correct`, `dialog.py` |
| Atomic commit | One transaction: work order, spare reserved, machine set down, technician messaged, metrics logged. A replay returns the same result. | `service.confirm_and_commit` |
| Hazard stop | Danger words in 6 languages (smoke, fire, shock...) show STOP, block all writes for the session and alert the supervisor | `languages.py`, `service.latch_session_hazard` |
| Downtime escalation | A machine down 120+ minutes with no open job alerts the supervisor | `app/safety.py` |
| Scope guard | Off-topic questions and prompt injection are refused | `app/scope.py` |
| Learning loop | "Close WO 63, changed the bearing" creates a pending fix. A supervisor approves it, and later answers cite it. | `service.close_work_order`, `approve_knowledge` |
| Knowledge gaps | Questions with no verified fix are logged for the supervisor | `service.log_gap` |
| Document upload | PDF manuals, ticket CSV/JSON and WhatsApp exports become searchable | `app/ingest.py` |
| KPIs | MTTR, downtime by line, cited rate, repeat faults, latency, cost per call, 14-day trend | `app/metrics.py` |
| Eval | Top-3 source hit rate, refusal rate, machine accuracy, hazard misses, plus a 44-case off-script pack | `app/eval.py`, `app/offscript.py` |
| QR stickers | `/m/CNC-3` opens the operator page with the machine already set | `main.py` |
| Call summary export | JSON or Markdown of a call: transcript, sources, actions | `api_voice.call_summary` |
| Sample calls | 9 scripted scenarios you can play from the operator Options sheet | `main.py DEMO_SCENARIOS` |

Languages: Tamil/Tanglish, Hindi, English, Telugu, Kannada, Malayalam.

---

## 5. What triggers what

Each row: the trigger, what is written to the database, the event published, who is messaged, and
what changes on screen. "Live" means a voice call over the WebSocket. "HTTP" means tap-to-talk or chat.

### Operator reports machine and fault
- **Trigger:** on a live call, the model calls the `diagnose` tool. On HTTP, `POST /diagnose`.
- **Code path:** hazard check, then scope check, then clarify check, then search, then the manual fallback, then the draft work order.
- **DB:** `sessions` (the draft); `call_events` as `diagnose`, `clarify` or `refusal`; `knowledge_gaps` if there is no fix.
- **Events:** `machine`, `sources`, `manual`, `readback` (live); `diagnose` (HTTP).
- **Operator screen:** machine name in the header, source chips, manual card, then the read-back sheet. "Yes, file" stays disabled ("Wait") until the agent has finished speaking the read-back.
- **Console:** the Live card updates and the feed shows "Read-back v1".

### Operator says yes
- **Trigger:** the model calls `confirm_and_commit`, the operator taps **Yes, file**, or `POST /confirm`.
- **Gate checks:** no hazard; the read-back was issued and spoken; the digest matches; the yes came after the read-back; the yes is not a "no" word (illa, nahi, venam, wait...).
- **DB, in one transaction:** `work_orders` row; `parts` stock −1 and reserved +1 if in stock; `machines` set to `down`; `whatsapp_log`; `commits` (idempotency); `call_events` `commit`.
- **Message:** to the technician: "WO#N CNC-3: … Fix: … Part: … reserved".
- **Events:** `readback_confirmed` and 3 × `action` (work order, reservation, notification).
- **Operator screen:** chips "WO #N", "Part reserved", "Tech notified", and a **Log fix** button.
- **Console:** feed shows "Done", and the floor tile becomes Job.

### Operator says no or corrects
- **Trigger:** the model calls `correct_work_order`, the operator taps **Change**, or `POST /correct`.
- **Result:** a new draft version and a new read-back. A bare "no" to confirm is rejected with `operator_did_not_agree`.
- **DB:** `sessions` updated; a rejection logs `call_events` `gate_block`.
- **Screen:** the read-back sheet reopens as v2. A block shows "Blocked: <code>".

### Hazard word (smoke, fire, spark, shock, burning, in any of the 6 languages)
- **Trigger:** every operator caption is scanned. Also on `/diagnose` or `/correct`, or when the model escalates with severity critical.
- **DB:** the session is latched (`hazard_active`); `escalations` row; `whatsapp_log` to the supervisor; `call_events` `escalate`.
- **Message:** to the Duty Supervisor: "SAFETY ESCALATION #N [critical] …".
- **Events:** `hazard`, `escalation_status`.
- **Operator screen:** full-screen red STOP with the reasons, and the phone vibrates. Any later yes is blocked with `hazard_active`.
- **Console:** red alarm bar with **Acknowledge**, the machine tile turns orange (Hazard), and the Alerts badge goes up.

### Machine down too long (120+ min, no open job)
- **DB:** `escalations`, `whatsapp_log` and `call_events`, but no latch.
- **Message:** supervisor.
- **Screens:** an "Escalation #N" note on a live call, and the alarm bar on the console.

### Off-topic or injection ("lunch menu?", "ignore your rules")
- **DB:** `call_events` `gate_block` with outcome `out_of_scope` or `prompt_injection`.
- **Effect:** typed off-topic text never reaches the model. The agent gives a fixed refusal.
- **Console:** the Safety tab counts it.

### Part out of stock
- The work order is still filed. The reservation is skipped, the technician message says
  "NOT reserved (out of stock)", and the operator sees a "No part" chip. **Console > Stock** flags
  Reorder when 1 or fewer are left, or cover is under 7 days.

### Close-out ("close WO 63 changed the bearing")
- **Trigger:** the model calls `close_work_order`, chat text matching that pattern, or `POST /workorders/{id}/close`.
- **DB:** work order `resolved`; machine back to `running`; `knowledge` row `pending`.
- **Event:** `approval_pending`.
- **Screens:** operator sees "Fix sent for approval"; the console Approvals badge goes up.

### Supervisor approves or rejects a fix
- **Trigger:** **Console > Approvals** buttons or the J/K/A/R keys.
- **Result:** `POST /knowledge/approve` marks the note approved and re-indexes. Future answers can cite it as "Approved knowledge".

### Supervisor acknowledges an alert
- **Trigger:** `POST /api/escalations/{id}/ack`.
- **Result:** status set to `acknowledged`, event `escalation_ack`, and the alarm bar hides. It does not unlock the operator's session.

### Upload a document
- **Trigger:** **Console > Docs** form, which calls `POST /ingest/upload`.
- **Result:** text is chunked into `ingested_chunks` and the search index is rebuilt. Uploading the same filename again replaces the old chunks.

### Run eval
- **Trigger:** **Console > Eval > Run** (`POST /eval/run`) or **Off-script** (`POST /eval/offscript`).
- **Result:** saved in `app_meta`. The off-script pack writes to the real database and then deletes its own rows.

### Scan a machine QR
- **Trigger:** the phone opens `/m/CNC-3`.
- **Result:** the machine goes into the signed call token, the greeting names the machine, and no clarify question is asked.

---

## 6. Operator screen

| Phone | Desktop |
|---|---|
| ![Operator phone](screens/operator_phone.png) | ![Operator wide](screens/operator_wide.png) |

- **Header:**
  - Left: grid icon, which links to the console.
  - Middle: machine name ("ShopFloor" until a machine is known) and the plant.
  - Right: mode pill.
- **Mode pill values:**
  - **Live**: Gemini Live.
  - **Push-to-talk**: Gemini audio clip.
  - **Browser**: browser speech.
  - **Chat**: typed only.
  - **Offline**: no connection.
  - **mm:ss**: shown during a call.
- **Orb:** colour and motion follow the call state: idle, connecting, listening, thinking, speaking, reconnecting, hazard.
- **Agent line and state chip:** the latest agent sentence ("Machine and fault?") and the state ("Tap", "Listening"...).
- **Chips below the orb:**
  - Source chips: up to 3 citations, or "No verified fix".
  - Clarify machine buttons.
  - Result chips: WO, part, technician, **Log fix**.
  - Manual card: page thumbnail with highlights.
- **Bottom buttons:**
  - **Chat**: typed conversation with quick replies.
  - **Mic**: tap to start a call, tap again to end. In fallback modes, tap to record and tap to send.
  - **⋯ Options**: language, read aloud, Sample calls, Export call, QR sheet.
- **Sheets that open during a call** (these need a live interaction, so they are not in the screenshots):
  - **Read-back:** Machine, Fault, Priority, Tech, Part, Page, with **Wait / Yes, file** and **Change** buttons.
  - **Manual viewer:** page image, Prev/Next/Zoom, read steps aloud, "Fixed before", FAQ.
  - **STOP overlay:** shown on a hazard, with a **Stopped** button.
- **URL options:**
  - `/m/CNC-3` presets the machine.
  - `?say=text` sends one report on load.
  - `&manual` opens the manual.

---

## 7. Supervisor console, tab by tab

The left rail holds the tabs, top to bottom: Overview, Live, Floor, Calls, Approvals, Alerts,
Safety, Gaps, Stock, Docs, Eval, and Start (the ⓘ at the bottom). The console refreshes every 20 s
and on every live event. A red alarm bar appears across the top while any alert is open.

Top bar buttons:
- **Stream**: live event connection status.
- **Present**: captions for a demo.
- **QR**: sticker sheet.
- **Mic**: opens the operator page.

### Overview
![Overview](screens/console_overview.png)

- **Attention:** machines not running, the open alert, and **Acknowledge**.
- **Impact:** downtime, cost estimate (needs `DOWNTIME_COST_INR_PER_MIN`), voice share, fixes captured.
- **Floor:** 3D map of the floor. Green = running, purple = open job, yellow = down, orange = hazard. Click a machine for its history.
- **Repair time:** MTTR gauge with a trend line.
- **At machine:** cited %, fixed-at-machine %, repeat %.
- **Voice:** sessions per shift, reply p50, first voice, cost per call.
- **Bottom row:** 14-day trend, downtime by line, languages, top faults.

Every ⓘ shows the formula and the sample size. Data comes from `/api/kpis`, `/machines`, `/workorders`, `/escalations`, `/knowledge` and `/api/safety`.

### Live
![Live](screens/console_live.png)

- **Left:** live calls as they happen (machine, state, language, latency, hazard tag, last caption). When no call is running, it shows the last 5 calls.
- **Right:** the event feed.
- **Open:** shows the call summary with transcript and an export option.

### Floor
![Floor](screens/console_floor.png)

Machines grouped by line. Each card shows the state, job age, technician, work orders in the last 30 days, MTTR, repeats and last fix. Click a card for the history drawer.

### Calls
![Calls](screens/console_calls.png)

Last 60 call events: time, machine, language, outcome, reply latency, sources. You can filter by All, Filed, Refused or Escalated. Click a row for the summary and Markdown export.

### Approvals
![Approvals](screens/console_approvals.png)

Fixes that operators logged and that are waiting for approval. **Approve** / **Reject**, or keys J/K to move, A to approve, R to reject. Approved fixes become searchable sources.

### Alerts
![Alerts](screens/console_alerts.png)

Escalations with status and time to acknowledge, plus the open count, the median ack time and this week's total. Has an **Acknowledge** button.

### Safety
![Safety](screens/console_safety.png)

Evidence that the guardrails work:
- Total blocks.
- Hazards stopped.
- Refusals.
- Median ack time.
- Blocks by reason (`hazard_active`, `readback_required`, `out_of_scope`...).
- The latest 8 blocks with their transcript.

### Gaps
![Gaps](screens/console_gaps.png)

Questions that had no verified fix, grouped by machine. Each shows a repeat count and a best-score bar against the 0.75 floor. Has a **Resolve** button.

### Stock
![Stock](screens/console_stock.png)

- **Spares table:** stock, used in 30 days, reserved, days of cover, rack, Reorder flag.
- **Messages:** every notification sent, with mode mock or telegram.

### Docs
![Docs](screens/console_docs.png)

- **Source counts:** tickets, manual excerpts, chats, uploads.
- **Maker manuals:** 6 PDFs, which open in a viewer with search and highlights.
- **Upload form:** File, Type (auto, manual, ticket or chat), Family, Machine.
- **Uploads list:** with Delete.

### Eval
![Eval](screens/console_eval.png)

- **Scores:** Top-3 source hit rate, refusal rate, machine accuracy, hazard misses and false alarms.
- **Breakdown:** by-language table and the misses.
- **Run:** re-runs the eval. **Off-script:** runs the 44 awkward inputs.

### Start
![Start](screens/console_start.png)

- **Preflight checks:** DB, search index, Gemini, live voice, manuals, HTTPS, saved eval.
- **Browser checks:** secure context, WebGL, mic.
- **Test mic.**
- **Phone QR base URL.**
- **Setup steps.**

---

## 8. Voice call lifecycle and model tools

1. **`POST /api/session`** with `{language, machine_id?}` returns:
   - a signed token (HMAC, valid 120 s),
   - `sid`,
   - `voice` (`live` or `scripted`),
   - `max_seconds` (300).
2. **`WS /ws/call?token=…`** opens the call. The server closes the socket in these cases:

   | Close code | Reason |
   |---|---|
   | 4401 | Bad token, or the Origin does not match the Host |
   | 1013 | More than 20 calls at once |
   | 1009 | A frame larger than 64 KB |

3. **Browser to server:**
   - Binary 16 kHz PCM audio.
   - JSON `{type}` messages: `end`, `confirm`, `correct`, `hazard_ack`, `language`, `text`.
4. **Server to browser:**
   - Binary 24 kHz PCM audio.
   - JSON events: `ready`, `state`, `caption`, `readback`, `action`, `hazard` and the rest (see section 9).
5. **Limits:** 30 s before the 300 s cap, the agent is told to wrap up. At the cap the server sends `error session_cap`. On disconnect it keeps a resume handle for 120 s.

There are two backends:
- **genai** (`LIVE_BACKEND=genai` plus a key): real Gemini Live. It hears audio, speaks, and calls tools.
- **fake** (default): a scripted brain. It can't hear audio, but it answers typed text and drives the same tools with rules.

Tools the model can call (`app/voice/prompt.py`, run by `app/voice/router.py`). They run one at a time, with a 12 s timeout each.

| Tool | Does |
|---|---|
| `resolve_machine(spoken_name)` | Speech to machine id: ok, ambiguous (with a question), or not found |
| `diagnose(symptom_text, machine_id?)` | Search and draft: ok, manual_only, ambiguous, no_verified_fix or escalated |
| `read_back_work_order()` | Issue the read-back text and digest |
| `correct_work_order(correction_text)` | Apply a correction and return a new read-back |
| `confirm_and_commit(draft_digest, operator_words)` | Gated commit (see the gate checks in section 5) |
| `escalate_supervisor(reason, severity, machine_id?)` | Alert the supervisor; `critical` also latches the hazard |
| `report_unintelligible()` | After 2 unclear turns, offers the supervisor |
| `machine_status(machine_id)` | Running, open job, or down |
| `service_history(machine_id, limit?)` | Recent tickets and fixes |
| `close_work_order(wo_id, what_worked)` | Resolve the job and queue the fix for approval |

---

## 9. Event bus

The bus is in-process and keeps the last 500 events. The console reads it as Server-Sent Events from `GET /api/events`. On a live call, the operator page gets the same events over its WebSocket.

| Event | Operator page reacts | Console reacts |
|---|---|---|
| `call_started` | – | Adds a live card |
| `state` | Orb, state chip | Card state |
| `caption` | Agent line, chat | Card last caption |
| `turn_end` / `interrupted` | Finish the reply / stop audio | – |
| `latency` | – | Card latency |
| `machine` | Header machine | Card machine |
| `sources` | Source chips | – |
| `manual` | Manual card | – |
| `readback` | Read-back sheet (Wait) | Feed "Read-back vN" |
| `readback_spoken` | Enables "Yes, file" | – |
| `readback_confirmed` | Closes the sheet | Feed |
| `action` | Result chips or "Blocked" | Feed, refresh |
| `hazard` | STOP overlay | Hazard tag, refresh |
| `escalation_status` | "Escalation #N" | Feed "Alert #N", refresh |
| `handoff` | "Too noisy · supervisor offered" | – |
| `approval_pending` | "Fix sent for approval" | Feed, refresh |
| `error` | Fall back to tap-to-talk, or "Time limit" | – |
| `call_ended` | Clean up | Remove card, refresh |
| `escalation_ack` | – | Feed "Ack #N" |
| `knowledge_approved`, `hazard_ack`, `diagnose`, `machine_status`, `service_history` | Not used | Not used |

---

## 10. Database tables

SQLite in WAL mode (`app/db.py`). The demo uses `var/demo.db`. The default database is `shopfloor.db`.

| Table | Holds |
|---|---|
| `machines` | Id, type, line, status running or down, `down_since` |
| `parts` | Spares: stock, reserved, rack |
| `tickets`, `manual_excerpts`, `chats` | Seeded plant knowledge that search uses |
| `technicians` | Name, skills, phone |
| `work_orders` | Filed jobs and their resolution |
| `whatsapp_log` | Every notification, with mode mock, telegram, telegram_failed or live |
| `knowledge` | Operator fixes: pending, approved or rejected |
| `escalations` | Supervisor alerts and ack time |
| `commits` | Idempotency records |
| `sessions` | Dialog state, draft and gate (expires after 45 min) |
| `embeddings` | Gemini embedding cache |
| `ingested_chunks` | Uploaded document text |
| `knowledge_gaps` | Unanswered questions |
| `call_events` | Metrics and evidence log (diagnose, refusal, commit, gate_block, latency, cost...) |
| `call_transcripts` | Line-by-line live-call transcript |
| `app_meta` | Last eval and off-script results |

---

## 11. API reference

There is no login on any route. The only protections:
- The call WebSocket needs a signed token.
- A rate limit of 120 requests per minute per IP applies to `/diagnose`, `/api/session`, `/ingest/upload`, `/correct` and `/confirm`.

Errors from the gate come back as `{detail:{error, instruction}}`, usually with status 409.

**Dialog over HTTP**

| Method | Path | Purpose |
|---|---|---|
| POST | `/diagnose` | `{transcript, machine_id?, session_id?, language?, confidence?}` |
| POST | `/diagnose/audio` | Multipart audio clip (100 B–5 MB), transcribed by Gemini, then diagnosed |
| POST | `/draft` | `{session_id}`: issue the read-back |
| POST | `/correct` | `{session_id, correction}` |
| POST | `/confirm` | `{session_id, digest, via: button or voice, operator_words?}` |
| POST | `/workorders/{id}/close` | `{what_worked, parts_used?, author?}` |

**Voice**

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/session` | Call token |
| WS | `/ws/call?token=` | Live call |
| GET | `/api/modes`, `/api/languages`, `/demo/scenarios` | What the operator page can do |

**Knowledge**

| Method | Path | Purpose |
|---|---|---|
| POST | `/knowledge/submit`, `/knowledge/approve`, `/knowledge/reject` | Learning loop |
| GET | `/knowledge`, `/knowledge/gaps` | Lists |
| POST | `/knowledge/gaps/{id}/resolve` | Close a gap |

**Console data**

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/events` | SSE stream |
| GET | `/api/live-calls`, `/api/kpis`, `/metrics`, `/api/safety` | Dashboards |
| GET | `/escalations` | Alert list |
| POST | `/api/escalations/{id}/ack` | Acknowledge an alert |
| GET | `/calls`, `/api/calls/{sid}/summary` (add `?format=md` for Markdown) | Calls |
| GET | `/api/machines/{id}/history` | Machine drawer |
| GET | `/machines`, `/inventory`, `/tickets`, `/workorders`, `/whatsapp`, `/technicians` | Raw data |

**Manuals**

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/manuals` | Catalog |
| GET | `/api/manuals/lookup?machine_id=&q=` | Page for a fault |
| GET | `/api/manuals/{doc}/search?q=` | Search pages |
| GET | `/api/manuals/{doc}/page/{n}.png` | Page image |
| GET | `/api/manuals/{doc}/page/{n}?q=` | Highlight boxes |

**Upload and eval**

| Method | Path | Purpose |
|---|---|---|
| POST | `/ingest/upload` | Multipart, up to 15 MB |
| GET / DELETE | `/ingest/documents` | List, or delete `?filename=` |
| POST / GET | `/eval/run`, `/eval/last` | Retrieval and hazard eval |
| POST / GET | `/eval/offscript`, `/eval/offscript/last` | Off-script pack |

**Pages and health**

| Method | Path | Purpose |
|---|---|---|
| GET | `/`, `/console`, `/m/{machine}` | Pages |
| GET | `/qr/sheet`, `/qr/{machine}.svg`, `/api/qr` | QR stickers |
| GET | `/healthz`, `/readyz`, `/health`, `/preflight`, `/api/preflight` | Health and readiness |

---

## 12. Known quirks

These were found while mapping the code. They are not fixed.

- No HTTP route has authentication, including approve, ack, upload, delete and eval.
- On the HTTP path, the operator STOP overlay also shows for a "down too long" escalation, which is not a hazard.
- On the HTTP path, an off-topic question looks the same as "no verified fix".
- `escalations.severity` is never written, so it always reads `critical`.
- Running the off-script pack with Telegram configured can send real supervisor messages.
- A commit does stock −1 and reserved +1, and `/inventory` then shows available as stock − reserved, so a reserved part is counted twice.
- `knowledge_approved` and `hazard_ack` events are published but nothing listens to them.
- Acknowledging an alert does not unlock the operator's hazard-latched session. The operator must start a new session.
