"""Pydantic request models for the API."""
from __future__ import annotations

from pydantic import BaseModel


class DiagnoseIn(BaseModel):
    transcript: str
    confidence: float = 1.0
    session_id: str | None = None
    machine_id: str | None = None  # set when resolving a disambiguation


class DraftIn(BaseModel):
    session_id: str


class CorrectIn(BaseModel):
    session_id: str
    correction: str


class ConfirmIn(BaseModel):
    session_id: str


class KnowledgeIn(BaseModel):
    machine_id: str
    symptom: str
    what_worked: str
    parts_used: str = ""
    author: str = "operator"


class ApproveIn(BaseModel):
    knowledge_id: int
    approver: str = "supervisor"
