"""Tests for the Flask application routes."""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


class TestDashboard:
    def test_index_returns_200(self, client):
        resp = client.get("/")
        assert resp.status_code == 200
        assert b"Voyant" in resp.data

    def test_status_endpoint(self, client):
        resp = client.get("/api/status")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "running" in data
        assert "config" in data
        assert "port" in data["config"]

    def test_console_endpoint(self, client):
        resp = client.get("/api/console")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "lines" in data
        assert isinstance(data["lines"], list)

    def test_stop_when_not_running(self, client):
        resp = client.post("/api/stop")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["ok"] is True
        assert data["running"] is False
