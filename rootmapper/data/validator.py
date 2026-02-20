"""Validate a loaded ticket corpus."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from rootmapper.data.loader import TicketCorpus

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def validate_corpus(corpus: TicketCorpus, min_tickets: int = 10) -> ValidationResult:
    """Check that the corpus is large enough and well-formed."""
    errors: list[str] = []
    warnings: list[str] = []

    if corpus.n_tickets < min_tickets:
        errors.append(f"Need at least {min_tickets} tickets, got {corpus.n_tickets}.")

    empty = sum(1 for t in corpus.tickets if not t.text.strip())
    if empty > 0:
        warnings.append(f"{empty} tickets have empty text and will be skipped.")

    dupe_ids = len(corpus.tickets) - len({t.id for t in corpus.tickets})
    if dupe_ids > 0:
        warnings.append(f"{dupe_ids} duplicate ticket IDs detected.")

    short = sum(1 for t in corpus.tickets if len(t.text.strip()) < 10)
    if short > corpus.n_tickets * 0.5:
        warnings.append(f"{short} tickets have very short text (<10 chars).")

    return ValidationResult(is_valid=len(errors) == 0, errors=errors, warnings=warnings)
