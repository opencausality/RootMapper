"""Load support tickets from CSV or JSON into Ticket objects."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class Ticket:
    """A raw support ticket."""

    id: str
    text: str
    timestamp: datetime
    metadata: dict = field(default_factory=dict)


@dataclass
class TicketCorpus:
    """A loaded corpus of support tickets ready for analysis."""

    tickets: list[Ticket]
    source_path: str

    @property
    def n_tickets(self) -> int:
        return len(self.tickets)

    @property
    def date_range(self) -> tuple[datetime, datetime]:
        ts = [t.timestamp for t in self.tickets]
        return min(ts), max(ts)


def load_tickets(path: str) -> TicketCorpus:
    """Load tickets from a CSV or JSON file."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Input file not found: {path}")

    suffix = p.suffix.lower()
    if suffix == ".csv":
        tickets = _load_csv(p)
    elif suffix == ".json":
        tickets = _load_json(p)
    else:
        raise ValueError(f"Unsupported file format: {suffix}. Use .csv or .json")

    if not tickets:
        raise ValueError("No tickets loaded from input file.")

    logger.info("Loaded %d tickets from %s", len(tickets), path)
    return TicketCorpus(tickets=tickets, source_path=str(p))


def _load_csv(path: Path) -> list[Ticket]:
    df = pd.read_csv(path)

    # Require minimum columns
    required = {"ticket_id", "text"}
    available = set(c.lower() for c in df.columns)
    # Normalize column names
    df.columns = [c.lower().strip() for c in df.columns]

    if "ticket_id" not in df.columns and "id" in df.columns:
        df = df.rename(columns={"id": "ticket_id"})

    missing = {"ticket_id", "text"} - set(df.columns)
    if missing:
        raise ValueError(f"CSV missing required columns: {missing}")

    tickets = []
    for _, row in df.iterrows():
        ts = _parse_timestamp(row.get("timestamp", None))
        meta = {}
        for col in df.columns:
            if col not in ("ticket_id", "text", "timestamp"):
                meta[col] = row[col]
        tickets.append(Ticket(
            id=str(row["ticket_id"]),
            text=str(row["text"]),
            timestamp=ts,
            metadata=meta,
        ))
    return tickets


def _load_json(path: Path) -> list[Ticket]:
    with open(path) as f:
        data = json.load(f)

    raw_list = data if isinstance(data, list) else data.get("tickets", [])

    tickets = []
    for item in raw_list:
        ts = _parse_timestamp(item.get("timestamp", None))
        meta = {k: v for k, v in item.items() if k not in ("id", "ticket_id", "text", "timestamp")}
        tickets.append(Ticket(
            id=str(item.get("id", item.get("ticket_id", ""))),
            text=str(item.get("text", "")),
            timestamp=ts,
            metadata=meta,
        ))
    return tickets


def _parse_timestamp(val) -> datetime:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return datetime.now()
    if isinstance(val, datetime):
        return val
    try:
        return pd.to_datetime(str(val)).to_pydatetime()
    except Exception:
        return datetime.now()
