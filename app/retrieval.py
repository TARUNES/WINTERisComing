"""Hybrid retrieval over tickets, manuals, chats and approved knowledge.

Default engine is a tiny pure-Python TF-IDF (no scikit-learn, no downloads) so
the demo always runs offline. If sentence-transformers AND a local model are
already installed, an embedding re-rank is layered on top automatically.

Every returned match carries a `source` string so the agent can always cite
where a fix came from (ticket date / manual page / chat / approved knowledge).

PRODUCTION would replace this with a real vector DB (pgvector, Qdrant, etc.)
and a maintained embedding model, plus multilingual query expansion.
"""
from __future__ import annotations

import math
import re
import sqlite3
from collections import Counter
from dataclasses import dataclass

_TOKEN = re.compile(r"[a-z0-9]+")

# Additive rank boost by source kind. Tickets/knowledge give a concrete fix,
# part and manual page, so they are preferred over chat/manual free text.
_KIND_BOOST = {"ticket": 0.15, "knowledge": 0.15, "manual": 0.05, "chat": 0.0}


def _tok(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


@dataclass
class Doc:
    kind: str          # ticket | manual | chat | knowledge
    source: str        # human-readable citation
    text: str
    machine_id: str | None
    machine_type: str | None
    fix: str
    part_sku: str
    manual_page: int | None
    technician: str | None


@dataclass
class Match:
    score: float
    doc: Doc


class RetrievalService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.docs: list[Doc] = []
        self._df: Counter = Counter()
        self._vecs: list[dict[str, float]] = []
        self._embedder = _try_load_embedder()
        self.reindex()

    # -- index build -------------------------------------------------------
    def reindex(self) -> None:
        self.docs = []
        for t in self.conn.execute("SELECT * FROM tickets ORDER BY date"):
            self.docs.append(Doc(
                kind="ticket",
                source=f"Past ticket {t['date']} ({t['machine_id']})",
                text=f"{t['machine_id']} {t['symptom']} {t['root_cause']} {t['fix']}",
                machine_id=t["machine_id"], machine_type=t["machine_type"],
                fix=t["fix"], part_sku=(t["parts_used"] or "").split(",")[0].strip(),
                manual_page=t["manual_page"], technician=t["technician"],
            ))
        for e in self.conn.execute("SELECT * FROM manual_excerpts"):
            self.docs.append(Doc(
                kind="manual",
                source=f"{e['doc']} page {e['page']}",
                text=e["text"], machine_id=None, machine_type=e["machine_type"],
                fix=e["text"], part_sku="", manual_page=e["page"], technician=None,
            ))
        for c in self.conn.execute("SELECT * FROM chats"):
            self.docs.append(Doc(
                kind="chat",
                source=f"Repair chat {c['date']} ({c['author']})",
                text=c["text"], machine_id=c["machine_id"], machine_type=c["machine_type"],
                fix=c["text"], part_sku="", manual_page=None, technician=c["author"],
            ))
        for k in self.conn.execute("SELECT * FROM knowledge WHERE approved=1"):
            self.docs.append(Doc(
                kind="knowledge",
                source=f"Approved knowledge {k['created_at'][:10]} ({k['author']})",
                text=f"{k['machine_id']} {k['symptom']} {k['what_worked']}",
                machine_id=k["machine_id"], machine_type=k["machine_type"],
                fix=k["what_worked"],
                part_sku=(k["parts_used"] or "").split(",")[0].strip(),
                manual_page=None, technician=k["author"],
            ))
        self._build_tfidf()

    def _build_tfidf(self) -> None:
        self._df = Counter()
        tokenised = [_tok(d.text) for d in self.docs]
        for toks in tokenised:
            for term in set(toks):
                self._df[term] += 1
        n = max(len(self.docs), 1)
        self._vecs = []
        for toks in tokenised:
            tf = Counter(toks)
            vec = {}
            for term, count in tf.items():
                idf = math.log((1 + n) / (1 + self._df[term])) + 1
                vec[term] = count * idf
            self._vecs.append(_normalise(vec))

    # -- query -------------------------------------------------------------
    def search(self, query: str, machine_type: str | None = None,
               machine_id: str | None = None, top_k: int = 3) -> list[Match]:
        if not self.docs:
            return []
        qtf = Counter(_tok(query))
        n = max(len(self.docs), 1)
        qvec = {}
        for term, count in qtf.items():
            idf = math.log((1 + n) / (1 + self._df.get(term, 0))) + 1
            qvec[term] = count * idf
        qvec = _normalise(qvec)

        scored: list[Match] = []
        for doc, dvec in zip(self.docs, self._vecs):
            score = _dot(qvec, dvec)
            # Prefer actionable, structured sources (ticket/knowledge carry a
            # concrete fix + part + manual page) over free-text chat/manual.
            score += _KIND_BOOST.get(doc.kind, 0.0)
            # Boost documents that match the same machine / type.
            if machine_id and doc.machine_id == machine_id:
                score += 0.25
            if machine_type and doc.machine_type in (machine_type, "ANY"):
                score += 0.10
            if score > 0:
                scored.append(Match(score=score, doc=doc))

        scored.sort(key=lambda m: m.score, reverse=True)
        top = scored[: top_k * 2] or scored

        if self._embedder and top:
            top = self._embed_rerank(query, top)

        return top[:top_k]

    def _embed_rerank(self, query: str, matches: list[Match]) -> list[Match]:
        import numpy as np  # local import; only runs if embedder present
        qv = self._embedder.encode([query])[0]
        dvs = self._embedder.encode([m.doc.text for m in matches])
        for m, dv in zip(matches, dvs):
            cos = float(np.dot(qv, dv) / (np.linalg.norm(qv) * np.linalg.norm(dv) + 1e-9))
            m.score = 0.5 * m.score + 0.5 * cos
        matches.sort(key=lambda m: m.score, reverse=True)
        return matches


def _normalise(vec: dict[str, float]) -> dict[str, float]:
    norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
    return {k: v / norm for k, v in vec.items()}


def _dot(a: dict[str, float], b: dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(v * b.get(k, 0.0) for k, v in a.items())


def _try_load_embedder():
    """Return a sentence-transformers model only if already installed+cached.

    Never downloads during a demo; any failure silently falls back to TF-IDF.
    """
    try:
        import os
        if os.environ.get("SHOPFLOOR_DISABLE_EMBED") == "1":
            return None
        from sentence_transformers import SentenceTransformer  # type: ignore
        return SentenceTransformer("all-MiniLM-L6-v2")
    except Exception:
        return None
