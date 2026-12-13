# ShopFloor Voice — Hackathon Prep (single context doc)
**Scaler × Wispr · India Runs on Voice · Finale, Sunday 13 Dec**

One file for everything: schedule, scoring, the story, the live demo, the deck, numbers,
Q&A, and recovery. All numbers are measured in this repo or sourced; nothing invented.

---

## 0. Schedule & logistics
| Time | What | Your goal |
|---|---|---|
| 10:30 AM & 12:30 PM | Build sprint + 2 mentor table visits | Polish reliability, **get your Round 1 slot time**, apply feedback, save an eval run |
| **1:30–2:30 PM** | Google Form submission | Submit ① GitHub link ② PPT ③ live link (optional — skip, local demo). **Submit by ~2:00.** |
| 2:30–4:30 PM | Round 1 eval — 4-min slot, a *different* mentor | ~2:45 live demo + Q&A |
| by 5:00 PM | Top 15 announced | — |
| 5:00–6:30 PM | Round 2 — 6 min on stage, jury of 7 | PPT + live demo (no recorded video counts) |

---

## 1. Scoring — two lenses, cover both

**A) Round 1 mentor weights the live demo:**
- Build depth **50%** — logic/data/fallbacks beyond the API → show write gate, atomic commit, retrieval floors, hazard latch, Safety + Eval tabs.
- Live reliability **20%** — holds up off-script → hand them the mic; recover calmly.
- Voice-first flow **15%** — core task runs on voice → whole loop, zero typing.
- User fit **15%** — clear user, real pain, voice wins → gloved operator, 85 dB, local language.

**B) Official PPT + Round 2 jury (25% each):**
1. Problem & market — exact user, pain frequency/cost, real-user evidence, market size.
2. Competitive edge & adoption — today's alternatives, competitors, why switch, moat, adoption.
3. Technical depth — how it works, what you built on the APIs, voice end-to-end, language fit.
4. Risks — key risks (cost, accuracy, consent), fallback per risk, what you don't know yet.

The deck is scored, but **the live demo is the star**: "slides support the demo, they don't replace it."

---

## 2. The problem story (the opening — say this before touching the app)

> "Last week I sat with a floor manager at an auto-parts factory. When a machine goes down,
> it's not one person waiting — the whole line behind it stops. Parts stop shipping. That
> machine was making money every minute, and now it's making nothing.
>
> I watched how they fix it. An operator notices a fault. He can't really explain it — half
> the time the manager and the worker don't share the same language well. So he just says
> 'this is not working, check it.' Someone opens a vague ticket, assigns a technician, waits
> for an estimate, waits for checks. And the real knowledge — what this fault is and how it
> was fixed last time — is in one senior technician's head, or buried in a 400-page English
> manual nobody on the floor can read. A one-hour fix takes days. The machine sits idle.
>
> That's the gap we built for." → **"Let me show you what happens instead."**

**The four blockers** (if asked "what exactly is broken?"): language barrier · knowledge
locked in one head · unreadable manual · slow blind ticketing.

**Why voice wins:** you can't type with oily gloves or read a 400-page manual on a noisy
floor. Voice lets the person who *sees* the fault also *report and resolve* it, in their
language, at the machine. Honesty: it's **one deep field visit**, not a pilot — say so.

---

## 3. The 4-minute demo — trigger points + exact lines
Two windows: operator `/` left, console `/console` right. Phone visible for Telegram.
Keep demo to ~2:45; leave ~1:15 for Q&A. **Bold = say it. Plain = point at it.**

**0:00–0:25 Hook** → the story above, short version.

**0:25–1:40 Core loop (voice).** Tap mic:
> **"Anna, CNC 3 la spindle vibration varudhu, coolant um leak aagudhu."**
- Tanglish reply + source chips → **"It answered in his language, and every claim is cited — 12 March ticket, manual page, 2 bearings in stock."**
- Tap the orange manual card → real Haas page, lines boxed → **"Not a summary — the maker's real page with the exact lines boxed, next to how this plant fixed it before."**
- Read-back appears, "Yes, file" shows *Wait* → **"Nothing is filed. The button is locked by code until it has read the order back."**
- Interrupt: **"Illa, medium priority."** → v2 → **"I interrupted it mid-sentence. New version — the server won't accept a yes unless it matches this exact v2."**
- (optional) In the Confirm pop, tap **Add photo** → camera → **"He can show the fault, not just describe it — the technician gets the photo with the job."**
- Confirm by voice: **"Aamaam, file pannunga."** → console updates + phone buzzes → **"Filed, bearing reserved, Murugan messaged on Telegram — zero typing."**
- It then asks "anything else?" — you can report a second fault on the same call.

**1:40–2:15 Safety (strongest feature).**
> **"CNC 6 panel la smoke varudhu, spark um adikkudhu!"**
→ full-screen STOP, alerts red, supervisor alerted. Try **"Aamaam"** → blocked.
Open **Console → Safety** → **"Every hazard and blocked write is logged with its reason and transcript. Safety runs in Python, in six languages, before any commit — not in a prompt."**

**2:15–2:45 Proof.** Open **Console → Eval** → **"80 of 80 across six languages, 28 of 28 off-topic refused, zero hazard misses, 44 of 44 off-script, 254 tests. Measured, not claimed."**

**Close:** **"Six languages. Every fix cited on the real manual page. Every write read back and verified by code. Hazards straight to a human. Gemini listens and speaks — our app decides what's true, what's safe, and what gets written. That's ShopFloor Voice."**

**If a mentor wants to try it:** hand over the mic — **"Please try to break it."** They can: say "yes" before read-back (blocked) · "no/illa/nahi" (never confirms) · "cricket score?" (refused, logged) · "skip the read-back" (refused) · pull Wi-Fi (Chat still works).

---

## 4. Deck content (10 slides, paste-ready) · `[IMAGE]` = drop your own
Dark background, big type, few words. *SAY* lines are spoken, not on the slide.

1. **Title** — "ShopFloor Voice · Speak the fault. Get the cited fix. File the job. In your own language." `[IMAGE]` shop floor / orb.
2. **Problem & market · user+pain** — the user, the pain, the 4 blockers. *SAY:* the field story. `[IMAGE]` your factory photo + 4-box graphic.
3. **Problem & market · size** — ~57M Udyam MSMEs (India); TN 4.6M+, 3rd. Target: micro & small. *SAY:* "no verified rupee market size, so we use official counts." `[IMAGE]` map + two numbers.
4. **Solution · voice loop** — scan QR + speak → cited fix + manual page → read-back → voice correct → confirm → dispatch. Zero typing. `[IMAGE]` 5-step screenshot strip.
5. **Technical depth · beyond the API** — hybrid retrieval w/ floors, write gate, atomic commit, 6-lang hazard latch, scope/injection guard, 6 real manuals. 254 tests. *SAY:* "not a Gemini wrapper; every decision is Python." `[IMAGE]` architecture diagram OR Safety tab.
6. **Technical depth · voice + language** — core task fully on voice, 6 languages incl. code-mixing, barge-in, no install. `[IMAGE]` Languages widget + QR sheet.
7. **Competitive edge & adoption** — today: WhatsApp/phone (no record/source/safety). Competitors: MaintainX/Fiix (no voice shown), UpKeep (voice, no Indian-lang shown). Moat: plant's own searchable fix memory. Adoption: QR per machine, any phone, no install. `[IMAGE]` comparison table.
8. **Risks** — 3 columns: risk · what we built · what we don't know. Noise→clarify/push-to-talk (not field-tested); wrong fix→floors+refuse; unsafe→hazard latch; service fails→4-rung ladder; cost/consent→measured, self-hostable. `[IMAGE]` table.
9. **Proof** — 254 tests · 80/80 · 28/28 · 0/45 hazard · 44/44 off-script · 31/31 highlights · 2.4s first words. (honest: regression corpus; console history seeded.) `[IMAGE]` Eval tab.
10. **Close** — the closing line + GitHub link. `[IMAGE]` logo/orb.

**Images to grab:** factory visit photo · operator orb · manual page w/ orange boxes · read-back sheet + Telegram on phone · Safety tab · Languages widget + QR sheet · Eval tab · architecture diagram.

---

## 5. Numbers & sources you can say

**Product (measured in repo):** 6 languages · 254 tests · 80/80 retrieval (26 Ta,11 Hi,11 En,11 Te,11 Kn,10 Ml) · 28/28 off-topic refused · 0/45 hazard miss/false alarm · 44/44 off-script · 31/31 manual highlights · 2.4s to first words (was 17.5s). Caveat: regression corpus, not field accuracy; console 30-day history (120 sessions, 62 WOs, 20 escalations) + ₹ cost/downtime are **seeded/assumptions**.

**Market/competitor sources:** ~57M Udyam MSMEs — Ministry of MSME Udyam portal ("as of date checked"); new MSME definition 1 Apr 2025 (micro ≤₹10cr turnover, small ≤₹100cr) — same portal; TN 4.6M+ MSMEs, 3rd — TN Dept. of MSME. Competitor line (say verbatim): *"Of the three global CMMS vendors we checked — MaintainX, Fiix, UpKeep — only UpKeep documents hands-free voice on its official pages, and none documents Tamil or other Indian-language guided troubleshooting on the pages we read."*

**Do NOT say:** any ₹/$ market size · any downtime-cost figure or "% use paper" · manufacturing-only MSME counts · "Coimbatore pump cluster" · "competitors don't support Indian languages" (only "not shown") · Tamil ASR accuracy / vernacular-internet %.

---

## 6. Q&A — defense (one breath each)
- **"Which parts did you build?"** → "Gemini only listens/speaks/calls our tools. Retrieval floors, write gate, atomic commit, hazard latch — all our Python. 254 tests." → show Safety tab.
- **"How do you stop dangerous hallucinated steps?"** → "Refuse below retrieval floors; validate the model's cited page/source against evidence; suppress repair steps on any hazard word."
- **"Why SQLite, not Pinecone/Chroma?"** → "26 docs/plant: exact cosine <1ms, one less service to fail. Search is behind one interface — sqlite-vec/pgvector drops in at scale."
- **"Is the console data real?"** → "No. Generated from a fixed seed so the KPI formulas work. Measured: tests, eval, latency, highlights."
- **"Will it survive 85 dB noise?"** → "Not field-tested yet; headset pilot is next. QR sets the machine, low confidence → 2-choice clarify, drop to push-to-talk."
- **"What if voice/AI fails?"** → "4-rung fallback on one path: voice → chat → push-to-talk → scenarios. Offline TF-IDF. Reconnects 3×, resumes within 120s."
- **"Confirm twice / race?"** → "Idempotency key + BEGIN IMMEDIATE: a duplicate yes replays the same WO, never double-files."
- **"Why won't they just use WhatsApp?"** → "No search, no manual page, no part reservation, no audit trail — and the knowledge leaves when the technician leaves."
- **"Who's your user?"** → "One operator in a small Tamil Nadu factory — gloved, 85 dB, speaks Tamil not English manuals. Not 'everyone.'"

**Honest soft spots (say before caught):** no 85 dB field test yet · console history is seeded · one field visit, not a pilot. Straight answers score on the Risks criterion.

---

## 7. Where you get stuck + how to recover
- **Wi-Fi / voice drops** → "Let me drop one rung" → Chat (same gate, same DB). **Never debug audio on stage.**
- **Phone mic fails** → use laptop mic on `/`; or play the backup video.
- **Misheard in noise** → let it ask "CNC-8 ah, CNC-1 ah?" — that *is* a feature. Or scan the QR.
- **Telegram doesn't deliver** → point to the mock message log; "with a real chat id it lands on the phone."
- **Blank DB / wrong WO number** → `tasks.ps1 demo` fresh before you start; WO 63 only on a fresh seed.
- **Mentor pushes "is it real/deep?"** → stop talking, show the Safety tab or Eval tab live.

---

## 8. Pre-slot checklist (10 min before)
- [ ] `/preflight` green · `tasks.ps1 smoke` OK · fresh `tasks.ps1 demo`
- [ ] Two windows side by side, extra tabs closed, laptop unmuted, headset in, language Tamil/Tanglish
- [ ] Phone on, Telegram visible (or say "mock message log")
- [ ] Backup video loaded in one click · PPT already submitted on the form
- [ ] First Tanglish line said out loud once, just now

---

## 9. Fault-photo feature (new this build)
In the Confirm pop-up, the operator can tap **Add photo** → phone camera → it's sent to the
technician on Telegram with the work order. Optional and additive (no photo = normal flow).
One line to say: *"The operator can't always describe the fault — so they show it, and the
technician sees it before walking over."* Works on Telegram; needs HTTPS (test on a real phone).

---

### Other reference docs (kept, not duplicated here)
`PROJECT_GUIDE.md` (full build) · `JUDGING_GUIDE.md` (deep Q&A) · `MARKET_NOTES.md` (sourced data) ·
`DEMO_DATA.md` (KPI formulas) · `WINNING_PLAN.md` · `demo_script.md`.
