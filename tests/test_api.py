"""Tests for the FastAPI API."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from rootmapper.api.server import app


client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_providers():
    response = client.get("/providers")
    assert response.status_code == 200
    assert "ollama" in response.json()["providers"]


def test_analyze_too_few_tickets():
    response = client.post("/analyze", json={
        "tickets": [{"id": "T1", "text": "hello"}],
        "min_tickets": 10,
    })
    assert response.status_code == 422
