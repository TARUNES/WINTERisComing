# ShopFloor Voice — 2-minute demo script

Total ≈ 120 s. The in-app **▶ Play 2-min demo** button performs every action
below automatically with on-screen captions, so you only need to narrate. Times
are cumulative.

---

### 0:00–0:08 · Hook
> "In small factories around Chennai and Coimbatore, when a machine stops, the
> operator walks off to find a supervisor. The fix is usually in an English
> manual nobody can find. ShopFloor Voice fixes **and** files in one call."

Show the landing screen — big push-to-talk orb, live machine list on the right.

### 0:08–0:35 · Scenario 1 — normal fix (the core loop)
> "The operator speaks in Tanglish: *CNC 3 la spindle la vibration, coolant leak
> aagudhu.*"

- Transcript appears.
> "The agent searches manuals, past tickets and repair chats, and replies in
> Tanglish **with its source** — this happened on 12 March, bearing was
> replaced, check the coolant pump seal, manual page 41, two spares in stock."

- The sourced reply + source chips show.
> "Before doing anything it reads the work order back. The operator interrupts:
> *Illa, medium priority* — and it corrects itself. Nothing is filed until he
> confirms."

- Correction updates the draft to **medium**; then Confirm.

### 0:35–0:55 · What filing actually did
> "On confirm it creates the work order, reserves the spare bearing in
> inventory, and WhatsApps the technician — all from one spoken sentence."

- Tabs auto-switch: Work orders → Inventory (stock decremented/reserved) →
  WhatsApp log (mock message).

### 0:55–1:15 · Scenario 2 — 85 dB noise
> "The shop floor is loud. Here the machine number isn't clear."

- Noisy transcript, confidence 0.45.
> "Instead of guessing, it asks — offering the machines that are currently
> down. Wrong guesses are expensive; asking is cheap."

### 1:15–1:35 · Scenario 3 — safety first
> "If it hears sparks, smoke or hot oil, it does **not** auto-file."

- Danger transcript.
> "It escalates straight to a human supervisor and tells the operator to stop.
> Safety overrides everything."

### 1:35–1:55 · The loop closes (learning)
> "After the repair, the operator says what worked. A supervisor approves it,
> and it joins the knowledge base — so the next shift, the next operator, gets
> the answer instantly."

- Approvals tab.

### 1:55–2:00 · Close
> "Tanglish-first. Every fix cited. Safe by default. That's ShopFloor Voice."

---

## Recording tips
- Maximise the browser; hide bookmarks bar for a clean frame.
- Windows capture: **Win + Alt + R** (Xbox Game Bar) or OBS at 1080p.
- Run `make reset` (or delete `shopfloor.db`) first so stock/work-order numbers
  start clean.
- The browser speaks each reply via TTS; mute the tab if you prefer your own
  voiceover.
