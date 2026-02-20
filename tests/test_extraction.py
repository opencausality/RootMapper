"""Tests for LLM extraction parsing."""

from __future__ import annotations

import json
from datetime import datetime

from rootmapper.extraction.parser import parse_extraction, _strip_markdown, Problem


class TestParseExtraction:

    def test_valid_json(self):
        raw = json.dumps({
            "problem_type": "payment_error",
            "description": "Card was declined",
            "severity": 4,
            "prior_problems": [],
        })
        result = parse_extraction(raw, "T001", datetime.now())
        assert result.success
        assert result.problem is not None
        assert result.problem.problem_type == "payment_error"
        assert result.problem.severity == 4
        assert result.problem.ticket_ids == ["T001"]

    def test_json_with_markdown(self):
        raw = '```json\n{"problem_type": "ui_confusion", "description": "cant find button", "severity": 2, "prior_problems": []}\n```'
        result = parse_extraction(raw, "T002", datetime.now())
        assert result.success
        assert result.problem.problem_type == "ui_confusion"

    def test_invalid_json(self):
        result = parse_extraction("not json at all", "T003", datetime.now())
        assert not result.success
        assert result.problem is None
        assert result.error is not None

    def test_severity_clamped(self):
        raw = json.dumps({"problem_type": "x", "description": "y", "severity": 99, "prior_problems": []})
        result = parse_extraction(raw, "T004", datetime.now())
        assert result.success
        assert result.problem.severity == 5  # Clamped to max

    def test_prior_problems_extracted(self):
        raw = json.dumps({
            "problem_type": "account_locked",
            "description": "Locked out",
            "severity": 5,
            "prior_problems": ["payment_error", "user_retries"],
        })
        result = parse_extraction(raw, "T005", datetime.now())
        assert result.success
        assert result.problem.prior_problems == ["payment_error", "user_retries"]

    def test_missing_fields_default(self):
        raw = json.dumps({"problem_type": "other"})
        result = parse_extraction(raw, "T006", datetime.now())
        assert result.success
        assert result.problem.severity == 3  # Default
        assert result.problem.description == ""


class TestStripMarkdown:

    def test_strip_fences(self):
        assert _strip_markdown('```json\n{"a": 1}\n```') == '{"a": 1}'

    def test_no_fences(self):
        assert _strip_markdown('{"a": 1}') == '{"a": 1}'
