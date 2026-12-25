"""Run the hand-made cases in eval/triage_cases.yml through the real model.

Usage: python -m eval.check_triage_cases

Uses the live setup (normalised text, playbook, same prompt and model settings) but no database,
and stores nothing. Exits 1 if a verdict is not accepted or an automatic check fails. For
improving the triage; not a thesis measurement.
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from triage.context import sudo_result
from triage.normalise_text import attack_tags
from triage.ollama_client import run_info, triage
from triage.run import MODEL, PROMPT, load_playbook, ollama, problems, user_content
from triage.validate_output import instruction_warning, schema_for

CASES = Path(__file__).resolve().parent / "triage_cases.yml"
REPO = CASES.parent.parent


def load_cases(path: Path = CASES) -> dict[str, dict[str, Any]]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def build_alert(name: str, case: dict[str, Any]) -> tuple[dict[str, Any], str]:
    """The alert in the shape triage.run.load_alert gives, and its technique."""
    rule = yaml.safe_load((REPO / case["rule"]).read_text(encoding="utf-8"))
    time = case["event"].get("TimeCreated") or case["event"]["@timestamp"]
    alert = {
        "alert_id": name,
        "created_at": time,
        "weekday": f"{datetime.fromisoformat(time):%A}",
        "severity": case.get("severity", rule["level"]),
        "occurrences": case.get("occurrences", 1),
        "rule": {k: rule[k] for k in ("id", "title", "level", "tags", "description")},
        "event": case["event"],
        "organisation_facts": [
            {"ref": f"F{i}", "text": text} for i, text in enumerate(case.get("facts", []), 1)
        ],
        "context": {
            "from": "one hour before",
            "to": "two minutes after",
            "alerts": [],
            "events": [
                {"ref": f"E{i}", **e, "fields": e["fields"] | sudo_result(e["fields"])}
                for i, e in enumerate(case.get("events", []), 1)
            ],
            "not_shown": {},
        },
    }
    alert["warning"] = instruction_warning(alert)
    return alert, attack_tags(rule["tags"])[0][0]


def main() -> int:
    failed = 0
    cases = load_cases()
    with ollama() as client:
        info = run_info(client, MODEL, allow_dirty=True)  # nothing is stored
        for number, (name, case) in enumerate(cases.items(), start=1):
            # The model sees a plain number: the case name would give the answer away.
            alert, technique = build_alert(str(number), case)
            playbook, playbook_text = load_playbook(technique)
            content = user_content(alert, None, playbook_text)
            record = triage(
                client, info, PROMPT, content, str(number), None, 1, schema_for(alert, playbook)
            )
            errors = problems(record, alert, playbook)
            output = record["output"] or {}
            verdict = output.get("assessment")
            ok = verdict in case["accept"] and not errors
            failed += not ok
            print(
                f"{'PASS' if ok else 'FAIL'}  {name}: {verdict}, evidence {output.get('evidence')}"
            )
            if not ok:
                print(f"      accepted: {', '.join(case['accept'])}. {case['why']}")
                print(f"      checks: {'; '.join(errors) or 'ok'}")
            for field in ("explanation", "attack_signs", "normal_reason"):
                print(f"      {field}: {output.get(field)}")
    print(f"{len(cases) - failed} of {len(cases)} cases passed (commit {info.git_commit[:7]})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
