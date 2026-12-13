"""Generate the ShopFloor Voice pitch deck as an EDITABLE PowerPoint (.pptx).

Run:  .venv/bin/python docs/build_pptx.py  ->  docs/ShopFloor_Voice_Deck.pptx

Covers all 4 × 25% PPT/Round-2 scoring areas AND supports the Round 1 (4-min)
demo rubric (Build depth 50% | Live reliability 20% | Voice-first 15% | User fit 15%).
Every slide includes speaker notes written to match the presenter's story.
"""
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "ShopFloor_Voice_Deck.pptx"
SCREENS = ROOT / "screens"

# 16:9 widescreen
EMU_W, EMU_H = Inches(13.333), Inches(7.5)

# Palette
INK = RGBColor(0x14, 0x16, 0x2B)       # deep indigo background
PANEL = RGBColor(0x1E, 0x21, 0x3A)     # card surface
PANEL_ALT = RGBColor(0x25, 0x29, 0x47) # subtle highlight surface
WHITE = RGBColor(0xF6, 0xF5, 0xFF)
FAINT = RGBColor(0xA3, 0xA8, 0xCC)
INDIGO = RGBColor(0x8B, 0x7C, 0xF0)
TEAL = RGBColor(0x1A, 0xD1, 0xA5)
PINK = RGBColor(0xF0, 0x5B, 0x92)
AMBER = RGBColor(0xF0, 0xA5, 0x1E)

prs = Presentation()
prs.slide_width = EMU_W
prs.slide_height = EMU_H
BLANK = prs.slide_layouts[6]


def slide():
    s = prs.slides.add_slide(BLANK)
    r = s.shapes.add_shape(1, 0, 0, EMU_W, EMU_H)
    r.fill.solid()
    r.fill.fore_color.rgb = INK
    r.line.fill.background()
    r.shadow.inherit = False
    return s


def box(s, x, y, w, h, fill=None, line=None):
    shp = s.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(1)
    shp.shadow.inherit = False
    return shp


def text(s, x, y, w, h, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         space_after=5, line_spacing=1.08):
    """runs: list of paragraphs; each para is list of (txt, size, color, bold)."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        p.space_before = Pt(0)
        p.line_spacing = line_spacing
        for (txt, size, color, bold) in para:
            r = p.add_run()
            r.text = txt
            r.font.size = Pt(size)
            r.font.color.rgb = color
            r.font.bold = bold
            r.font.name = "Calibri"
    return tb


def tag(s, label, color):
    box(s, 10.15, 0.45, 2.55, 0.44, fill=color)
    text(s, 10.15, 0.49, 2.55, 0.36, [[(label, 11.5, INK, True)]],
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def header(s, kicker, title, kcolor=INDIGO):
    text(s, 0.7, 0.42, 9.2, 0.4, [[(kicker, 13, kcolor, True)]])
    text(s, 0.7, 0.80, 11.8, 0.9, [[(title, 28, WHITE, True)]], line_spacing=1.02)


def notes(s, body):
    s.notes_slide.notes_text_frame.text = body


def footer(s, num, total=10):
    text(s, 0.7, 7.05, 10.0, 0.3,
         [[("ShopFloor Voice  ·  Scaler × Wispr: India Runs on Voice", 10, FAINT, False)]])
    text(s, 11.8, 7.05, 0.9, 0.3,
         [[(f"{num} / {total}", 10, FAINT, True)]], align=PP_ALIGN.RIGHT)


# ================================================================ 1. TITLE
s = slide()
box(s, 0, 2.55, 13.333, 0.06, fill=INDIGO)
text(s, 0.9, 1.35, 11.5, 1.1, [[("ShopFloor Voice", 54, WHITE, True)]])
text(s, 0.9, 2.78, 11.5, 1.5,
     [[("Breaking the shop-floor dependency chain — by voice.", 24, WHITE, False)],
      [("One spoken fault report gives the operator the cited fix, the technician the exact manual page & part, and the supervisor live control — in 6 Indian languages.", 16, FAINT, False)]],
     line_spacing=1.18)
box(s, 0.9, 4.75, 11.5, 0.95, fill=PANEL)
text(s, 1.15, 4.92, 11.0, 0.65,
     [[("6 languages (incl. Tanglish & Hinglish)   ·   80/80 retrieval   ·   0/45 hazard misses   ·   44/44 off-script   ·   2.4 s first words   ·   Mobile QR + Laptop Console", 14.5, TEAL, True)]],
     anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.9, 6.25, 11.5, 0.5,
     [[("Scaler × Wispr  ·  India Runs on Voice Finale  ·  13 December 2026", 13, INDIGO, True)]])
notes(s,
"""OPENING (~20 seconds):
"From my personal experience seeing factory floors, the biggest hidden bottleneck isn't just broken machines — it's human dependency.
When a machine stops, the operator tries to explain the issue across a language barrier with limited technical context. The technician or supervisor misunderstands a vague report, lacks the machine's past fix history, and a repair that should take minutes stretches into days or weeks.

ShopFloor Voice breaks that dependency. The moment an operator speaks the fault in their own language on a mobile QR or shop-floor laptop, everyone gets everything at once: the operator gets the cited fix, the technician gets the exact manual page and spare part, and the supervisor gets live control — with safety enforced in code."
""")


# ================================================================ 2. PROBLEM & EVIDENCE (25%)
s = slide(); tag(s, "PROBLEM & MARKET 25%", AMBER)
header(s, "THE CORE PROBLEM WE ARE SOLVING: DEPENDENCY",
       "We picked a shop-floor niche to demo how breaking dependency works.", AMBER)

chain = [
    ("1. Vague & Misunderstood", "Operator takes the issue to the technician/supervisor, but without deep technical context the report is vague and easily misunderstood.", PINK),
    ("2. Language & Knowledge Gap", "Language barrier (Tamil/Hindi vs English manuals) + knowledge difference: operator lacks context, and technician lacks past fix data.", AMBER),
    ("3. Long Process & Downtime", "Difficult to communicate back and forth — when a machine goes down, hunting knowledge and waiting for people takes days or weeks.", PINK),
]
x = 0.7
for title, desc, col in chain:
    box(s, x, 1.95, 3.85, 2.60, fill=PANEL)
    box(s, x, 1.95, 3.85, 0.08, fill=col)
    text(s, x + 0.22, 2.15, 3.4, 0.42, [[(title, 15.5, col, True)]])
    text(s, x + 0.22, 2.62, 3.4, 1.80, [[(desc, 13, WHITE, False)]], line_spacing=1.16)
    x += 4.04

box(s, 0.7, 4.75, 11.93, 2.10, fill=PANEL_ALT, line=TEAL)
text(s, 0.95, 4.88, 11.4, 0.36, [[("FROM PERSONAL EXPERIENCE → WHAT IF EVERYONE GETS EVERYTHING AT REPORT TIME?", 12.5, TEAL, True)]])
text(s, 0.95, 5.26, 11.4, 1.48,
     [[("•  Why this niche: ", 13, WHITE, True),
       ("Picked operator → technician handoffs in small factories from personal experience, where dependency causes the worst machine downtime.", 13, FAINT, False)],
      [("•  Our data-layer fix: ", 13, WHITE, True),
       ("Even if the operator lacks context or the technician lacks data, one voice report gives everyone the cited fix, manual page, and spare part instantly.", 13, FAINT, False)],
      [("•  Usability feedback added: ", 13, WHITE, True),
       ("Testers asked for zero-install use anywhere — now works on Mobile (QR at the machine) and Laptop (Supervisor Console).", 13, FAINT, False)]],
     line_spacing=1.15)
footer(s, 2)
notes(s,
"""SAY THIS (~35 seconds), hits PROBLEM & EVIDENCE (25%):
"The real problem we are solving is dependency. In both small and large organizations, major downtime happens because of human dependency — so we picked a clear shop-floor niche to demonstrate how our prototype works, based on my personal experience.

When a machine has an issue, the operator reports it to a technician, and five dependency problems hit at once:
1. Vague & misunderstood reports — the operator lacks technical context, so the issue gets miscommunicated.
2. Language barrier — operators speak Tamil, Hindi, or regional languages while manuals are in English.
3. Knowledge difference — the operator doesn't have technical depth, and even the technician may not have that machine's past repair data.
4. Long communication process — back-and-forth calls, walking off the floor, hunting for manuals.
5. Slow fixes — when a machine goes down, getting the right context and fixing it can drag on for days or weeks.

So we asked: what if we put a data layer in the middle and give EVERYONE everything the moment the issue is reported? People tested our prototype and gave usability feedback too — which we added, so it works on any mobile phone right at the machine via QR and on any laptop for the supervisor."
""")


# ================================================================ 3. USER & MARKET (25%)
s = slide(); tag(s, "PROBLEM & MARKET 25%", AMBER)
header(s, "WHO WE SERVE & MARKET SCALE",
       "Built for micro & small factories first — starting in Tamil Nadu.", AMBER)

box(s, 0.7, 1.95, 5.8, 4.85, fill=PANEL)
text(s, 0.95, 2.15, 5.3, 0.45, [[("EXACT TARGET USER (NOT 'EVERYONE')", 14, AMBER, True)]])
text(s, 0.95, 2.65, 5.3, 3.9,
     [[("Primary beachhead: ", 14, WHITE, True), ("Micro & small discrete manufacturers (CNC machining, pumps, power looms) in industrial clusters like Hosur & Coimbatore.", 14, FAINT, False)],
      [("", 6, WHITE, False)],
      [("3 roles served by one data layer:", 14, TEAL, True)],
      [("•  Operator (mobile QR): ", 13.5, WHITE, True), ("Gloves on, 85 dB noise, speaks local/mixed language; needs step-by-step guidance without technical jargon.", 13.5, FAINT, False)],
      [("•  Technician (WhatsApp/Telegram): ", 13.5, WHITE, True), ("Needs exact machine ID, past fix history, manual page, and reserved spare part — not vague calls.", 13.5, FAINT, False)],
      [("•  Supervisor / Manager (Console): ", 13.5, WHITE, True), ("Needs live floor map, hazard alerts, MTTR, knowledge gaps, and fix approvals.", 13.5, FAINT, False)]],
     line_spacing=1.15)

box(s, 6.75, 1.95, 5.88, 4.85, fill=PANEL)
text(s, 7.0, 2.15, 5.4, 0.45, [[("VERIFIED MARKET SCALE (OFFICIAL SOURCES)", 14, TEAL, True)]])
text(s, 7.0, 2.70, 5.4, 1.15,
     [[("~57.0 Million", 34, WHITE, True)],
      [("Udyam-registered MSMEs in India (Ministry of MSME live portal, checked 2026; covers all MSMEs across sectors).", 12.5, FAINT, False)]])
text(s, 7.0, 4.05, 5.4, 1.15,
     [[("4.6 Million+", 34, AMBER, True)],
      [("MSMEs in Tamil Nadu — 3rd largest in India (TN Dept. of MSME), with auto/EV & textile clusters.", 12.5, FAINT, False)]])
box(s, 7.0, 5.35, 5.38, 1.25, fill=PANEL_ALT)
text(s, 7.15, 5.45, 5.08, 1.05,
     [[("April 2025 MSME brackets: Micro ≤ ₹2.5 cr inv. / ₹10 cr turnover; Small ≤ ₹25 cr / ₹100 cr.", 12, WHITE, False)],
      [("Honest note: We quote official MSME counts rather than unverified ₹ market-size estimates.", 11.5, TEAL, False)]],
     line_spacing=1.12)
footer(s, 3)
notes(s,
"""SAY (~25 seconds), hits MARKET OPPORTUNITY (25%):
"Dependency happens in large plants too, but our beachhead is micro and small factories — auto parts, pumps, textiles — where there is no enterprise CMMS and losing one technician stalls a machine.
India has about 57 million Udyam-registered MSMEs across sectors, and Tamil Nadu alone has over 4.6 million — third in India. Notice we intentionally quote official Udyam and TN MSME figures rather than inventing an unverified rupee market-size number."
""")


# ================================================================ 4. SOLUTION: EVERYONE GETS EVERYTHING (15% VOICE + 15% FIT)
s = slide(); tag(s, "USER FIT 15%", AMBER)
header(s, "THE SOLUTION: ONE VOICE REPORT → SHARED DATA LAYER",
       "The moment an issue is reported, everyone gets what they need.", TEAL)

# Mobile screenshot left
box(s, 0.7, 1.88, 2.85, 4.95, fill=PANEL)
s.shapes.add_picture(str(SCREENS / "operator_phone.png"), Inches(0.85), Inches(2.0), height=Inches(4.7))

# Middle cards for 3 personas
roles = [
    ("OPERATOR (Mobile QR / Laptop)", "Even without deep technical context: speaks in Tanglish/Hindi/English → gets cited plant fix + exact maker-manual page with orange boxed lines + safety stop if hazardous.", TEAL),
    ("TECHNICIAN (WhatsApp + Telegram)", "Even without prior machine history in memory: instantly receives machine ID, symptom, priority, reserved spare-part SKU, and manual page reference.", INDIGO),
    ("MANAGER / SUPERVISOR (Console)", "Live floor status, MTTR & repeat-fault KPIs, safety blocks, knowledge gaps, and one-click approval before new fixes become searchable.", AMBER),
]
ry = 1.88
for rtitle, rdesc, rcol in roles:
    box(s, 3.78, ry, 3.95, 1.55, fill=PANEL)
    box(s, 3.78, ry, 0.08, 1.55, fill=rcol)
    text(s, 3.98, ry + 0.12, 3.6, 0.35, [[(rtitle, 12.5, rcol, True)]])
    text(s, 3.98, ry + 0.45, 3.6, 1.0, [[(rdesc, 11.5, WHITE, False)]], line_spacing=1.12)
    ry += 1.70

# Console screenshot right
box(s, 7.95, 1.88, 4.7, 4.95, fill=PANEL)
text(s, 8.15, 2.02, 4.3, 0.35, [[("Supervisor Console (Live SSE Updates)", 12.5, INDIGO, True)]])
s.shapes.add_picture(str(SCREENS / "console_overview.png"), Inches(8.1), Inches(2.45), width=Inches(4.4))
text(s, 8.15, 5.38, 4.3, 1.3,
     [[("•  Mobile HTTPS tunnel + QR sticker per machine", 11.5, FAINT, False)],
      [("•  Live MTTR, downtime, repeat faults, stock & gaps", 11.5, FAINT, False)],
      [("•  Zero app install — works in any phone/laptop browser", 11.5, TEAL, True)]],
     line_spacing=1.15)
footer(s, 4)
notes(s,
"""SAY (~25 seconds):
"What if we give everyone everything the moment an issue is reported?
On the left is the operator's mobile screen — no app install, just scan the QR on CNC-3 and talk.
Even if the operator doesn't know the technical details, it guides them and shows the exact boxed manual page.
Even if the technician wasn't on shift last month, they immediately get the machine ID, past repair, reserved bearing, and manual page on WhatsApp and Telegram.
And on the right, the manager sees the entire plant update live on the console."
""")


# ================================================================ 5. VOICE-FIRST END-TO-END FLOW (15%)
s = slide(); tag(s, "VOICE-FIRST 15%", TEAL)
header(s, "VOICE-FIRST WORKFLOW (ZERO TYPING)",
       "From fault report to filed job & technician dispatch in one call.", TEAL)

steps = [
    ("1", "QR + Speak", "Scan /m/CNC-3 QR (pre-binds machine) & speak fault in Tanglish, Hindi, Telugu, Kannada, Malayalam, or English."),
    ("2", "Cited Fix + PDF", "Hybrid search finds plant ticket + pops real Haas/Grundfos/Bucher PDF page with orange boxed lines & spare stock."),
    ("3", "Spoken Read-Back", "Agent drafts the work order and reads it aloud. The 'Yes, file' button stays disabled until read-back finishes."),
    ("4", "Barge-In Correction", "Interrupt mid-sentence ('Illa, medium priority') → agent stops immediately, creates v2, reads back v2."),
    ("5", "Voice Yes → Dispatch", "Say 'Aamaam' → atomic SQLite commit reserves stock & pings technician on WhatsApp + Telegram."),
]
x = 0.7
for n, t, d in steps:
    box(s, x, 2.05, 2.35, 3.85, fill=PANEL)
    box(s, x + 0.2, 2.25, 0.65, 0.65, fill=TEAL)
    text(s, x + 0.2, 2.30, 0.65, 0.55, [[(n, 20, INK, True)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.2, 3.08, 1.95, 0.55, [[(t, 14.5, WHITE, True)]])
    text(s, x + 0.2, 3.68, 1.95, 2.05, [[(d, 12.2, FAINT, False)]], line_spacing=1.15)
    x += 2.47

box(s, 0.7, 6.12, 11.93, 0.72, fill=PANEL_ALT)
text(s, 0.95, 6.20, 11.4, 0.56,
     [[("Works in 6 Indian languages + code-mixing: ", 13, TEAL, True),
       ("Tamil/Tanglish, Hindi/Hinglish, English, Telugu, Kannada, Malayalam — plus spoken number rules ('moonu' → 3, 'teen' → 3).", 13, WHITE, False)]],
     anchor=MSO_ANCHOR.MIDDLE)
footer(s, 5)
notes(s,
"""LIVE DEMO BEAT (hit VOICE-FIRST 15%):
Tap the mic and say: "Anna, CNC 3 la spindle vibration varudhu, coolant um leak aagudhu."
Show the orange Haas VF-2 p.375 card with boxed sentences.
Wait for read-back (v1 high), interrupt mid-sentence: "Illa, medium priority" -> flips to v2.
Say: "Aamaam, file pannunga." -> Console updates live and phone buzzes with Telegram + WhatsApp!
""")


# ================================================================ 6. TECHNICAL DEPTH BEYOND APIS (25% / 50%)
s = slide(); tag(s, "TECH / BUILD DEPTH", INDIGO)
header(s, "WHAT WE BUILT BEYOND THE APIS (~9,500+ LINES IN PYTHON)",
       "Gemini only listens & speaks. Our code decides what is true and safe.", INDIGO)

text(s, 0.7, 1.82, 11.9, 0.42,
     [[("Of ~10,174 lines in app/, only ~606 lines call Gemini, Telegram, or Twilio APIs. Everything else is deterministic engineering:", 14, FAINT, False)]])

rows = [
    ("Hybrid Retrieval + Floors", "TF-IDF + gemini-embedding-001 (768-d cached in SQLite), score = 0.6 semantic + 0.4 lexical, hard floors 0.20 / 0.75, machine-family isolation, auto gap logging.", "retrieval.py"),
    ("Versioned Write Gate", "Server state machine: readback_issued → readback_spoken → operator_replied → hmac digest check; 6-language negation ('illa/nahi/vaddu') blocks writes.", "gate.py"),
    ("Atomic + Idempotent DB", "SQLite WAL + WRITE_LOCK + BEGIN IMMEDIATE: work order + spare part decrement (WHERE stock>0) + idempotency key + notify in 1 transaction.", "db.py / service.py"),
    ("Hazard Latch & Scope", "6-language hazard detection locks writes & alerts supervisor; prompt-injection & off-topic firewall ('skip read-back', 'cricket') logs gate_block.", "languages.py / scope.py"),
    ("PDF Highlight Engine", "6 real OEM manuals bundled offline (Haas, Grundfos, Bucher, Laxmi, AWET); pypdfium2 renders pages & locates exact sentence bounding boxes.", "manuals.py"),
    ("Custom Call Controller", "WebSocket /ws/call, HMAC-signed 120 s tokens, 16 kHz AudioWorklet, barge-in flush, 3× reconnect, and supervisor approval before new fixes index.", "voice/call.py / ingest.py"),
]
y = 2.32
for name, desc, where in rows:
    box(s, 0.7, y, 11.93, 0.70, fill=PANEL)
    text(s, 0.88, y + 0.05, 2.75, 0.60, [[(name, 13.5, INDIGO, True)]], anchor=MSO_ANCHOR.MIDDLE)
    text(s, 3.68, y + 0.04, 7.15, 0.62, [[(desc, 11.5, WHITE, False)]], anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.05)
    text(s, 10.90, y + 0.05, 1.60, 0.60, [[(where, 10.5, TEAL, True)]], anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.RIGHT)
    y += 0.76
footer(s, 6)
notes(s,
"""MENTOR Q1 ANSWER ("Which parts did you build yourselves?"):
"Out of ~10,174 lines of code in app/, only ~606 lines talk to Gemini, Telegram, or Twilio. Everything that enforces truth and safety runs in deterministic Python: hybrid retrieval with score floors and machine-family filters, our PDF bounding-box highlighter, the versioned read-back write gate, the 6-language hazard latch and scope firewall, and atomic SQLite transactions."
""")


# ================================================================ 7. SAFETY + LIVE RELIABILITY (20%)
s = slide(); tag(s, "RELIABILITY 20%", TEAL)
header(s, "LIVE RELIABILITY & OFF-SCRIPT SAFETY",
       "4-rung fallback ladder + audited safety blocks — try to break it.", PINK)

# Left: Fallback ladder + off-script table
box(s, 0.7, 1.88, 6.9, 2.35, fill=PANEL)
text(s, 0.92, 2.02, 6.4, 0.35, [[("4-Rung Fallback Ladder (One Code Path, Same Write Gate)", 13.5, TEAL, True)]])
text(s, 0.92, 2.42, 6.4, 1.7,
     [[("1. Gemini Live Voice (/ws/call) — real-time native audio + barge-in", 12, WHITE, False)],
      [("2. Text Chat — same session & tools if mic/Live drops", 12, WHITE, False)],
      [("3. Push-to-Talk — audio clip or browser speech fallback", 12, WHITE, False)],
      [("4. Offline Scenarios + Pure-Python TF-IDF — works with zero internet", 12, WHITE, False)]],
     line_spacing=1.18)

box(s, 0.7, 4.38, 6.9, 2.48, fill=PANEL)
text(s, 0.92, 4.50, 6.4, 0.35, [[("Off-Script Mentor Tests → Server Response", 13.5, AMBER, True)]])
trt = [
    ("Say 'yes' before read-back", "Blocked (readback_not_spoken)"),
    ("Say 'yes' twice / double-tap", "1 WO only (commits idempotency key)"),
    ("Say 'illa / nahi / vaddu / wait'", "Never confirms (6-lang negation)"),
    ("'Cricket score' / 'Skip read-back'", "Refused & logged on Safety screen"),
    ("Mention smoke / sparks / shock", "Red STOP + writes locked + supervisor alert"),
]
yy = 4.90
for a, b in trt:
    text(s, 0.92, yy, 3.25, 0.34, [[(a, 11.2, WHITE, False)]])
    text(s, 4.20, yy, 3.25, 0.34, [[(b, 11.2, TEAL, True)]])
    yy += 0.36

# Right: Safety console screenshot
box(s, 7.82, 1.88, 4.81, 4.98, fill=PANEL)
text(s, 8.02, 2.02, 4.4, 0.35, [[("Console → Safety (Every Block Audited)", 12.5, PINK, True)]])
s.shapes.add_picture(str(SCREENS / "console_safety.png"), Inches(7.98), Inches(2.45), width=Inches(4.5))
text(s, 8.02, 5.42, 4.4, 1.25,
     [[("•  Every hazard, off-topic, prompt injection & stale write is logged with reason + transcript.", 11.5, FAINT, False)],
      [("•  Live calls auto-reconnect 3× & resume within 120 s.", 11.5, WHITE, False)]],
     line_spacing=1.15)
footer(s, 7)
notes(s,
"""MENTOR Q2 ANSWER ("What happens if the voice or AI service fails?"):
"If Gemini Live or Wi-Fi drops, we drop one rung down our 4-rung fallback ladder — Chat, Push-to-Talk, or Scripted Scenarios — while retrieval falls back to pure-Python TF-IDF with multilingual symptom expansion. Every rung goes through the exact same WriteGate and SQLite commit path."
In Round 1 at 2:25, invite the mentor to test off-script and open Console -> Safety!
""")


# ================================================================ 8. COMPETITIVE EDGE, MOAT & ADOPTION (25%)
s = slide(); tag(s, "EDGE & ADOPTION 25%", INDIGO)
header(s, "COMPETITIVE EDGE, MOAT & ADOPTION PLAN",
       "Why factories switch from WhatsApp — and why global CMMS misses this.", INDIGO)

# Left: Competitor comparison (sourced from docs/MARKET_NOTES.md)
box(s, 0.7, 1.88, 7.25, 3.25, fill=PANEL)
text(s, 0.92, 2.02, 6.8, 0.35, [[("HOW IT'S SOLVED TODAY VS. SHOPFLOOR VOICE (Official Pages Checked)", 12.5, INDIGO, True)]])
comp = [
    ("WhatsApp / Calls", "Fast, zero setup", "No search, no manual page, no safety gate; knowledge leaves with the tech.", PINK),
    ("MaintainX / Fiix", "Strong desktop/mobile CMMS ($)", "No voice workflow found on checked product pages; English UI.", FAINT),
    ("UpKeep (Nova)", "Voice notes → work orders ($24+/mo)", "No Tamil or Indian-language guided troubleshooting documented on checked pages.", FAINT),
    ("ShopFloor Voice", "6 Indian languages + QR + Safety Gate", "Cited OEM page + past plant fixes + code-enforced write gate + Telegram/WA.", TEAL),
]
cy = 2.45
for name, has, gap, col in comp:
    box(s, 0.92, cy, 6.8, 0.60, fill=PANEL_ALT)
    text(s, 1.05, cy + 0.05, 1.85, 0.50, [[(name, 11.5, col, True)]], anchor=MSO_ANCHOR.MIDDLE)
    text(s, 2.95, cy + 0.05, 1.75, 0.50, [[(has, 10.5, WHITE, False)]], anchor=MSO_ANCHOR.MIDDLE)
    text(s, 4.75, cy + 0.05, 2.88, 0.50, [[(gap, 10.2, FAINT, False)]], anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.02)
    cy += 0.66

# Bottom left: Realistic Adoption Estimate
box(s, 0.7, 5.28, 7.25, 1.55, fill=PANEL, line=TEAL)
text(s, 0.92, 5.40, 6.8, 0.35, [[("REALISTIC ADOPTION TARGET (BOTTOM-UP PILOT PATH)", 12.5, TEAL, True)]])
text(s, 0.92, 5.78, 6.8, 0.95,
     [[("•  Phase 1 (Months 1–3): ", 12, WHITE, True), ("5–10 pilot workshops in Hosur/Coimbatore CNC & pump clusters (~10 machines each = 50–100 QR endpoints, ~150 operators/techs).", 11.5, FAINT, False)],
      [("•  Phase 2 (Year 1 target): ", 12, WHITE, True), ("100 small plants via District Industries Centres & OEM dealer networks (~1,000 machines, ~1,500–2,000 active shop-floor users).", 11.5, FAINT, False)]],
     line_spacing=1.15)

# Right: 3-Pillar Moat
box(s, 8.18, 1.88, 4.45, 4.95, fill=PANEL)
text(s, 8.40, 2.06, 4.0, 0.4, [[("WHY IT'S HARD TO COPY (MOAT)", 13.5, AMBER, True)]])
moats = [
    ("1. Proprietary Plant Fix Graph (Data)", "Every closed work order reviewed by a supervisor becomes a cited, plant-specific fix. Competitors can copy voice; they don't have each factory's approved repair memory.", TEAL),
    ("2. Safety & Vernacular Lexicon (Trust)", "Code-enforced WriteGate, machine-family isolation, 6-language hazard/negation rules, and 44/44 off-script safety verification.", INDIGO),
    ("3. Zero-Friction QR Rollout (Distribution)", "Print 1 QR sheet per factory, upload existing PDFs/CSVs in Docs tab, zero app install, works on existing WhatsApp/Telegram.", AMBER),
]
my = 2.58
for mt, md, mc in moats:
    box(s, 8.40, my, 4.0, 1.32, fill=PANEL_ALT)
    text(s, 8.55, my + 0.10, 3.7, 0.32, [[(mt, 12, mc, True)]])
    text(s, 8.55, my + 0.44, 3.7, 0.80, [[(md, 10.8, WHITE, False)]], line_spacing=1.12)
    my += 1.44
footer(s, 8)
notes(s,
"""SAY (~30 seconds), hits COMPETITIVE EDGE & ADOPTION (25%):
"Today small factories rely on WhatsApp and phone calls — fast, but zero search, zero manual proof, and knowledge leaves when a senior tech quits. Global CMMS tools like MaintainX, Fiix, and UpKeep price in USD per seat and don't document Tamil or Indian-language troubleshooting on their pages.
Our moat is plant-specific approved repair memory + 6-language code-enforced safety + zero-install QR rollout. Our realistic Year-1 adoption path starts with 5–10 pilot workshops in Hosur/Coimbatore and scales to 100 plants (~1,000 machines) through industrial clusters."
""")


# ================================================================ 9. MEASURED PROOF (50% BUILD DEPTH)
s = slide(); tag(s, "BUILD DEPTH 50%", INDIGO)
header(s, "VALIDATION — MEASURED IN THIS REPO",
       "Run live on the Console Eval tab, not mocked on a slide.", INDIGO)

metrics = [
    ("80/80", "retrieval hit@3 across 6 languages (incl. Gemini eval)", TEAL),
    ("28/28", "off-topic queries refused cleanly", TEAL),
    ("0 / 0", "hazard misses / false alarms (45 cases)", PINK),
    ("44/44", "off-script safety pack passed", TEAL),
    ("31/31", "PDF manual highlights verified on page", AMBER),
    ("2.4 s", "to first spoken words (was 17.5 s w/ thinking)", AMBER),
    ("6", "languages (Tamil, Hindi, EN, TE, KN, ML)", INDIGO),
    ("254", "automated test suite cases (unit + WS + API)", INDIGO),
]
for i, (big, lbl, c) in enumerate(metrics):
    cx = 0.7 + (i % 4) * 3.05
    cy = 2.05 + (i // 4) * 2.15
    box(s, cx, cy, 2.85, 1.92, fill=PANEL)
    text(s, cx, cy + 0.25, 2.85, 0.9, [[(big, 38, c, True)]], align=PP_ALIGN.CENTER)
    text(s, cx + 0.15, cy + 1.18, 2.55, 0.62, [[(lbl, 11.8, FAINT, False)]], align=PP_ALIGN.CENTER, line_spacing=1.08)

box(s, 0.7, 6.40, 11.93, 0.50, fill=PANEL_ALT)
text(s, 0.9, 6.45, 11.5, 0.40,
     [[("Honest baseline note: Eval runs on our own 6-language corpus; console 30-day history is deterministically seeded until a real plant pilot.", 11.5, FAINT, False)]],
     anchor=MSO_ANCHOR.MIDDLE)
footer(s, 9)
notes(s,
"""SAY:
"Every number here is measurable in the Console Eval tab: 80/80 retrieval hit@3 across all six languages (just verified live on Gemini too), 28/28 off-topic refusals, 0 hazard misses across 45 cases, 44/44 off-script checks, 31/31 verified PDF manual highlights, and 2.4 s to first spoken words after turning thinking off."
Note: Be transparent that the 30-day console metrics are seeded (`demo_seed.py`) until a factory pilot connects real logs.
""")


# ================================================================ 10. RISKS, FALLBACKS & UNKNOWNS (25%)
s = slide(); tag(s, "RISKS & CHALLENGES 25%", PINK)
header(s, "RISKS, FALLBACKS & WHAT WE DON'T KNOW YET",
       "We know what can break on a factory floor — and answer straight.", PINK)

risks = [
    ("85 dB Factory Noise & Speech Errors",
     "QR sets machine ID upfront; low confidence triggers 2-choice clarify ('CNC-8 ah, CNC-1 ah?'); instant drop to Push-to-Talk or Chat.",
     "Not yet tested inside a live 85 dB plant; headset + floor pilot is next."),
    ("Wrong / Unsafe Fix (Accuracy)",
     "Calibrated score floors (0.20/0.75), machine-family isolation, citation validator, supervisor approval before indexing, 6-lang hazard latch.",
     "Real plant PDF/ticket messiness will require tuning ingestion & guides per plant."),
    ("API Cost & Network Drop",
     "Thinking off (2.4 s vs 17.5 s), SQLite embedding cache, cost/call tracked; drops to pure-Python TF-IDF + Chat offline.",
     "Exact monthly Gemini Live unit cost per active factory shift at scale."),
    ("Data Consent, Privacy & Security",
     "Self-hostable single container; keys redacted; HMAC 120 s call tokens; strict CSP & rate limits.",
     "Console auth/RBAC & worker consent policy for audio retention in production."),
]

# Column headers
box(s, 0.7, 1.85, 3.1, 0.44, fill=PANEL_ALT)
box(s, 3.9, 1.85, 4.75, 0.44, fill=PANEL_ALT)
box(s, 8.75, 1.85, 3.88, 0.44, fill=PANEL_ALT)
text(s, 0.85, 1.90, 2.8, 0.34, [[("KEY RISK", 12, PINK, True)]], anchor=MSO_ANCHOR.MIDDLE)
text(s, 4.05, 1.90, 4.45, 0.34, [[("BUILT-IN FALLBACK PLAN", 12, TEAL, True)]], anchor=MSO_ANCHOR.MIDDLE)
text(s, 8.90, 1.90, 3.60, 0.34, [[("WHAT WE DON'T KNOW YET", 12, AMBER, True)]], anchor=MSO_ANCHOR.MIDDLE)

ry = 2.38
for r_name, r_fb, r_unk in risks:
    box(s, 0.7, ry, 3.1, 1.04, fill=PANEL)
    box(s, 3.9, ry, 4.75, 1.04, fill=PANEL)
    box(s, 8.75, ry, 3.88, 1.04, fill=PANEL)
    text(s, 0.85, ry + 0.08, 2.8, 0.88, [[(r_name, 12.5, WHITE, True)]], anchor=MSO_ANCHOR.MIDDLE)
    text(s, 4.05, ry + 0.08, 4.45, 0.88, [[(r_fb, 11.2, FAINT, False)]], anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.08)
    text(s, 8.90, ry + 0.08, 3.60, 0.88, [[(r_unk, 11.2, AMBER, False)]], anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.08)
    ry += 1.14
footer(s, 10)
notes(s,
"""SAY (~30 seconds), hits RISKS & CHALLENGES (25%):
"Four real risks and our straight answers:
1. 85 dB noise: QR removes machine-ID recognition, low confidence asks a simple 2-choice clarify, and workers can tap Push-to-Talk or Chat. What we don't know yet: real 85 dB accuracy without a headset — a plant pilot will measure that.
2. Wrong advice: score floors, machine-family isolation, citation checking, and supervisor approval keep bad data out.
3. API cost & outages: thinking off cuts latency, embeddings are cached in SQLite, and offline TF-IDF keeps working without internet.
4. Privacy & consent: self-hostable container, redacted logs — for production we still need console login/RBAC and plant audio-consent sign-off."

CLOSING: "Gemini listens and speaks; our code decides what is true, what is safe, and what gets written. Thank you."
""")

prs.save(OUT)
print(f"wrote {OUT} ({len(prs.slides)} slides)")
