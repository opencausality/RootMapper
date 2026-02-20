"""Tests for problem clustering."""

from __future__ import annotations

from datetime import datetime

from rootmapper.extraction.parser import Problem
from rootmapper.clustering.cluster import cluster_problems


class TestClustering:

    def test_identical_problems_merged(self):
        """Two identical problems should be merged into one."""
        p1 = Problem("payment_error", "Card declined", 3, ["T001"], [], datetime(2025, 1, 1))
        p2 = Problem("payment_error", "Card was declined", 4, ["T002"], [], datetime(2025, 1, 2))
        merged = cluster_problems([p1, p2], similarity_threshold=0.5)
        assert len(merged) == 1
        assert set(merged[0].ticket_ids) == {"T001", "T002"}
        assert merged[0].severity == 4  # Max severity

    def test_different_types_not_merged(self):
        """Different problem types should NOT be merged even if text is similar."""
        p1 = Problem("payment_error", "Card declined", 3, ["T001"])
        p2 = Problem("login_issue", "Card declined login", 3, ["T002"])
        merged = cluster_problems([p1, p2])
        assert len(merged) == 2

    def test_single_problem_unchanged(self):
        p = Problem("bug", "Something broke", 2, ["T001"])
        merged = cluster_problems([p])
        assert len(merged) == 1
        assert merged[0].problem_type == "bug"

    def test_empty_list(self):
        assert cluster_problems([]) == []

    def test_prior_problems_merged(self):
        p1 = Problem("x", "desc", 1, ["T1"], ["a"], datetime(2025, 1, 1))
        p2 = Problem("x", "desc", 1, ["T2"], ["b"], datetime(2025, 1, 2))
        merged = cluster_problems([p1, p2], similarity_threshold=0.3)
        assert len(merged) == 1
        assert set(merged[0].prior_problems) == {"a", "b"}

    def test_earliest_timestamp_kept(self):
        early = datetime(2025, 1, 1)
        late = datetime(2025, 6, 1)
        p1 = Problem("x", "same desc", 1, ["T1"], [], late)
        p2 = Problem("x", "same desc", 1, ["T2"], [], early)
        merged = cluster_problems([p1, p2], similarity_threshold=0.3)
        assert merged[0].first_seen == early
