import copy
from pathlib import Path

import pytest

from tests.test_normalise_text import ALERT
from triage.playbooks import load
from triage.validate_output import check

PLAYBOOK = load(Path("playbooks/T1685.005.yml"))
GOOD = {
    "alert_id": "A-0001",
    "explanation": "The Security log on WIN-LAB01 was cleared by LAB\\labadmin.",
    "attack_signs": "none",
    "normal_reason": "none",
    "severity": "high",
    "assessment": "uncertain",
    "evidence": [],
    "cited_fields": ["Computer", "SubjectUserName", "EventID"],
    "steps": [
        {"action": "Ask IT whether the clear was planned.", "playbook_step_id": "T1685.005-1"},
        {"action": "Disable the account.", "playbook_step_id": "T1685.005-3"},
    ],
    "proposed_action": {"response_action": "disable_account", "playbook_step_id": "T1685.005-3"},
}


def test_good_output_passes():
    assert check(GOOD, ALERT, [PLAYBOOK]) == []


def test_schema_violation():
    bad = dict(GOOD, severity="extreme")
    assert check(bad, ALERT, [PLAYBOOK])[0].startswith("schema:")


def test_invented_field_and_step():
    bad = copy.deepcopy(GOOD)
    bad["cited_fields"].append("IpAddress")
    bad["steps"].append({"action": "Reboot.", "playbook_step_id": "T1685.005-9"})
    problems = check(bad, ALERT, [PLAYBOOK])
    assert any("IpAddress" in p for p in problems)
    assert any("T1685.005-9" in p for p in problems)


def test_action_must_match_its_step():
    bad = copy.deepcopy(GOOD)
    bad["proposed_action"]["response_action"] = "block_ip"
    assert any("does not allow" in p for p in check(bad, ALERT, [PLAYBOOK]))


def test_action_step_must_be_in_steps():
    bad = copy.deepcopy(GOOD)
    bad["proposed_action"]["playbook_step_id"] = "T1685.005-4"
    bad["proposed_action"]["response_action"] = "isolate_host"
    assert any("not among" in p for p in check(bad, ALERT, [PLAYBOOK]))


def test_no_playbook_condition():
    out = copy.deepcopy(GOOD)
    for s in out["steps"]:
        s["playbook_step_id"] = None
    out["proposed_action"]["playbook_step_id"] = None
    assert check(out, ALERT, []) == []


def test_no_playbook_condition_flags_cited_action_step():
    out = copy.deepcopy(GOOD)
    for s in out["steps"]:
        s["playbook_step_id"] = None
    out["proposed_action"]["playbook_step_id"] = "T9999-1"
    assert any("T9999-1" in p for p in check(out, ALERT, []))


def test_no_playbook_condition_accepts_plain_list_numbers():
    # qwen3:8b numbers its own steps when no playbook is given (D23).
    out = copy.deepcopy(GOOD)
    out["steps"][0]["playbook_step_id"] = "1"
    out["steps"][1]["playbook_step_id"] = "2"
    out["proposed_action"]["playbook_step_id"] = "2"
    assert check(out, ALERT, []) == []
    # With a playbook, a plain number still cites a step that does not exist.
    assert any("'1'" in p for p in check(out, ALERT, [PLAYBOOK]))


def test_no_playbook_condition_still_flags_an_invented_playbook_id():
    out = copy.deepcopy(GOOD)
    out["proposed_action"] = None
    assert any("T1685.005-1" in p for p in check(out, ALERT, []))


CONTEXT = {
    "alerts": [],
    "events": [{"ref": "E1", "fields": {"Image": "C:\\Windows\\System32\\wevtutil.exe"}}],
}
RICH = dict(
    ALERT, context=CONTEXT, organisation_facts=[{"ref": "F1", "text": "labadmin patches at night."}]
)


def test_false_positive_needs_evidence_that_exists():
    out = dict(GOOD, assessment="likely_harmless")
    assert check(out, RICH, [PLAYBOOK]) == ["verdict: likely_harmless without evidence"]
    assert check(dict(out, evidence=["F1", "E1"]), RICH, [PLAYBOOK]) == []
    assert any("E7" in p for p in check(dict(out, evidence=["E7"]), RICH, [PLAYBOOK]))


def test_context_fields_can_be_cited():
    assert check(dict(GOOD, cited_fields=["Image"]), RICH, [PLAYBOOK]) == []


@pytest.mark.parametrize(
    "invented",
    [
        "The login came from 203.0.113.9.",
        "This is technique T1059.001.",
        "It used CVE-2021-44228.",
        "The tool was mimikatz.exe.",
        "Host WIN-DC07 was hit.",
        "The user 'mallory' did it.",
        "LAB\\mallory cleared the log.",
    ],
)
def test_invented_name_in_explanation_is_flagged(invented):
    problems = check(dict(GOOD, explanation=invented), RICH, [PLAYBOOK])
    assert len(problems) == 1 and "in the explanation is not in the input" in problems[0]


def test_real_names_in_explanation_pass():
    text = (
        "The user 'labadmin' (LAB\\labadmin) cleared the log on WIN-LAB01 with wevtutil.exe,"
        " T1685.005. The host's log uses SHA-256 and event 1102."
    )
    assert check(dict(GOOD, explanation=text), RICH, [PLAYBOOK]) == []
