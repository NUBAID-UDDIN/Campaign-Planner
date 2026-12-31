import io
import json
import os
import tempfile
from datetime import date

os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL") or f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ.pop("GEMINI_API_KEY", None)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.auth import PASSWORD, login
from app.chat import parse
from app.checks import check
from app.db import Base, engine
from app.generator import LlmGenerator, TemplateGenerator
from app.main import app

MAYA, ADAM = ({"Authorization": "Bearer " + login(f"{name}@example.edu", PASSWORD)["token"]}
              for name in ("maya", "adam"))
BRIEF = {"event_type": "Webinar", "program": "Online MBA", "title": "Meet the Online MBA",
         "starts_at": "2027-01-14T18:00", "audience": "Working professionals",
         "goal": 100, "budget": 4000}
client = TestClient(app)


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def post(url, body=None, headers=MAYA):
    return client.post(url, json=body, headers=headers)


def planned():
    cid = post("/api/campaigns", BRIEF).json()["id"]
    return post(f"/api/campaigns/{cid}/plan",
                {"options": [{"channel": "google_search", "budget": 1000}]}).json()


@pytest.mark.parametrize("method,url", [
    ("get", "/api/campaigns"), ("post", "/api/campaigns"), ("post", "/api/campaigns/1/plan"),
    ("put", "/api/assets/1"), ("post", "/api/assets/1/approve"),
    ("post", "/api/assets/1/regenerate"), ("post", "/api/campaigns/1/launch"), ("get", "/api/audit"),
    ("delete", "/api/campaigns/1"), ("post", "/api/campaigns/1/reset"), ("post", "/api/assets/1/fix"), ("post", "/api/chat")])
def test_advisor_is_forbidden_everywhere(method, url):
    assert client.request(method, url, headers=ADAM, json={}).status_code == 403


def test_unknown_user_is_rejected():
    assert client.get("/api/campaigns").status_code == 401


@pytest.mark.parametrize("field,limit", [("headline", 30), ("description", 90)])
def test_google_limits_are_exact_and_enforced_by_api(field, limit):
    asset = planned()["assets"][0]
    for length, status in [(limit + 1, 422), (limit, 200)]:
        content = {**asset["content"], field: "x" * length}
        client.put(f"/api/assets/{asset['id']}", json={"content": content}, headers=MAYA)
        assert post(f"/api/assets/{asset['id']}/approve").status_code == status


@pytest.mark.parametrize("copy", ["Guaranteed admission", "You'll land a job", "100% placement"])
def test_promises_are_blocked(copy):
    assert check("landing", "", {"body": copy})


def test_form_without_consent_cannot_be_approved():
    form = planned()["assets"][-1]
    content = {**form["content"], "fields": form["content"]["fields"][:-1]}
    client.put(f"/api/assets/{form['id']}", json={"content": content}, headers=MAYA)
    assert post(f"/api/assets/{form['id']}/approve").status_code == 422


def test_launch_gates_happy_path_and_audit():
    campaign = planned()
    url = f"/api/campaigns/{campaign['id']}/launch"
    assert post(url, {"confirm": True}).status_code == 409
    for asset in campaign["assets"]:
        assert post(f"/api/assets/{asset['id']}/approve").status_code == 200
    assert post(url, {"confirm": False}).status_code == 400
    assert post(url, {"confirm": True}).json()["status"] == "launched"
    assert post(f"/api/assets/{campaign['assets'][0]['id']}/regenerate").status_code == 409
    log = client.get("/api/audit", headers=MAYA).json()
    assert log[0]["action"] == "launch" and log[0]["user"] == "maya@example.edu" and log[0]["at"]


def test_edit_revokes_approval():
    asset = planned()["assets"][0]
    post(f"/api/assets/{asset['id']}/approve")
    result = client.put(f"/api/assets/{asset['id']}", json={"content": asset["content"]}, headers=MAYA)
    assert result.json()["assets"][0]["status"] == "draft"


def test_plan_cannot_exceed_budget():
    cid = post("/api/campaigns", BRIEF).json()["id"]
    body = {"options": [{"channel": "meta", "budget": 4001}]}
    assert post(f"/api/campaigns/{cid}/plan", body).status_code == 422


def test_audit_log_is_append_only():
    planned()
    with pytest.raises(Exception, match="append-only"), engine.begin() as connection:
        connection.execute(text("DELETE FROM audit"))


@pytest.mark.parametrize("reply,expected", [
    ('{"headline": "From Gemini", "description": "Hello"}', "From Gemini"),
    ("not json", "Online MBA Webinar")])
def test_gemini_reply_and_fallback(monkeypatch, reply, expected):
    payload = json.dumps({"candidates": [{"content": {"parts": [{"text": reply}]}}]}).encode()
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: io.BytesIO(payload))
    writer = LlmGenerator("test-key", TemplateGenerator())
    assert writer.generate("ad", "google_search", BRIEF)["headline"] == expected


def test_bad_password_and_tampered_token_are_rejected():
    body = {"email": "maya@example.edu", "password": "wrong"}
    assert client.post("/api/login", json=body).status_code == 401
    forged = {"Authorization": ADAM["Authorization"].replace("adam", "maya")}
    assert client.get("/api/campaigns", headers=forged).status_code == 401


def test_fix_unblocks_but_does_not_approve():
    asset = planned()["assets"][0]
    url = f"/api/assets/{asset['id']}"
    bad = {"headline": "x " * 20, "description": "Guaranteed job. Register free."}
    client.put(url, json={"content": bad}, headers=MAYA)
    fixed = post(url + "/fix").json()["assets"][0]
    assert fixed["issues"] == [] and fixed["status"] == "draft"


def test_reset_and_delete_keep_the_audit_trail():
    url = f"/api/campaigns/{planned()['id']}"
    assert post(url + "/reset").json()["assets"] == []
    assert client.delete(url, headers=MAYA).status_code == 200
    assert client.get("/api/campaigns", headers=MAYA).json() == []
    actions = [a["action"] for a in client.get("/api/audit", headers=MAYA).json()]
    assert actions[:2] == ["delete_campaign", "reset_plan"] and "approve_plan" in actions


def test_chat_reads_the_example_but_creates_nothing():
    message = "Plan a webinar for the Online MBA on Jan 14 with $4,000"
    brief = parse(message, date(2026, 12, 31))["brief"]
    assert (brief["event_type"], brief["program"], brief["budget"]) == ("Webinar", "Online MBA", 4000)
    assert brief["starts_at"] == "2027-01-14T18:00"
    assert post("/api/chat", {"message": message}).status_code == 200
    assert client.get("/api/campaigns", headers=MAYA).json() == []


def test_chat_asks_for_what_is_missing():
    reply = post("/api/chat", {"message": "Plan a webinar for the Online MBA"}).json()
    assert reply == {"missing": ["date", "budget"]}
