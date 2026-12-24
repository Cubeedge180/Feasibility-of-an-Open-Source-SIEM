import pytest

from eval.check_triage_cases import build_alert, load_cases
from eval.score_verdict import load_labels, score
from triage.run import load_facts, user_content

TP, FP = "likely_true_positive", "likely_false_positive"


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


def test_facts_file(tmp_path):
    path = tmp_path / "facts.yml"
    assert load_facts(path) == []
    path.write_text("facts:\n  - Patch night is Tuesday.\n")
    assert load_facts(path) == [{"ref": "F1", "text": "Patch night is Tuesday."}]
    path.write_text("facts: Patch night\n")
    with pytest.raises(ValueError, match="list of sentences"):
        load_facts(path)
