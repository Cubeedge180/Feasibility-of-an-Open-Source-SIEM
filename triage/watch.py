"""Triage every new alert as it arrives, until stopped with Ctrl+C.

Usage: python -m triage.watch

The live tool (decision D24): normalised text, playbook, context and organisation facts. An alert
is picked up two minutes after it was raised, so the model also sees what followed, worst severity
first. Outputs go to triage_outputs with no condition; `SELECT * FROM alert_queue` is the
analyst's list. State is alerts.status in the database, so a restart continues where it stopped.
"""

from __future__ import annotations

import sys
import time
from collections import Counter

import httpx
import psycopg

from triage.ollama_client import RunInfo, run_info, triage
from triage.run import (
    MODEL,
    PROMPT,
    connect,
    load_alert,
    load_facts,
    load_playbook,
    ollama,
    problems,
    register_playbook,
    store,
    user_content,
)
from triage.validate_output import schema_for

POLL_SECONDS = 5
RETRY_SECONDS = 30
MAX_FAILURES = 3

# Wait for the two minutes after the latest event, but at most ten: a guessing loop that never
# stops must not keep its own alert away from triage.
DUE = (
    "SELECT alert_id FROM alerts WHERE status = 'new' AND NOT alert_id = ANY(%s)"
    " AND now() >= least(greatest(created_at, last_event_time) + interval '2 minutes',"
    " created_at + interval '10 minutes')"
    " ORDER BY array_position(ARRAY['critical', 'high', 'medium', 'low', 'informational'],"
    " severity), created_at LIMIT 1"
)


def triage_next(
    conn: psycopg.Connection,
    client: httpx.Client,
    info: RunInfo,
    facts: list[dict[str, str]],
    failures: Counter[int],
) -> bool:
    """Triage the most urgent due alert. False if none is due."""
    skip = [alert_id for alert_id, n in failures.items() if n >= MAX_FAILURES]
    row = conn.execute(DUE, (skip,)).fetchone()
    if row is None:
        return False
    alert_id = row[0]
    try:
        alert, technique = load_alert(conn, alert_id, facts)
        playbook, playbook_text = load_playbook(technique)
        (previous,) = conn.execute(
            "SELECT count(*) FROM triage_outputs WHERE alert_id = %s AND condition IS NULL",
            (alert_id,),
        ).fetchone()
        content = user_content(alert, None, playbook_text)
        record = triage(
            client,
            info,
            PROMPT,
            content,
            str(alert_id),
            None,
            previous + 1,
            schema_for(alert, playbook),
        )
        record["validation_errors"] = problems(record, alert, playbook)
        playbook_id = (
            register_playbook(conn, playbook, playbook_text, info.git_commit) if playbook else None
        )
        with conn.transaction():
            store(conn, alert_id, record, playbook_id)
            # Unchanged severity only: if the alert got worse meanwhile, it stays new.
            conn.execute(
                "UPDATE alerts SET status = 'triaged'"
                " WHERE alert_id = %s AND status = 'new' AND severity = %s",
                (alert_id, alert["severity"]),
            )
    except (httpx.ConnectError, psycopg.OperationalError):
        raise  # Ollama or the database is down: not this alert's fault
    except (httpx.HTTPError, psycopg.Error, RuntimeError, ValueError) as e:
        failures[alert_id] += 1
        last = failures[alert_id] >= MAX_FAILURES
        print(f"alert {alert_id}: {e}" + (" (skipped until restart)" if last else ""), flush=True)
        return True
    output = record["output"] or {}
    print(
        f"alert {alert_id} ({alert['severity']}), {alert['rule']['title']}:"
        f" {output.get('assessment', 'no answer')}, {record['latency_ms'] / 1000:.1f} s, checks: "
        + ("; ".join(record["validation_errors"]) or "ok"),
        flush=True,
    )
    return True


def main() -> int:
    facts = load_facts()
    failures: Counter[int] = Counter()
    while True:
        try:
            with connect() as conn, ollama() as client:
                info = run_info(client, MODEL)
                print(f"watching for new alerts with {MODEL}, {len(facts)} fact(s)", flush=True)
                while True:
                    if not triage_next(conn, client, info, facts, failures):
                        time.sleep(POLL_SECONDS)
        except (httpx.HTTPError, psycopg.OperationalError) as e:
            print(f"not reachable, trying again in {RETRY_SECONDS} s: {e}", flush=True)
            time.sleep(RETRY_SECONDS)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
