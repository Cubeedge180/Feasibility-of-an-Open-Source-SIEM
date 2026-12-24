"""Context for one alert: the telling events must survive a busy host."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta

import psycopg
import pytest
from psycopg.types.json import Jsonb

from triage.context import MAX_CHARS, MAX_EVENTS, load_context

T0 = datetime(2026, 12, 18, 14, 0, tzinfo=UTC)
ALERT = {"SubjectUserName": "labuser"}


@pytest.fixture
def conn(database_url: str):
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


def _add(conn, minutes: float, service: str, host: str = "win", times: int = 1, **fields) -> int:
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO events (event_time, host, product, service, fields)"
            " VALUES (%s, %s, 'windows', %s, %s)",
            [(T0 + timedelta(minutes=minutes), host, service, Jsonb(fields))] * times,
        )
    return conn.execute("SELECT max(event_id) FROM events").fetchone()[0]


def _context(conn, shown: int = 0, exclude=None) -> dict:
    return load_context(conn, 0, shown, "win", T0, T0, ALERT, exclude)


def test_rare_events_survive_a_flood_of_background_noise(conn):
    # Counts as on the lab's Windows VM in the hour before alert 16, times five.
    for i in range(50):
        _add(conn, -1 - i, "sysmon", times=135, EventID=1, User="NT AUTHORITY\\SYSTEM",
             Image="C:\\agent\\collector.exe", CommandLine=f"collector.exe -b {i}")  # fmt: skip
    _add(conn, -5, "security", times=175, EventID=4624, LogonType="5", TargetUserName="SYSTEM")
    _add(conn, -5, "security", times=1700, EventID=5379, SubjectUserName="labuser")
    _add(conn, -40, "security", EventID=4625, TargetUserName="labuser", LogonType="3")
    _add(conn, -30, "sysmon", EventID=1, User="WIN\\labuser", Image="C:\\tmp\\odd.exe")
    _add(conn, 1, "sysmon", EventID=1, User="WIN\\other", Image="C:\\tmp\\rare.exe")

    context = _context(conn)

    shown = json.dumps(context["events"])
    assert "odd.exe" in shown and "rare.exe" in shown and '"security 4625"' in shown
    assert "security 4624" not in shown  # service logons are background
    assert len(context["events"]) <= MAX_EVENTS and len(shown) < 2 * MAX_CHARS
    assert context["not_shown"]["security 5379"] == 1700
    total = sum(e.get("count", 1) for e in context["events"]) + sum(context["not_shown"].values())
    assert total == 135 * 50 + 175 + 1700 + 3  # nothing is dropped silently


def test_only_the_same_host_within_the_window(conn):
    _add(conn, -61, "security", EventID=4625, TargetUserName="too_early")
    _add(conn, 3, "security", EventID=4625, TargetUserName="too_late")
    _add(conn, -1, "security", host="other", EventID=4625, TargetUserName="elsewhere")
    shown = _add(conn, 0, "security", EventID=1102, SubjectUserName="the_alert_itself")
    assert _context(conn, shown)["events"] == []


def test_identical_events_are_merged_with_a_count(conn):
    for minute in (-10, -5, -1):
        _add(conn, minute, "auth", program="sshd", message="Failed password for root")
    [event] = _context(conn)["events"]
    assert (event["ref"], event["count"]) == ("E1", 3)
    assert event["time"] == "2026-12-18T13:50:00+00:00"
    assert event["last_time"] == "2026-12-18T13:59:00+00:00"


def test_long_values_are_cut_and_the_total_is_bounded(conn):
    for i in range(40):
        _add(conn, -i, "sysmon", EventID=1, User="WIN\\labuser", Image=f"C:\\p{i}.exe",
             CommandLine=f"{i} " + "A" * 5000)  # fmt: skip
    events = _context(conn)["events"]
    assert events and len(json.dumps(events)) < 2 * MAX_CHARS
    assert "cut, 500" in events[0]["fields"]["CommandLine"]


def test_excluded_events_are_not_shown_but_still_counted(conn):
    _add(conn, -1, "sysmon", EventID=1, CommandLine="powershell -File run_atomic.ps1")
    context = _context(conn, exclude=re.compile("run_atomic"))
    assert context["events"] == [] and context["not_shown"] == {"sysmon 1": 1}
    assert len(_context(conn)["events"]) == 1
