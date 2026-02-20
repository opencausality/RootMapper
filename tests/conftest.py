"""Shared test fixtures."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

from rootmapper.data.loader import Ticket, TicketCorpus, load_tickets
from tests.fixtures.synthetic_tickets import generate_causal_chain_tickets, generate_simple_tickets


@pytest.fixture
def causal_chain_tickets() -> list[dict]:
    return generate_causal_chain_tickets()


@pytest.fixture
def causal_chain_corpus(causal_chain_tickets, tmp_path) -> TicketCorpus:
    """Write tickets to CSV and load them."""
    df = pd.DataFrame(causal_chain_tickets)
    csv_path = tmp_path / "tickets.csv"
    df.to_csv(csv_path, index=False)
    return load_tickets(str(csv_path))


@pytest.fixture
def simple_tickets() -> list[dict]:
    return generate_simple_tickets()


@pytest.fixture
def simple_corpus(simple_tickets, tmp_path) -> TicketCorpus:
    df = pd.DataFrame(simple_tickets)
    csv_path = tmp_path / "simple.csv"
    df.to_csv(csv_path, index=False)
    return load_tickets(str(csv_path))
