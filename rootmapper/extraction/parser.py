"""Parse LLM output into structured Problem objects."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class Problem:
    """A structured problem extracted from one or more tickets."""

    problem_type: str
    description: str
    severity: int
    ticket_ids: list[str] = field(default_factory=list)
    prior_problems: list[str] = field(default_factory=list)
    first_seen: datetime = field(default_factory=datetime.now)


@dataclass
class ExtractionResult:
    """Result of parsing a single ticket."""

    ticket_id: str
    problem: Problem | None
    raw_response: str
    success: bool
    error: str | None = None


def parse_extraction(raw: str, ticket_id: str, timestamp: datetime) -> ExtractionResult:
    """Parse the LLM's JSON response into a Problem."""
    cleaned = _strip_markdown(raw)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        logger.warning("JSON parse failed for ticket %s: %s", ticket_id, e)
        return ExtractionResult(ticket_id, None, raw, False, str(e))

    if not isinstance(data, dict):
        return ExtractionResult(ticket_id, None, raw, False, "Expected JSON object")

    problem_type = str(data.get("problem_type", "other")).lower().strip()
    description = str(data.get("description", "")).strip()
    severity = int(data.get("severity", 3))
    severity = max(1, min(5, severity))
    prior = data.get("prior_problems", [])
    if not isinstance(prior, list):
        prior = []
    prior = [str(p).lower().strip() for p in prior if p]

    problem = Problem(
        problem_type=problem_type,
        description=description,
        severity=severity,
        ticket_ids=[ticket_id],
        prior_problems=prior,
        first_seen=timestamp,
    )

    return ExtractionResult(ticket_id, problem, raw, True)


def _strip_markdown(raw: str) -> str:
    """Strip markdown code fences from JSON output."""
    raw = raw.strip()
    if raw.startswith("```"):
        lines = raw.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        raw = "\n".join(lines)
    return raw.strip()
