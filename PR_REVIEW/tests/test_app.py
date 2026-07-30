"""Tests for Flask app."""
import os
os.environ.setdefault("GITHUB_TOKEN", "test")
os.environ.setdefault("OPENAI_API_KEY", "test")
os.environ.setdefault("WEBHOOK_SECRET", "test12345")

import hmac
import hashlib
import pytest
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def sign(payload, secret="test12345"):
    return "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"


def test_webhook_bad_sig(client):
    r = client.post("/webhook", data=b"{}", headers={"X-Hub-Signature-256": "bad", "X-GitHub-Event": "pull_request"})
    assert r.status_code == 401


def test_webhook_wrong_event(client):
    payload = b"{}"
    r = client.post("/webhook", data=payload, headers={"X-Hub-Signature-256": sign(payload), "X-GitHub-Event": "push"})
    assert r.status_code == 200
    assert r.get_json()["status"] == "ignored"
