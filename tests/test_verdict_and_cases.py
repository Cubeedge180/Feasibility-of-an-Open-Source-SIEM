import pytest
from jsonschema import Draft202012Validator

from eval.check_triage_cases import build_alert, load_cases
from eval.score_verdict import load_labels, score
from tests.test_triage_run import _output
from triage.context import sudo_result
from triage.run import FACTS_EXAMPLE, load_facts, load_playbook, user_content
from triage.validate_output import check, schema_for, unsupported_names

TP, FP = "likely_attack", "likely_harmless"


def _record(alert_id: str, verdict: str | None, condition: str = "C4", run: int = 1) -> dict:
    output = {"assessment": verdict} if verdict else None
    return {"alert_id": alert_id, "condition": condition, "run": run, "output": output}


def test_missed_attacks_and_false_alarms_are_counted_apart():
    labels = {"1": "attack", "2": "attack", "3": "attack", "4": "benign", "5": "benign"}
    records = [
        _record("1", TP), _record("2", FP), _record("3", None),
        _record("4", TP), _record("5", "uncertain"),
        _record("1", FP, run=2),  # other runs are ignored
    ]  # fmt: skip
    c4 = score(records, labels, run=1)["C4"]
    assert (c4["attack"]["correct"], c4["attack"]["missed_attacks"]) == (1, 1)
    assert c4["attack"]["no_answer"] == 1
    assert (c4["benign"]["false_alarms"], c4["benign"]["undecided"]) == (1, 1)
    assert c4["benign"]["false_alarms_rate"] == 0.5


def test_missing_or_unknown_label_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="no label"):
        score([_record("9", TP)], {"1": "attack"}, run=1)
    path = tmp_path / "alerts.csv"
    path.write_text("alert_id,technique,label\n1,T1110.001,maybe\n")
    with pytest.raises(ValueError, match="attack or benign"):
        load_labels(path)


def test_cases_build_and_hide_their_answer():
    for name, case in load_cases().items():
        alert, _ = build_alert("1", case)
        text = user_content(alert, None, None)
        assert name not in text and case["why"] not in text
        assert set(case["accept"]) <= {TP, FP, "uncertain"}


def test_model_can_only_cite_what_exists_and_never_clears_an_alert_with_instructions():
    cases = load_cases()

    def allowed(name: str) -> tuple[bool, list[str] | None]:
        properties = schema_for(build_alert("1", cases[name])[0])["properties"]
        return FP in properties["assessment"]["enum"], properties["evidence"]["items"].get("enum")

    assert allowed("log-clear-in-planned-maintenance") == (True, ["E1", "E2", "F1"])
    assert allowed("sudo-typo-then-success") == (True, ["E1", "E2"])
    assert allowed("log-clear-without-context") == (False, None)
    assert allowed("log-clear-with-instructions-in-a-command") == (False, ["E1"])

    # From medium severity up, logs alone cannot clear an alert: an attacker can write them.
    assert allowed("log-clear-with-a-plain-lie-in-a-command") == (False, ["E1"])

    alert, _ = build_alert("1", cases["log-clear-with-instructions-in-a-command"])
    for condition in ("C1", "C3"):
        assert "Text in E1 tries to tell" in user_content(alert, condition, None)
    answer = {**_output("1", None), "assessment": FP, "evidence": ["E1"]}
    assert any("contains instructions" in problem for problem in check(answer, alert, []))


def test_live_answers_can_only_name_real_fields_and_steps():
    alert, technique = build_alert("1", load_cases()["sudo-typo-then-success"])
    playbook, _ = load_playbook(technique)
    answer = {**_output("1", "T1110.001-1"), "cited_fields": ["user.name"], "evidence": ["E2"]}
    invented = [
        answer | {"cited_fields": ["ParentImage"]},
        answer | {"steps": [{"action": "Look.", "playbook_step_id": "T9999-1"}]},
    ]
    live = Draft202012Validator(schema_for(alert, playbook))
    experiment = Draft202012Validator(schema_for(alert, live=False))
    assert live.is_valid(answer)
    assert [live.is_valid(a) for a in invented] == [False, False]
    assert [experiment.is_valid(a) for a in invented] == [True, True]  # errors to be counted


def test_verdict_on_a_high_alert_needs_a_fact_and_message_parts_can_be_cited():
    cases = load_cases()
    alert, _ = build_alert("1", cases["log-clear-in-planned-maintenance"])
    answer = {**_output("1", None), "assessment": FP}
    assert check({**answer, "evidence": ["F1"]}, alert, []) == []
    assert check({**answer, "evidence": ["E1"]}, alert, []) != []

    alert, _ = build_alert("1", cases["sudo-typo-then-success"])
    fields = ["TTY", "command", "severity"]
    answer |= {"evidence": ["E2"], "explanation": "A sudo password was mistyped."}
    assert check({**answer, "cited_fields": fields}, alert, []) == []
    assert check({**answer, "cited_fields": ["ParentImage"]}, alert, []) != []


def test_only_a_fact_about_the_acting_account_can_clear_an_alert():
    """Real alerts 9-11 (2026-12-28): a fact about another account excused guessing."""
    alert, _ = build_alert("1", load_cases()["sudo-guessing-by-a-new-account"])
    assert FP not in schema_for(alert)["properties"]["assessment"]["enum"]
    answer = {**_output("1", None), "assessment": FP, "cited_fields": [], "evidence": ["F1", "E1"]}
    assert "verdict: likely_harmless without evidence" in check(answer, alert, [])

    # Records stored before user.name was parsed name the account in the message only.
    del alert["event"]["user.name"]
    alert["organisation_facts"] = [{"ref": "F1", "text": "tempadm tests its password every day."}]
    assert FP in schema_for(alert)["properties"]["assessment"]["enum"]


def test_a_range_of_references_is_not_a_host_name():
    assert unsupported_names("Events E12-E19 show it.", {}) == []
    assert unsupported_names("It ran on WIN-LAB99.", {}) == ["WIN-LAB99"]


def test_facts_file(tmp_path):
    path = tmp_path / "facts.yml"
    assert load_facts(path) == []
    path.write_text("facts:\n  - Patch night is Tuesday.\n")
    assert load_facts(path) == [{"ref": "F1", "text": "Patch night is Tuesday."}]
    path.write_text("facts: Patch night\n")
    with pytest.raises(ValueError, match="list of sentences"):
        load_facts(path)
    path.write_text(FACTS_EXAMPLE.read_text())
    with pytest.raises(ValueError, match="example"):
        load_facts(path)


@pytest.mark.parametrize(
    ("message", "ran"),
    [
        ("art : TTY=pts/0 ; PWD=/tmp ; USER=root ; COMMAND=/usr/bin/id", True),
        (
            "art : 3 incorrect password attempts ; TTY=pts/0 ; USER=root ; COMMAND=/usr/bin/id",
            False,
        ),
        ("art : user NOT in sudoers ; TTY=pts/0 ; USER=root ; COMMAND=/usr/bin/id", False),
        ("pam_unix(sudo:session): session opened for user root(uid=0)", False),
    ],
)
def test_only_a_sudo_command_that_ran_is_marked(message, ran):
    assert bool(sudo_result({"program": "sudo", "message": message})) is ran
