"""What else happened on the host around an alert (decision D24).

One event rarely shows whether an alert is an attack, so code (never the model) picks related
events from one hour before the alert to two minutes after it: logins, account changes and sudo
or ssh activity first, then process starts, by the alert's own user and rare programs first.
Identical events are merged with a count. Everything left out is still counted by type.

Every item has a short reference (E1 event, A1 alert) the model cites as evidence and
triage.validate_output checks.
"""

from __future__ import annotations

import re
from collections import Counter
from datetime import UTC, datetime, timedelta
from typing import Any

import psycopg

BEFORE = timedelta(hours=1)
AFTER = timedelta(minutes=2)
MAX_EVENTS = 30
MAX_LOGIN_EVENTS = 15  # leaves room for process starts
MAX_ALERTS = 10
MAX_CHARS = 5000  # of all events together; random-looking text needs about 0.6 tokens a character
MAX_VALUE = 200
FETCH_LIMIT = 5000

# Logins, account and audit policy changes, new services and tasks.
SECURITY_IDS = (
    "1102 4616 4624 4625 4648 4697 4698 4702 4719 4720 4722 4723 4724 4725 4726 4728 4732 4738 4740"
).split()
# Process start, network connection, remote thread, process access, process tampering.
SYSMON_IDS = "1 3 8 10 25".split()
MACHINE_LOGONS = ["0", "4", "5"]  # system start, scheduled task, service: constant background

SHOWN_FIELDS = {
    "security": (
        "SubjectUserName TargetUserName LogonType IpAddress ServiceName TaskName MemberName"
    ).split(),
    "sysmon": (
        "User ParentImage Image CommandLine SourceImage TargetImage DestinationIp DestinationPort"
    ).split(),
    "auth": ["program", "user.name", "message"],
}
USER_FIELDS = ("SubjectUserName", "TargetUserName", "User", "user.name")
SUDO_RAN = re.compile(r"\s*\S+ : [A-Z]+=.*COMMAND=")
EVENT_TYPE = "coalesce(fields->>'EventID', fields->>'type', fields->>'program', '')"


def cut(value: Any, limit: int) -> Any:
    """Shorten a long string and say so, so one huge field cannot fill the prompt."""
    if isinstance(value, str) and len(value) > limit:
        return f"{value[:limit]}...[cut, {len(value)} characters in total]"
    return value


def _users(fields: dict[str, Any]) -> set[str]:
    names = {str(fields[k]).rsplit("\\", 1)[-1].casefold() for k in USER_FIELDS if fields.get(k)}
    return names - {"-", "system"}


def _shown(service: str, fields: dict[str, Any]) -> dict[str, Any]:
    if service == "auditd":  # EXECVE: the command is spread over a0, a1, ...
        args = [str(fields[f"a{i}"]) for i in range(20) if f"a{i}" in fields]
        return {"command": cut(" ".join(args), MAX_VALUE)}
    shown = {
        k: cut(fields[k], MAX_VALUE)
        for k in SHOWN_FIELDS[service]
        if fields.get(k) not in (None, "", "-")
    }
    return shown | sudo_result(shown)


def sudo_result(shown: dict[str, Any]) -> dict[str, str]:
    """sudo never says that a command ran; only a refusal has a reason after "user :"."""
    if shown.get("program") == "sudo" and SUDO_RAN.match(str(shown.get("message", ""))):
        return {"result": "sudo accepted the user and ran the command"}
    return {}


def _program(shown: dict[str, Any]) -> str:
    command = str(shown.get("command", "")).split(" ", 1)[0]
    return str(shown.get("Image") or shown.get("SourceImage") or command)


def _time(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="seconds")


def load_context(
    conn: psycopg.Connection,
    alert_id: int,
    event_id: int,
    host: str,
    first: datetime,
    last: datetime,
    alert_fields: dict[str, Any],
    exclude: re.Pattern[str] | None = None,
) -> dict[str, Any]:
    """Related alerts and events around [first, last]; `event_id` is the event already shown.

    `exclude` drops events whose text matches it. Only the experiment uses it, to hide the lab's
    own test runner; live triage must never hide events by their text.
    """
    window = {"host": host, "start": first - BEFORE, "end": last + AFTER, "shown": event_id}
    totals = Counter(
        {
            f"{service} {kind}".strip(): n
            for service, kind, n in conn.execute(
                f"SELECT service, {EVENT_TYPE}, count(*) FROM events WHERE host = %(host)s"
                " AND event_time BETWEEN %(start)s AND %(end)s AND event_id <> %(shown)s"
                " GROUP BY 1, 2",
                window,
            )
        }
    )
    rows = conn.execute(
        f"SELECT service, {EVENT_TYPE}, event_time, fields FROM events WHERE host = %(host)s"
        " AND event_time BETWEEN %(start)s AND %(end)s AND event_id <> %(shown)s AND ("
        "   service = 'security' AND fields->>'EventID' = ANY(%(security)s)"
        "     AND NOT (fields->>'EventID' = '4624' AND fields->>'LogonType' = ANY(%(machine)s))"
        "   OR service = 'sysmon' AND fields->>'EventID' = ANY(%(sysmon)s)"
        "   OR service = 'auth' AND fields->>'program' <> 'CRON'"
        "   OR service = 'auditd' AND fields->>'type' = 'EXECVE')"
        # Logins first, so a flood of process starts cannot push them out of the limit.
        " ORDER BY service IN ('security', 'auth') DESC,"
        " abs(extract(epoch FROM event_time - %(alert)s)), event_id LIMIT %(limit)s",
        window
        | {
            "security": SECURITY_IDS,
            "sysmon": SYSMON_IDS,
            "machine": MACHINE_LOGONS,
            "alert": last,
            "limit": FETCH_LIMIT,
        },
    ).fetchall()

    groups: dict[tuple, dict[str, Any]] = {}
    programs: Counter[str] = Counter()
    alert_users = _users(alert_fields)
    for service, kind, time, fields in rows:
        if exclude and exclude.search(" ".join(map(str, fields.values()))):
            continue
        shown = _shown(service, fields)
        program = _program(shown)
        programs[program] += 1
        group = groups.setdefault(
            (service, kind, tuple(shown.items())),
            {
                "source": f"{service} {kind}".strip(),
                "first": time,
                "last": time,
                "count": 0,
                "fields": shown,
                "login": service in ("security", "auth"),
                "same_user": bool(alert_users & _users(fields)),
                "program": program,
            },
        )
        group["count"] += 1
        group["first"], group["last"] = min(group["first"], time), max(group["last"], time)

    def distance(g: dict[str, Any]) -> float:
        return min(abs((g[k] - last).total_seconds()) for k in ("first", "last"))

    logins = sorted((g for g in groups.values() if g["login"]), key=distance)
    others = sorted(
        (g for g in groups.values() if not g["login"]),
        key=lambda g: (not g["same_user"], programs[g["program"]], distance(g)),
    )
    ranked = logins[:MAX_LOGIN_EVENTS] + others + logins[MAX_LOGIN_EVENTS:]
    chosen, chars = [], 0
    for g in ranked[:MAX_EVENTS]:
        chars += sum(len(k) + len(str(v)) + 6 for k, v in g["fields"].items()) + 80
        if chars > MAX_CHARS:
            break
        chosen.append(g)
    chosen.sort(key=lambda g: g["first"])
    for g in chosen:
        totals[g["source"]] -= g["count"]

    return {
        "from": _time(window["start"]),
        "to": _time(window["end"]),
        "alerts": _alerts(conn, alert_id, window, last),
        "events": [_event(i, g) for i, g in enumerate(chosen, start=1)],
        "not_shown": {k: n for k, n in totals.most_common(10) if n > 0},
    }


def _event(number: int, g: dict[str, Any]) -> dict[str, Any]:
    event = {"ref": f"E{number}", "time": _time(g["first"]), "source": g["source"]}
    if g["count"] > 1:
        event |= {"count": g["count"], "last_time": _time(g["last"])}
    return event | {"fields": g["fields"]}


def _alerts(
    conn: psycopg.Connection, alert_id: int, window: dict[str, Any], last: datetime
) -> list[dict[str, Any]]:
    """Other alerts on the host in the window, one entry per rule, nearest rules first."""
    rows = conn.execute(
        "SELECT r.title, count(*), min(a.first_event_time), max(a.last_event_time),"
        " (array_agg(a.severity ORDER BY a.alert_id DESC))[1]"
        " FROM alerts a JOIN rules r USING (rule_version_id)"
        " WHERE a.host = %(host)s AND a.alert_id <> %(alert)s"
        " AND a.last_event_time >= %(start)s AND a.first_event_time <= %(end)s"
        " GROUP BY r.title ORDER BY min(abs(extract(epoch FROM a.last_event_time - %(at)s))),"
        " r.title LIMIT %(limit)s",
        window | {"alert": alert_id, "at": last, "limit": MAX_ALERTS},
    ).fetchall()
    return [
        {
            "ref": f"A{i}",
            "title": title,
            "severity": severity,
            "count": count,
            "time": _time(start),
            "last_time": _time(end),
        }
        for i, (title, count, start, end, severity) in enumerate(rows, start=1)
    ]
