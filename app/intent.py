"""Tanglish intent extractor.

Pragmatic keyword/rule-based parser over code-mixed Tamil + English text.
It pulls out: machine id (type + number), symptom keywords, danger terms, and
a priority hint. It does NOT do real language understanding.

LIMITS (documented honestly for the demo):
  * Rule/keyword based, not a trained NLU model. New phrasings or spellings
    ("spindle" vs "spindil", "coolant" vs "kulant") may be missed.
  * Romanised Tamil has no fixed spelling, so we match a curated synonym list.
  * Machine id must look like <TYPE><sep><NUMBER> (e.g. "CNC 3", "cnc-3").
PRODUCTION would swap this for a fine-tuned multilingual intent model and an
ASR that emits word-level confidence instead of a single transcript score.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

MACHINE_TYPES = ["CNC", "PUMP", "LOOM"]

# Romanised-Tamil / English synonym buckets -> canonical symptom keyword.
SYMPTOM_SYNONYMS = {
    "vibration": ["vibration", "vibrate", "nadukkam", "adikkudhu", "shake"],
    "sound": ["sound", "noise", "osai", "satham"],
    "leak": ["leak", "ozhukudhu", "ozhuku", "kasivu", "drip", "varudhu"],
    "coolant": ["coolant", "kulant", "coolent"],
    "overheat": ["overheat", "hot", "sudu", "soodu", "heating", "heat"],
    "jam": ["jam", "stuck", "block", "adaippu"],
    "belt": ["belt", "slip", "slipping"],
    "spindle": ["spindle", "spindil"],
    "fuse": ["fuse", "dead", "off", "trip"],
    "thread": ["thread", "nool", "break"],
}

# Danger terms -> immediate human escalation. Mix of English + Tamil.
DANGER_TERMS = [
    "spark", "sparks", "poritharu", "smoke", "pukai", "fire", "neruppu",
    "burning", "erigiradhu", "shock", "current adikudhu", "electric shock",
    "hot oil", "sudu oil", "sudana oil", "hot-oil", "blast",
]

PRIORITY_HINTS = {
    "high": ["urgent", "high", "seekiram", "romba", "immediately", "udane"],
    "low": ["low", "later", "appuram", "medium"],
}


@dataclass
class Intent:
    raw: str
    confidence: float
    machine_type: str | None = None
    machine_number: int | None = None
    machine_id: str | None = None
    symptoms: list[str] = field(default_factory=list)
    danger: list[str] = field(default_factory=list)
    priority: str | None = None

    @property
    def has_clear_machine(self) -> bool:
        return self.machine_id is not None


def extract(text: str, confidence: float = 1.0) -> Intent:
    low = text.lower()
    intent = Intent(raw=text, confidence=confidence)

    # Machine type + number, e.g. "cnc 3", "cnc-3", "pump2".
    for mtype in MACHINE_TYPES:
        m = re.search(rf"{mtype.lower()}\s*[-#]?\s*(\d+)", low)
        if m:
            intent.machine_type = mtype
            intent.machine_number = int(m.group(1))
            intent.machine_id = f"{mtype}-{intent.machine_number}"
            break
        if mtype.lower() in low:  # type mentioned but no number
            intent.machine_type = mtype

    for canon, words in SYMPTOM_SYNONYMS.items():
        if any(w in low for w in words):
            intent.symptoms.append(canon)

    intent.danger = [d for d in DANGER_TERMS if d in low]

    for level, words in PRIORITY_HINTS.items():
        if any(w in low for w in words):
            intent.priority = level
            break

    return intent
