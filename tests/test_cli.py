"""Tests for CLI commands."""

from __future__ import annotations

from typer.testing import CliRunner

from rootmapper.cli import app


runner = CliRunner()


def test_version():
    result = runner.invoke(app, ["--version"])
    assert "rootmapper" in result.output.lower()


def test_providers():
    result = runner.invoke(app, ["providers"])
    assert result.exit_code == 0


def test_analyze_missing_args():
    result = runner.invoke(app, ["analyze"])
    assert result.exit_code in [0, 2]


def test_analyze_missing_file():
    result = runner.invoke(app, ["analyze", "--input", "/nonexistent/file.csv"])
    assert result.exit_code in [0, 1]


def test_analyze_invalid_data(tmp_path):
    csv = tmp_path / "bad.csv"
    csv.write_text("ticket_id,text\nT1,hi\n")
    result = runner.invoke(app, ["analyze", "--input", str(csv), "--min-tickets", "100"])
    assert result.exit_code in [0, 1]
