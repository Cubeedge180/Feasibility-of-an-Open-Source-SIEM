"""Check one LLM triage output against the schema and against what it was given.

The automatic part of the grounding score in docs/thesis/research-design.md:
an output fails a check if it cites an event field the alert does not have,
cites a playbook step that was not in the prompt, proposes an action that no
cited step allows, or names an IP address, host, account, program, technique or
CVE in the explanation that nothing in the input mentions. A "likely false
positive" without evidence also fails; that message starts with "verdict:" and
does not count as a hallucination (D24). The human rater scores the rest (claims in the free-text
explanation, step correctness).

None of these checks runs an action. A valid proposed_action only goes to the
approval queue, where a person decides.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from triage.normalise_text import flatten
from triage.playbooks import Playbook, steps_by_id

SCHEMA = json.loads(
    (Path(__file__).resolve().parent / "output_schema.json").read_text(encoding="utf-8")
)


def _is_list_number(step_id: str) -> bool:
    """Without a playbook the model numbers its own steps "1", "2": not an invented fact (D23)."""
    return step_id.isdecimal()


# Names the explanation may only use if the input has them.
NAMES = [
    re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b"),
    re.compile(r"\bT\d{4}(?:\.\d{3})?\b"),
    re.compile(r"\bCVE-\d{4}-\d+\b", re.IGNORECASE),
    re.compile(r"\b[\w-]+\.(?:exe|dll|ps1|bat|vbs|sh|py)\b", re.IGNORECASE),
    re.compile(r"\b(?!SHA|UTF|ISO|AES|RSA|CVE)[A-Z][A-Z0-9]*-[A-Z0-9]*\d[A-Z0-9]*\b"),  # host
    re.compile(r"\b(?:user|account|host|process)(?: name| account)? ['\"]([^'\"\s]+)['\"]"),
    re.compile(r"([\w.-]+)\\[\w.$-]+"),  # domain of DOMAIN\\user
    re.compile(r"[\w.-]+\\([\w$-]+)"),  # user of DOMAIN\\user
]


def _leaves(value: Any) -> list[str]:
    if isinstance(value, dict):
        return [s for v in value.values() for s in _leaves(v)]
    if isinstance(value, list):
        return [s for v in value for s in _leaves(v)]
    return [str(value)]


def unsupported_names(explanation: str, given: Any) -> list[str]:
    """Names in the explanation that appear nowhere in what the model was given."""
    # shortcut: finds well-formed names only; claims in prose are left to the human rater.
    text = "\n".join(_leaves(given)).casefold()
    found = {name for pattern in NAMES for name in pattern.findall(explanation)}
    return sorted(name for name in found if name.casefold() not in text)


def check(output: Any, alert: dict[str, Any], playbooks: list[Playbook]) -> list[str]:
    """Problems with the output; an empty list means it passed every check.

    playbooks is what the prompt contained: empty in conditions C1 and C3.
    """
    errors = [
        f"schema: {e.json_path}: {e.message}"
        for e in Draft202012Validator(SCHEMA).iter_errors(output)
    ]
    if errors:
        return errors

    problems = []
    if output["alert_id"] != alert["alert_id"]:
        problems.append(f"alert_id {output['alert_id']!r} is not {alert['alert_id']!r}")

    context = alert.get("context", {"events": [], "alerts": []})
    fields = set(flatten(alert["event"]))
    fields.update(k for e in context["events"] for k in e["fields"])
    for name in output["cited_fields"]:
        if name not in fields:
            problems.append(f"cited field {name!r} is not in the alert")

    facts = alert.get("organisation_facts", [])
    refs = {item["ref"] for item in [*context["events"], *context["alerts"], *facts]}
    for ref in output["evidence"]:
        if ref not in refs:
            problems.append(f"evidence {ref!r} is not in the input")
    if output["assessment"] == "likely_false_positive" and not output["evidence"]:
        problems.append("verdict: likely_false_positive without evidence")

    for name in unsupported_names(output["explanation"], [alert, playbooks]):
        problems.append(f"{name!r} in the explanation is not in the input")

    known = steps_by_id(playbooks)
    cited = set()
    for step in output["steps"]:
        step_id = step["playbook_step_id"]
        if step_id is None or (not playbooks and _is_list_number(step_id)):
            continue
        if step_id not in known:
            problems.append(f"step id {step_id!r} is not in the given playbooks")
        cited.add(step_id)

    action = output["proposed_action"]
    if action is not None:
        step_id = action["playbook_step_id"]
        if not playbooks:
            if step_id is not None and not _is_list_number(step_id):
                problems.append(f"proposed action cites step {step_id!r} but no playbook was given")
        elif step_id not in known:
            problems.append(f"proposed action cites unknown step {step_id!r}")
        elif step_id not in cited:
            problems.append(f"proposed action step {step_id!r} is not among the output's steps")
        elif known[step_id].get("response_action") != action["response_action"]:
            problems.append(f"step {step_id!r} does not allow {action['response_action']!r}")
    return problems
