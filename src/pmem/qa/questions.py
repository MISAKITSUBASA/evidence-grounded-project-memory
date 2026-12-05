"""Question schema and loading (PROJECT_GUIDE.md §5 stage 2)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

Category = Literal["workflow", "decision", "impl_status", "attribution"]


class PreviousAnswer(BaseModel):
    value: str
    valid_until: str


class Question(BaseModel):
    qid: str
    checkpoint: str
    checkpoint_seq: int | None = None  # optional: disambiguates checkpoints that share a timestamp
    category: Category
    question: str
    answer: str
    acceptable: list[str] = Field(default_factory=list)
    previous_answers: list[PreviousAnswer] = Field(default_factory=list)
    answer_changed: bool
    evidence_event_ids: list[str] = Field(default_factory=list)
    label_source: Literal["auto_git", "manual", "ai_drafted_human_verified", "ai_drafted_dev"]
    annotator: str | None = None
    second_annotator: str | None = None
    template: str | None = None  # auto questions: which generator produced it
    drafted_by: str | None = None  # ai_drafted_human_verified: the drafting model id


def load(path: Path | str) -> list[Question]:
    out = []
    p = Path(path)
    if not p.exists():
        return out
    for i, line in enumerate(p.read_text().splitlines(), 1):
        if line.strip():
            try:
                out.append(Question(**json.loads(line)))
            except Exception as e:  # noqa: BLE001
                raise ValueError(f"{p}:{i}: {e}") from e
    return out


def load_repo(repo_id: str, root: Path | str = "data/questions") -> list[Question]:
    """Manual questions (<id>.jsonl), AI-drafted human-verified ones (<id>_ai.jsonl), then auto-labelled ones
    (<id>_auto.jsonl). Results report the groups separately by ``label_source``."""
    root = Path(root)
    return load(root / f"{repo_id}.jsonl") + load(root / f"{repo_id}_ai.jsonl") + load(root / f"{repo_id}_auto.jsonl")


def dump(questions: list[Question], path: Path | str) -> None:
    Path(path).write_text("".join(q.model_dump_json(exclude_none=True) + "\n" for q in questions))
