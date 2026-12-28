"""Triage of a stored alert end to end: database in, results file and triage_outputs out.
Ollama is stubbed at the HTTP boundary; the database is real."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import psycopg
import pytest
from fastapi.testclient import TestClient

from ingest.app import app
from triage import ollama_client
from triage.run import triage_alert

SAMPLES = Path(__file__).parent / "samples"
TOKEN = "test-token-not-secret"
DIGEST = "a" * 64
COMMIT = "b" * 40
FACTS = [{"ref": "F1", "text": "The account labadmin belongs to the IT administrator."}]
SUDO_LINE = (
    "2026-12-17T16:00:03.200000+02:00 kali sudo:      art : 1 incorrect password attempt ;"
    " TTY=unknown ; PWD=/tmp ; USER=root ; COMMAND=/usr/bin/whoami"
)


@pytest.fixture
def conn(database_url: str, monkeypatch: pytest.MonkeyPatch):
    """Database holding one log-clear alert (1) and one sudo alert (2), raised by ingest."""
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("INGEST_TOKEN", TOKEN)
    monkeypatch.setattr(ollama_client, "git_commit", lambda: COMMIT)
    batches = [
        ("windows", {"System": (SAMPLES / "win_security_1102.xml").read_text(), "host": "win"}),
        ("auth", {"log": SUDO_LINE, "host": "kali"}),
    ]
    with TestClient(app) as client:
        for tag, record in batches:
            response = client.post(
                "/v1/events",
                json=[record],
                headers={"Authorization": f"Bearer {TOKEN}", "X-Fluent-Tag": tag},
            )
            assert response.json()["alerts"] == 1
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


def _output(alert_id: str, step: str | None) -> dict[str, Any]:
    return {
        "alert_id": alert_id,
        "explanation": "The Security log was cleared.",
        "attack_signs": "none",
        "normal_reason": "none",
        "severity": "high",
        "assessment": "uncertain",
        "cited_fields": ["EventID"],
        "evidence": [],
        "steps": [{"action": "Find who cleared the log.", "playbook_step_id": step}],
        "proposed_action": None,
    }


def _ollama(content: Any, chats: list[dict[str, Any]]) -> httpx.Client:
    """Stub server; `content` is the answer to every chat request (a dict is sent as JSON)."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "qwen3:8b", "digest": DIGEST}]})
        if request.url.path == "/api/version":
            return httpx.Response(200, json={"version": "0.40.22"})
        chats.append(json.loads(request.content))
        text = content if isinstance(content, str) else json.dumps(content)
        return httpx.Response(200, json={"message": {"content": text}, "done_reason": "stop"})

    return httpx.Client(base_url="http://ollama.test", transport=httpx.MockTransport(handler))


def _inputs(chats: list[dict[str, Any]]) -> list[str]:
    return [c["messages"][1]["content"] for c in chats]


def test_all_conditions_are_stored_in_database_and_results_file(conn, tmp_path: Path):
    client = _ollama(_output("1", None), [])
    triage_alert(conn, client, 1, ["C1", "C2", "C3", "C4"], runs=2, out_dir=tmp_path, facts=FACTS)

    lines = (tmp_path / "outputs.jsonl").read_text().splitlines()
    records = [json.loads(line) for line in lines]
    assert sorted((r["condition"], r["run"]) for r in records) == [
        (c, n) for c in ("C1", "C2", "C3", "C4") for n in (1, 2)
    ]
    for r in records:
        assert (r["alert_id"], r["model_digest"], r["git_commit"]) == ("1", DIGEST, COMMIT)
        assert (r["seed"], r["temperature"], r["num_ctx"]) == (20261014, 0, 8192)
        assert len(r["prompt_sha256"]) == 64
        assert r["validation_errors"] == []
    rows = conn.execute(
        "SELECT condition, input_format, schema_valid, technique FROM triage_outputs"
        " LEFT JOIN playbooks USING (playbook_version_id) WHERE run_number = 1 ORDER BY 1"
    ).fetchall()
    assert rows == [
        ("C1", "raw_json", True, None),
        ("C2", "raw_json", True, "T1685.005"),
        ("C3", "normalised", True, None),
        ("C4", "normalised", True, "T1685.005"),
    ]


def test_conditions_differ_only_in_alert_form_and_playbook(conn, tmp_path: Path):
    chats: list[dict[str, Any]] = []
    client = _ollama(_output("1", None), chats)
    triage_alert(conn, client, 1, ["C1", "C2", "C3", "C4"], runs=1, out_dir=tmp_path, facts=FACTS)

    c1, c2, c3, c4 = _inputs(chats)
    playbook = Path("playbooks/T1685.005.yml").read_text()
    assert c2 == c1 + c2[len(c1) :] and c4 == c3 + c4[len(c3) :]
    assert c2[len(c1) :] == c4[len(c3) :] and playbook in c2
    assert '"SubjectUserName": "labadmin"' in c1 and "<Event" not in c1
    assert "SubjectUserName]: WIN-LAB01\\labadmin" in c3
    assert len({c["messages"][0]["content"] for c in chats}) == 1  # one system prompt


def test_linux_alert_names_host_and_time_in_both_forms(conn, tmp_path: Path):
    # auth.log fields hold only program and message; host and time are on the stored event.
    chats: list[dict[str, Any]] = []
    client = _ollama({**_output("2", None), "cited_fields": ["host.name"]}, chats)
    triage_alert(conn, client, 2, ["C1", "C3"], runs=1, out_dir=tmp_path, facts=FACTS)

    c1, c3 = _inputs(chats)
    assert '"host.name": "kali"' in c1 and '"@timestamp": "2026-12-17T14:00:03.200000+00:00"' in c1
    assert "Host [host.name]: kali." in c3
    assert conn.execute("SELECT validation_errors FROM triage_outputs").fetchall() == [([],), ([],)]


@pytest.mark.parametrize(
    ("content", "schema_valid", "error"),
    [
        ("not json", False, "not JSON"),
        ({"alert_id": "1"}, False, "schema:"),
        (_output("1", "T9999-1"), True, "T9999-1"),
    ],
    ids=["not-json", "wrong-shape", "invented-step"],
)
def test_bad_output_is_kept_with_its_errors(conn, tmp_path, content, schema_valid, error):
    triage_alert(conn, _ollama(content, []), 1, ["C4"], runs=1, out_dir=tmp_path, facts=FACTS)

    [(valid, [first, *_])] = conn.execute(
        "SELECT schema_valid, validation_errors FROM triage_outputs"
    ).fetchall()
    assert valid is schema_valid and error in first
    [line] = (tmp_path / "outputs.jsonl").read_text().splitlines()
    assert json.loads(line)["validation_errors"][0] == first


def test_repeating_a_stored_run_is_refused_before_the_model_is_called(conn, tmp_path: Path):
    chats: list[dict[str, Any]] = []
    client = _ollama(_output("1", None), chats)
    triage_alert(conn, client, 1, ["C1"], runs=1, out_dir=tmp_path, facts=FACTS)
    with pytest.raises(ValueError, match="C1 run 1"):
        triage_alert(conn, client, 1, ["C3", "C1"], runs=1, out_dir=tmp_path, facts=FACTS)
    assert len(chats) == 1


def test_unknown_alert_is_an_error(conn, tmp_path: Path):
    with pytest.raises(LookupError, match="99"):
        triage_alert(conn, _ollama("", []), 99, ["C1"], runs=1, out_dir=tmp_path, facts=FACTS)
