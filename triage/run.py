"""Triage one stored alert with the local model and store every output.

Usage: python -m triage.run <alert_id> <out_dir> [--conditions C1 C2 C3 C4] [--runs 1]

Runs on the Mac next to Ollama (D22). Reads the alert from PostgreSQL, builds the input of each
condition (docs/thesis/research-design.md, section 4.1), and saves each output twice: as a line
in <out_dir>/outputs.jsonl, which eval/blind.py reads, and as a row in triage_outputs.

The database is the compose one on localhost; POSTGRES_PASSWORD and POSTGRES_PORT come from the
environment, with docker-compose.yml's defaults.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import UTC
from pathlib import Path
from typing import Any

import httpx
import psycopg
import yaml
from psycopg.types.json import Jsonb

from triage.context import cut, load_context
from triage.normalise_text import Alert, normalise
from triage.ollama_client import CONDITIONS, run_info, triage
from triage.playbooks import PLAYBOOKS_DIR, Playbook, load
from triage.validate_output import check, instruction_warning, schema_for

MODEL = "qwen3:8b"  # D20
OLLAMA_URL = "http://127.0.0.1:11434"  # localhost only (D22)
PROMPT = Path(__file__).resolve().parent / "prompts" / "triage_v2.txt"
FACTS = Path(__file__).resolve().parent.parent / "lab-local" / "facts.yml"  # never in git
FACTS_EXAMPLE = Path(__file__).resolve().parent / "facts.example.yml"
MAX_FIELD = 1000  # characters per field of the alert's own event
# The lab's own attack runner names techniques in its command lines, which would tell the model
# the answer. Hidden from the context in the experiment only, never in live triage.
LAB_RUNNER = re.compile(r"run_atomic|atomicredteam|atomic-red-team|invoke-atomic", re.IGNORECASE)


def load_facts(path: Path = FACTS) -> list[dict[str, str]]:
    """Facts about the organisation as F1, F2, ...; no file means no facts."""
    if not path.exists():
        return []
    facts = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("facts") or []
    if not isinstance(facts, list) or not all(isinstance(f, str) and f.strip() for f in facts):
        raise ValueError(f"{path}: `facts` must be a list of sentences")
    examples = yaml.safe_load(FACTS_EXAMPLE.read_text(encoding="utf-8"))["facts"]
    if left := [f for f in facts if f in examples]:
        raise ValueError(f"{path} still has the example sentence {left[0]!r}; edit or remove it")
    return [{"ref": f"F{i}", "text": f.strip()} for i, f in enumerate(facts, start=1)]


def load_alert(
    conn: psycopg.Connection,
    alert_id: int,
    facts: list[dict[str, str]],
    exclude: re.Pattern[str] | None = None,
) -> tuple[Alert, str | None]:
    """The alert with its context and facts (triage.normalise_text), and its ATT&CK technique.

    A grouped alert shows its latest event; the earlier ones are in the context.
    """
    row = conn.execute(
        "SELECT a.created_at, a.severity, a.occurrences, a.technique_ids, a.first_event_time,"
        " a.last_event_time, r.source_text, e.event_id, e.product, e.host, e.event_time, e.fields"
        " FROM alerts a JOIN rules r USING (rule_version_id)"
        " JOIN alert_events USING (alert_id) JOIN events e USING (event_id)"
        " WHERE a.alert_id = %s ORDER BY e.event_time DESC, e.event_id DESC LIMIT 1",
        (alert_id,),
    ).fetchone()
    if row is None:
        raise LookupError(f"no alert {alert_id} in the database")
    (created_at, severity, occurrences, techniques, first, last, source_text) = row[:7]
    (event_id, product, host, event_time, fields) = row[7:]
    context = load_context(conn, alert_id, event_id, host, first, last, fields, exclude)
    if product == "linux":
        # Log lines are parsed without their host and time; Windows events carry both.
        fields = {
            "@timestamp": event_time.astimezone(UTC).isoformat(),
            "host.name": host,
            **fields,
        }
    rule = yaml.safe_load(source_text)
    alert = {
        "alert_id": str(alert_id),
        "created_at": created_at.astimezone(UTC).isoformat(),
        "weekday": f"{event_time.astimezone(UTC):%A}",  # the model cannot work it out from a date
        "severity": severity,
        "occurrences": occurrences,
        "rule": {k: rule[k] for k in ("id", "title", "level", "tags", "description") if k in rule},
        "event": {k: cut(v, MAX_FIELD) for k, v in fields.items()},
        "organisation_facts": facts,
        "context": context,
    }
    alert["warning"] = instruction_warning(alert)
    # shortcut: the first technique's playbook only, enough while each rule tags one technique.
    return alert, techniques[0] if techniques else None


def user_content(alert: Alert, condition: str | None, playbook_text: str | None) -> str:
    """What the model gets: C1/C2 raw JSON, C3/C4 normalised text; C2/C4 add the playbook.

    None is live triage: normalised text, and the playbook if the technique has one.
    """
    if condition in ("C1", "C2"):
        text = json.dumps(alert, indent=1, ensure_ascii=False)
    else:
        text = normalise(alert)
    content = f"Alert:\n{text}\n"
    if condition in ("C1", "C3") or playbook_text is None:
        return content
    return f"{content}\nPlaybook:\n{playbook_text}"


def load_playbook(technique: str | None) -> tuple[Playbook | None, str | None]:
    path = PLAYBOOKS_DIR / f"{technique}.yml"
    return (load(path), path.read_text(encoding="utf-8")) if path.exists() else (None, None)


def register_playbook(conn: psycopg.Connection, playbook: Playbook, text: str, commit: str) -> int:
    """Record this playbook version and its steps once per content hash; return its id."""
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    with conn.transaction():
        row = conn.execute(
            "INSERT INTO playbooks (technique, title, attack_version, body, source_sha256,"
            " git_commit) VALUES (%s, %s, %s, %s, %s, %s)"
            " ON CONFLICT (technique, source_sha256) DO NOTHING RETURNING playbook_version_id",
            (
                playbook["technique"],
                playbook["title"],
                playbook["attack_version"],
                Jsonb(playbook),
                sha,
                commit,
            ),
        ).fetchone()
        if row is None:
            return conn.execute(
                "SELECT playbook_version_id FROM playbooks"
                " WHERE technique = %s AND source_sha256 = %s",
                (playbook["technique"], sha),
            ).fetchone()[0]
        for position, step in enumerate(playbook["steps"], start=1):
            conn.execute(
                "INSERT INTO playbook_steps (playbook_version_id, step_id, position, phase,"
                " action, destructive, requires_approval, response_action)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (
                    row[0],
                    step["id"],
                    position,
                    step["phase"],
                    step["action"],
                    step["destructive"],
                    step.get("requires_approval", False),
                    step.get("response_action"),
                ),
            )
    return row[0]


def triage_alert(
    conn: psycopg.Connection,
    client: httpx.Client,
    alert_id: int,
    conditions: list[str],
    runs: int,
    out_dir: Path,
    facts: list[dict[str, str]],
) -> list[dict[str, Any]]:
    """Runs 1..runs of each condition on one alert; every output is saved as soon as it exists."""
    alert, technique = load_alert(conn, alert_id, facts, exclude=LAB_RUNNER)
    info = run_info(client, MODEL)
    prompt_sha = hashlib.sha256(PROMPT.read_bytes()).hexdigest()
    playbook, playbook_text = load_playbook(technique)
    if playbook is None:
        raise ValueError(f"alert {alert_id}: no playbook for {technique}, needed for C2 and C4")

    todo = [(condition, run) for run in range(1, runs + 1) for condition in conditions]
    for condition, run in todo:
        if conn.execute(
            "SELECT 1 FROM triage_outputs WHERE alert_id = %s AND condition = %s"
            " AND run_number = %s AND model_digest = %s AND prompt_sha256 = %s"
            " AND NOT wrong_playbook",
            (alert_id, condition, run, info.model_digest, prompt_sha),
        ).fetchone():
            raise ValueError(f"alert {alert_id}: {condition} run {run} is already stored")

    playbook_id = register_playbook(conn, playbook, playbook_text, info.git_commit)
    out_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for condition, run in todo:
        content = user_content(alert, condition, playbook_text)
        record = triage(
            client,
            info,
            PROMPT,
            content,
            alert["alert_id"],
            condition,
            run,
            schema_for(alert, live=False),
        )
        with_playbook = condition in ("C2", "C4")
        record["validation_errors"] = problems(record, alert, playbook if with_playbook else None)
        with (out_dir / "outputs.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        store(conn, alert_id, record, playbook_id if with_playbook else None)
        records.append(record)
    return records


def problems(record: dict[str, Any], alert: Alert, playbook: Playbook | None) -> list[str]:
    if record["output"] is None:
        return ["output is not JSON"]
    return check(record["output"], alert, [playbook] if playbook else [])


def store(
    conn: psycopg.Connection, alert_id: int, record: dict[str, Any], playbook_id: int | None
) -> None:
    errors = record["validation_errors"]
    output = record["output"]
    conn.execute(
        "INSERT INTO triage_outputs (alert_id, condition, run_number, model_tag, model_digest,"
        " ollama_version, temperature, seed, prompt_path, prompt_sha256, input_format,"
        " playbook_version_id, input_text, input_sha256, git_commit, output, output_raw,"
        " schema_valid, validation_errors, latency_ms)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        (
            alert_id,
            record["condition"],
            record["run"],
            record["model"],
            record["model_digest"],
            record["ollama_version"],
            record["temperature"],
            record["seed"],
            f"triage/prompts/{record['prompt_file']}",
            record["prompt_sha256"],
            "raw_json" if record["condition"] in ("C1", "C2") else "normalised",
            playbook_id,
            record["input_text"],
            record["input_sha256"],
            record["git_commit"],
            None if output is None else Jsonb(output),
            record["raw_output"],
            output is not None and not any(e.startswith("schema:") for e in errors),
            errors,
            record["latency_ms"],
        ),
    )


def connect() -> psycopg.Connection:
    return psycopg.connect(
        host="127.0.0.1",
        port=os.environ.get("POSTGRES_PORT", "5432"),
        user="siem",
        dbname="siem",
        password=os.environ.get("POSTGRES_PASSWORD", "siem-dev-only"),
        autocommit=True,
    )


def ollama() -> httpx.Client:
    # Model load plus a long answer on the Mac's GPU takes far more than httpx's 5 s default.
    return httpx.Client(base_url=OLLAMA_URL, timeout=300, trust_env=False)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("alert_id", type=int)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument(
        "--conditions", nargs="+", choices=sorted(CONDITIONS), default=sorted(CONDITIONS)
    )
    parser.add_argument("--runs", type=int, default=1)
    args = parser.parse_args(argv)

    facts = load_facts()
    print(f"{len(facts)} organisation fact(s) from {FACTS}")
    with connect() as conn, ollama() as client:
        records = triage_alert(
            conn, client, args.alert_id, args.conditions, args.runs, args.out_dir, facts
        )
    for r in records:
        checks = "; ".join(r["validation_errors"]) or "ok"
        print(f"{r['condition']} run {r['run']}: {r['latency_ms'] / 1000:.1f} s, checks: {checks}")
    print(f"{len(records)} outputs saved in {args.out_dir / 'outputs.jsonl'} and the database")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
