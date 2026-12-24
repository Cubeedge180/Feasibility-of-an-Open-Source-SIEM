"""Live triage: picks due alerts, stores the answer, survives failures."""

from __future__ import annotations

from collections import Counter

import pytest

from tests.test_triage_run import DIGEST, FACTS, _ollama, _output
from tests.test_triage_run import conn as conn  # noqa: F401  (fixture: alerts 1 log clear, 2 sudo)
from triage.ollama_client import RunInfo
from triage.watch import MAX_FAILURES, triage_next

INFO = RunInfo("qwen3:8b", DIGEST, "0.40.22", "b" * 40, 7)


def _make_due(conn) -> None:  # noqa: F811
    conn.execute("UPDATE alerts SET created_at = now() - interval '10 minutes'")


def _queue(conn) -> list[tuple]:  # noqa: F811
    return conn.execute("SELECT alert_id, priority, status FROM alert_queue").fetchall()


def test_alert_waits_until_its_context_is_complete(conn):  # noqa: F811
    assert triage_next(conn, _ollama("", []), INFO, FACTS, Counter()) is False
    _make_due(conn)
    assert triage_next(conn, _ollama(_output("1", None), []), INFO, FACTS, Counter()) is True


def test_worst_alert_first_and_each_alert_once(conn):  # noqa: F811
    _make_due(conn)
    client, failures = _ollama(_output("1", None), []), Counter()
    assert [triage_next(conn, client, INFO, FACTS, failures) for _ in range(3)] == [
        True, True, False,
    ]  # fmt: skip
    rows = conn.execute(
        "SELECT alert_id, condition, run_number, input_format, playbook_version_id IS NOT NULL"
        " FROM triage_outputs ORDER BY triage_id"
    ).fetchall()
    assert rows == [(1, None, 1, "normalised", True), (2, None, 1, "normalised", True)]
    assert {r[2] for r in _queue(conn)} == {"triaged"}


@pytest.mark.parametrize(
    ("evidence", "priority"),
    [(["F1"], "low"), ([], "high"), (["E99"], "high")],
    ids=["with-evidence", "without-evidence", "invented-evidence"],
)
def test_false_positive_lowers_priority_only_with_real_evidence(conn, evidence, priority):  # noqa: F811
    _make_due(conn)
    answer = {
        **_output("1", None),
        "assessment": "likely_false_positive",
        "evidence": evidence,
        "steps": [],
    }
    triage_next(conn, _ollama(answer, []), INFO, FACTS, Counter())
    # Still in the queue, severity untouched: a person closes alerts, never the model.
    assert (1, priority, "triaged") in _queue(conn)
    assert conn.execute("SELECT severity FROM alerts WHERE alert_id = 1").fetchone() == ("high",)
    # The alert got worse and waits for triage again: the old verdict no longer counts.
    conn.execute("UPDATE alerts SET status = 'new' WHERE alert_id = 1")
    assert (1, "high", "new") in _queue(conn)


def test_failing_alert_is_skipped_after_a_few_tries(conn):  # noqa: F811
    import httpx

    _make_due(conn)
    client = httpx.Client(
        base_url="http://ollama.test",
        transport=httpx.MockTransport(lambda _: httpx.Response(500, text="boom")),
    )
    failures: Counter[int] = Counter()
    while triage_next(conn, client, INFO, FACTS, failures):
        pass
    assert failures == {1: MAX_FAILURES, 2: MAX_FAILURES}
    assert {r[2] for r in _queue(conn)} == {"new"}  # not lost: retried after a restart
