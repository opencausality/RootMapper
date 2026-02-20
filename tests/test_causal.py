"""Tests for causal discovery."""

from __future__ import annotations

from datetime import datetime, timedelta

from rootmapper.extraction.parser import Problem
from rootmapper.causal.discovery import discover_causal_edges, CausalEdge


class TestCausalDiscovery:

    def test_temporal_precedence_creates_edge(self):
        """If A appears before B with shared tickets, A→B edge should form."""
        t0 = datetime(2025, 1, 1)
        a = Problem("error_msg", "confusing error", 3,
                     ["T1", "T2", "T3", "T4"], [], t0)
        b = Problem("account_lock", "locked out", 5,
                     ["T1", "T2", "T3", "T5"], ["error_msg"], t0 + timedelta(days=2))
        
        edges = discover_causal_edges([a, b], min_cooccurrence=2, min_confidence=0.2)
        assert len(edges) >= 1
        assert edges[0].cause == "error_msg"
        assert edges[0].effect == "account_lock"

    def test_no_edge_below_threshold(self):
        """Should not create edges below minimum co-occurrence."""
        t0 = datetime(2025, 1, 1)
        a = Problem("x", "desc", 1, ["T1"], [], t0)
        b = Problem("y", "desc", 1, ["T2"], [], t0 + timedelta(days=1))
        edges = discover_causal_edges([a, b], min_cooccurrence=5, min_confidence=0.1)
        assert len(edges) == 0

    def test_narrative_signal_boosts_confidence(self):
        """Prior_problems field should boost edge confidence."""
        t0 = datetime(2025, 1, 1)
        a = Problem("login_fail", "can't log in", 3,
                     ["T1", "T2", "T3", "T4"], [], t0)
        b = Problem("account_locked", "locked out", 5,
                     ["T1", "T2", "T3", "T5"], ["login_fail", "login_fail", "login_fail"],
                     t0 + timedelta(days=1))
        
        edges = discover_causal_edges([a, b], min_cooccurrence=2, min_confidence=0.2)
        assert len(edges) >= 1
        assert edges[0].narrative_score > 0

    def test_single_problem_no_edges(self):
        a = Problem("x", "desc", 1, ["T1"])
        assert discover_causal_edges([a]) == []

    def test_edge_fields_populated(self):
        t0 = datetime(2025, 1, 1)
        a = Problem("cause", "root", 3, ["T1", "T2", "T3", "T4"], [], t0)
        b = Problem("effect", "downstream", 4,
                     ["T1", "T2", "T3", "T5"], ["cause"], t0 + timedelta(days=3))
        
        edges = discover_causal_edges([a, b], min_cooccurrence=2, min_confidence=0.1)
        if edges:
            e = edges[0]
            assert isinstance(e.confidence, float)
            assert 0 <= e.confidence <= 1
            assert e.co_occurrence_count >= 2
            assert isinstance(e.evidence_ticket_ids, list)
