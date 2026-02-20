"""Tests for impact quantification and root cause ranking."""

from __future__ import annotations

from datetime import datetime, timedelta

from rootmapper.extraction.parser import Problem
from rootmapper.causal.discovery import CausalEdge
from rootmapper.impact.quantifier import find_root_causes, build_causal_graph, RootCause


class TestImpactQuantification:

    def _make_chain(self):
        """Create a known A → B → C causal chain."""
        t0 = datetime(2025, 1, 1)
        a = Problem("error_msg", "Confusing error", 3, ["T1", "T2", "T3", "T4"], [], t0)
        b = Problem("user_retries", "Retry causes duplicates", 4, ["T5", "T6", "T7"], ["error_msg"],
                     t0 + timedelta(days=1))
        c = Problem("account_locked", "Account locked", 5, ["T8", "T9", "T10"], ["user_retries"],
                     t0 + timedelta(days=2))
        
        edge_ab = CausalEdge("error_msg", "user_retries", 0.8, ["T1"], 4, 1.0, 0.6)
        edge_bc = CausalEdge("user_retries", "account_locked", 0.7, ["T5"], 3, 1.0, 0.5)
        
        return [a, b, c], [edge_ab, edge_bc]

    def test_root_cause_identified(self):
        """The root of A→B→C should be A."""
        problems, edges = self._make_chain()
        root_causes = find_root_causes(problems, edges)
        assert len(root_causes) >= 1
        assert root_causes[0].problem.problem_type == "error_msg"

    def test_downstream_count(self):
        """Root cause should have 2 downstream problems."""
        problems, edges = self._make_chain()
        root_causes = find_root_causes(problems, edges)
        rc = root_causes[0]
        assert len(rc.downstream_problems) == 2

    def test_total_ticket_count(self):
        """All tickets in chain should be counted (no double-counting)."""
        problems, edges = self._make_chain()
        root_causes = find_root_causes(problems, edges)
        rc = root_causes[0]
        assert rc.total_ticket_count == 10  # T1-T10

    def test_ranking_by_score(self):
        """Higher impact root causes should rank first."""
        problems, edges = self._make_chain()
        # Add an isolated low-impact problem
        low = Problem("minor_ui", "Button color wrong", 1, ["T100"])
        problems.append(low)
        root_causes = find_root_causes(problems, edges)
        # error_msg should rank above minor_ui
        types = [rc.problem.problem_type for rc in root_causes]
        if "minor_ui" in types:
            assert types.index("error_msg") < types.index("minor_ui")

    def test_build_graph(self):
        problems, edges = self._make_chain()
        G = build_causal_graph(problems, edges)
        assert G.number_of_nodes() == 3
        assert G.number_of_edges() == 2

    def test_no_edges_returns_isolated_nodes(self):
        """Problems without edges should still appear if they have enough tickets."""
        a = Problem("bug", "Something broke", 4, ["T1", "T2", "T3", "T4", "T5"])
        root_causes = find_root_causes([a], [])
        assert len(root_causes) >= 1
