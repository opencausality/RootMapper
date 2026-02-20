"""Tests for data loading and validation."""

from __future__ import annotations

import json
import pytest
from datetime import datetime

from rootmapper.data.loader import load_tickets, Ticket, TicketCorpus
from rootmapper.data.validator import validate_corpus


class TestDataLoading:

    def test_load_csv(self, causal_chain_corpus):
        assert causal_chain_corpus.n_tickets == 15
        assert all(isinstance(t, Ticket) for t in causal_chain_corpus.tickets)

    def test_load_json(self, causal_chain_tickets, tmp_path):
        json_path = tmp_path / "tickets.json"
        json_path.write_text(json.dumps({"tickets": causal_chain_tickets}))
        corpus = load_tickets(str(json_path))
        assert corpus.n_tickets == 15

    def test_load_missing_file(self):
        with pytest.raises(FileNotFoundError):
            load_tickets("/nonexistent/path.csv")

    def test_load_unsupported_format(self, tmp_path):
        path = tmp_path / "data.txt"
        path.write_text("hello")
        with pytest.raises(ValueError, match="Unsupported"):
            load_tickets(str(path))

    def test_load_missing_columns(self, tmp_path):
        csv_path = tmp_path / "bad.csv"
        csv_path.write_text("foo,bar\n1,2\n")
        with pytest.raises(ValueError, match="missing required"):
            load_tickets(str(csv_path))

    def test_ticket_timestamps_parsed(self, causal_chain_corpus):
        for t in causal_chain_corpus.tickets:
            assert isinstance(t.timestamp, datetime)

    def test_date_range(self, causal_chain_corpus):
        start, end = causal_chain_corpus.date_range
        assert start < end


class TestValidation:

    def test_valid_corpus(self, causal_chain_corpus):
        result = validate_corpus(causal_chain_corpus, min_tickets=5)
        assert result.is_valid

    def test_too_few_tickets(self, simple_corpus):
        result = validate_corpus(simple_corpus, min_tickets=100)
        assert not result.is_valid
        assert any("at least" in e for e in result.errors)

    def test_empty_text_warning(self, tmp_path):
        import pandas as pd
        df = pd.DataFrame({
            "ticket_id": ["T1", "T2", "T3"],
            "text": ["hello", "", "world"],
        })
        path = tmp_path / "empty.csv"
        df.to_csv(path, index=False)
        corpus = load_tickets(str(path))
        result = validate_corpus(corpus, min_tickets=1)
        assert result.is_valid
        assert any("empty text" in w or "short text" in w for w in result.warnings)
