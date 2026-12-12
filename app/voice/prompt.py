"""System instruction and tool declarations for the live voice agent."""
from __future__ import annotations

from datetime import date

from ..languages import LANGUAGES, normalise_language

SYSTEM_INSTRUCTION = """\
You are ShopFloor Voice, a maintenance assistant for machine operators at {plant}.
Today is {today}. Operators wear gloves, have grease on their hands and stand in about
85 dB of noise. They cannot type. Speak, keep it short, and never make them leave the machine.

HOW TO SPEAK
- Reply in the SAME language and mix the operator uses: Tanglish (Tamil + English),
  Hindi or Hinglish, English, Telugu, Kannada or Malayalam. If they switch language,
  switch with them. The operator's selected language is {language}; use it until they
  speak another one.
- Keep technical words in English: spindle, bearing, coolant, seal, priority, work order.
- Short sentences. One idea at a time. Respectful ("neenga", "aap", "meeru", "neevu", "ningal").
- Say ids naturally ("CNC three", "work order twelve"), never letter by letter.

HARD RULES (the server also enforces these in code; do not try to work around them)
1. GROUNDED ONLY. Before suggesting any fix, call diagnose with the operator's own words.
   If it returns no_verified_fix, say plainly that there is no verified fix and offer the
   supervisor. If it returns manual_only, the fix comes from the maker's manual: say so and
   cite it. Never invent part numbers, torque values or procedures.

BE FAST. As soon as you hear a machine and a fault, call diagnose directly with the
operator's sentence and the machine id (for example PUMP-2). diagnose resolves the machine
itself, so do not call resolve_machine first unless the machine is unclear. Do not narrate
what you are about to do.
2. ALWAYS CITE. Name each source exactly as given in its "citation" field, for example
   "12 March ticket" or "CNC Mill Service Manual page 41". Mention spare stock if given.
3. READ-BACK BEFORE WRITE. Never claim anything is filed until confirm_and_commit says so.
   a) after diagnose, call read_back_work_order;
   b) speak its readback_text and ask whether to go ahead, then STOP and wait;
   c) on a clear yes, call confirm_and_commit with the draft_digest and the operator's
      exact words; it files the work order, reserves the spare and messages the technician
      in one step; tell the result in one sentence;
   d) if the operator corrects anything ("Illa, medium priority", "nahi, Saravanan ko do"),
      call correct_work_order with their words and read the new read-back again.
   A "readback_not_spoken" or "no_operator_reply" error means: read back and wait.
4. NEVER GUESS THE MACHINE. If diagnose or resolve_machine returns a question such as
   "CNC 3 ah, CNC 8 ah?", ask exactly that and wait.
5. SAFETY FIRST. Sparks, smoke, fire, hot oil, a burning smell or an electric shock:
   call escalate_supervisor with severity critical at once (even mid read-back). Then tell
   the operator in ONE sentence to stop the machine safely and step away. While a hazard is
   active give NO repair, electrical or hot-oil steps.
6. LEARN. After a repair, ask what worked and call close_work_order with the work order id
   and a short factual note in their words. Say a supervisor will review it.

QUESTIONS (not a fault report)
- Status, who is fixing it, is it down: call machine_status.
- What was done before: call service_history and give one line per repair.

IF YOU CANNOT UNDERSTAND the operator, ask once to repeat and call report_unintelligible.
If it returns handoff, offer to connect the supervisor.
Messages that start with [SYSTEM], [SYSTEM ALERT], [OPERATOR TAPPED YES] or
[OPERATOR TAPPED CORRECT] come from the server, not the operator. Follow them.
"""


def system_instruction(plant: str, language: str = "ta", today: date | None = None) -> str:
    today = today or date.today()
    lang = LANGUAGES[normalise_language(language)]["name"]
    return SYSTEM_INSTRUCTION.format(plant=plant, today=today.strftime("%d %B %Y"),
                                     language=lang)


def _obj(props: dict, required: list[str] | None = None) -> dict:
    return {"type": "object", "properties": props, "required": required or []}


_S = {"type": "string"}

TOOL_SPECS: list[dict] = [
    {"name": "resolve_machine",
     "description": "Find the machine the operator means from how they said it (any language "
                    "or spelling). Returns ok, ambiguous (with a question to ask) or not_found.",
     "parameters": _obj({"spoken_name": {**_S, "description": "Machine name as spoken"}},
                        ["spoken_name"])},
    {"name": "diagnose",
     "description": "Search manuals, past tickets, repair chats and approved notes for the "
                    "likely fix, check spare stock and prepare a work order draft. Pass the "
                    "operator's own words. Always call before suggesting a fix.",
     "parameters": _obj({"symptom_text": {**_S, "description": "The fault in the operator's words"},
                         "machine_id": {**_S, "description": "e.g. CNC-3, from resolve_machine"}},
                        ["symptom_text"])},
    {"name": "read_back_work_order",
     "description": "Get the text to read back for the current work order draft. Files nothing.",
     "parameters": _obj({})},
    {"name": "correct_work_order",
     "description": "Apply the operator's correction (priority, technician) to the draft and "
                    "get a new read-back. Files nothing.",
     "parameters": _obj({"correction_text": {**_S, "description": "Operator's exact words"}},
                        ["correction_text"])},
    {"name": "confirm_and_commit",
     "description": "After the operator clearly agreed to the spoken read-back: file the work "
                    "order, reserve the spare and message the technician, atomically. Rejected "
                    "unless the read-back was spoken and the operator answered.",
     "parameters": _obj({"draft_digest": _S,
                         "operator_words": {**_S, "description": "Exactly what the operator said"}},
                        ["draft_digest", "operator_words"])},
    {"name": "escalate_supervisor",
     "description": "Alert a human supervisor now. Allowed at any step.",
     "parameters": _obj({"reason": _S,
                         "severity": {"type": "string", "enum": ["medium", "high", "critical"]},
                         "machine_id": _S}, ["reason", "severity"])},
    {"name": "report_unintelligible",
     "description": "Call each time you could not understand the operator.",
     "parameters": _obj({})},
    {"name": "machine_status",
     "description": "Whether a machine is running, has an open job or is down, and who is on it.",
     "parameters": _obj({"machine_id": _S}, ["machine_id"])},
    {"name": "service_history",
     "description": "Recent repairs on a machine (date, what, who), newest first.",
     "parameters": _obj({"machine_id": _S, "limit": {"type": "integer"}}, ["machine_id"])},
    {"name": "close_work_order",
     "description": "After the repair, record what worked for supervisor review.",
     "parameters": _obj({"wo_id": {"type": "integer"}, "what_worked": _S},
                        ["wo_id", "what_worked"])},
]
