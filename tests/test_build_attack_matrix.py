import csv
import json

import pytest

from lab.build_attack_matrix import (
    SUDO_GUID,
    SUDO_SCRIPT,
    apply_results,
    lab_impossible,
    load_atomics,
    run_list,
    select,
    split,
)


def _t(name, guid, platforms=("windows",), executor="powershell", description=""):
    return {
        "name": name,
        "auto_generated_guid": guid,
        "description": description,
        "supported_platforms": list(platforms),
        "executor": {"name": executor},
    }


def _write_atomics(root, tests_by_technique):
    for tid, tests in tests_by_technique.items():
        d = root / tid
        d.mkdir()
        lines = [f"attack_technique: {tid}", "atomic_tests:"]
        for t in tests:
            lines += [
                f"- name: {t['name']}",
                f"  auto_generated_guid: {t['auto_generated_guid']}",
                f"  description: {t['description'] or 'x'}",
                f"  supported_platforms: [{', '.join(t['supported_platforms'])}]",
                f"  executor: {{name: {t['executor']['name']}}}",
            ]
        (d / f"{tid}.yaml").write_text("\n".join(lines) + "\n")
    return root


CTID = [  # tid, name, prevalence, cumulative (tie-break)
    {"tid": "T1059", "name": "Cmd", "prevalence_score": "1", "cumulative_score": "2.9"},
    {"tid": "T1047", "name": "WMI", "prevalence_score": "1", "cumulative_score": "2.1"},
    {"tid": "T1562", "name": "Impair", "prevalence_score": "0.5", "cumulative_score": "1.0"},
    {"tid": "T1082", "name": "SysInfo", "prevalence_score": "0.4", "cumulative_score": "0.9"},
]
V19 = {"T1562": "T1685"}


@pytest.mark.parametrize(
    "name, description, reason",
    [
        ("Brute force via LDAP", "against a domain controller", "needs a domain"),
        ("Kerbrute spray", "Active Directory users", "needs a domain"),
        ("Clear logs via VBA", "x", "needs Microsoft Office"),
        ("Inject", "RtlCopyMemory macro", None),
        ("List AWS S3 buckets", "x", "needs cloud"),
        ("Trusted sites zone", "c2 over office365", None),
        ("ESXi lockout", "x", "needs a second host"),
        ("Scheduled task Remote", "defaults to localhost", None),
        ("SUDO Brute Force - Redhat", "x", "wrong Linux distribution"),
        ("Password dump", "reads the password file", None),
        ("Clear-EventLog", "clears logs", None),
    ],
)
def test_lab_impossible_names_the_reason(name, description, reason):
    assert lab_impossible({"name": name, "description": description}) == reason


def test_manual_executor_is_lab_impossible():
    assert lab_impossible({"name": "x", "description": "", "executor": {"name": "manual"}}) == (
        "manual test"
    )


def test_picks_sub_technique_with_most_tests_and_caps_at_five(tmp_path):
    atomics = load_atomics(
        _write_atomics(
            tmp_path,
            {
                "T1059.001": [_t(f"ps{i}", f"g1-{i}") for i in range(7)],
                "T1059.003": [_t("cmd", "g3")],
                "T1047": [_t("wmi", "w1")],
            },
        )
    )
    rows = select(CTID, V19, atomics, {"win": 1, "lin": 0}, forced=[])
    assert {r["technique"] for r in rows} == {"T1059.001"}
    assert [r["test_guid"] for r in rows] == [f"g1-{i}" for i in range(5)]
    assert rows[0]["rank"] == 1
    assert rows[0]["ctid_parent"] == "T1059"


def test_filtered_tests_are_listed_but_do_not_use_a_slot(tmp_path):
    tests = [_t("LDAP spray", "bad", description="domain controller")]
    tests += [_t(f"ok{i}", f"ok{i}") for i in range(5)]
    atomics = load_atomics(_write_atomics(tmp_path, {"T1059.001": tests}))
    rows = select(CTID, V19, atomics, {"win": 1, "lin": 0}, forced=[])
    assert rows[0]["test_guid"] == "bad"
    assert rows[0]["drop_reason"] == "filter: needs a domain"
    assert [r["test_guid"] for r in rows if not r["drop_reason"]] == [f"ok{i}" for i in range(5)]


def test_ranking_uses_v19_ids_ties_and_separate_platform_lists(tmp_path):
    atomics = load_atomics(
        _write_atomics(
            tmp_path,
            {
                "T1059.004": [_t("bash", "b1", ("linux",))],
                "T1047": [_t("wmi", "w1")],
                "T1685.001": [_t("defender off", "d1"), _t("auditd off", "d2", ("linux",))],
                "T1082": [_t("uname", "u1", ("linux",))],
            },
        )
    )
    rows = select(CTID, V19, atomics, {"win": 2, "lin": 2}, forced=[])
    win = [(r["rank"], r["technique"]) for r in rows if r["endpoint"] == "win"]
    lin = [(r["rank"], r["technique"]) for r in rows if r["endpoint"] == "lin"]
    assert win == [(1, "T1047"), (2, "T1685.001")]  # T1059 has no win test here
    assert lin == [(1, "T1059.004"), (2, "T1685.001")]


def test_forced_techniques_are_added_on_top(tmp_path):
    atomics = load_atomics(
        _write_atomics(
            tmp_path,
            {
                "T1047": [_t("wmi", "w1")],
                "T1110.001": [
                    _t("SUDO Brute Force - Debian", "s1", ("linux",)),
                    _t("SUDO Brute Force - Redhat", "s2", ("linux",)),
                ],
            },
        )
    )
    rows = select(CTID, V19, atomics, {"win": 1, "lin": 0}, forced=[("T1110.001", "lin")])
    forced = [r for r in rows if r["forced"] == "yes"]
    assert [(r["test_guid"], r["drop_reason"]) for r in forced] == [
        ("s1", ""),
        ("s2", "filter: wrong Linux distribution"),
    ]
    assert forced[0]["rank"] == ""
    assert sum(r["forced"] == "no" for r in rows) == 1


def _row(technique, endpoint, rank, guid, forced="no", drop=""):
    return {
        "rank": rank,
        "technique": technique,
        "endpoint": endpoint,
        "test_guid": guid,
        "forced": forced,
        "drop_reason": drop,
    }


def _gt(guid, exit_code="0", cleanup="true"):
    return {"test_guid": guid, "exit_code": exit_code, "cleanup_ok": cleanup}


def test_apply_results_keeps_forced_then_top_ranked_rest_reserve():
    rows = [
        _row("F.001", "win", "", "f1", forced="yes"),
        _row("A", "win", 1, "a1"),
        _row("A", "win", 1, "a2"),
        _row("B", "win", 2, "b1"),
        _row("C", "win", 3, "c1"),
        _row("L", "lin", 1, "l1"),
        _row("L", "lin", 1, "lx", drop="filter: needs a domain"),
    ]
    results = [_gt("f1"), _gt("a1", exit_code="1"), _gt("a2"), _gt("b1", cleanup="false")]
    results += [_gt("c1"), _gt("l1")]
    out = {r["test_guid"]: r for r in apply_results(rows, results, {"win": 1, "lin": 1})}
    assert out["f1"]["technique_status"] == "kept"
    assert (out["a1"]["test_runs"], out["a1"]["drop_reason"]) == ("no", "exit code 1")
    assert (out["a2"]["test_runs"], out["a2"]["technique_status"]) == ("yes", "kept")
    assert out["b1"]["drop_reason"] == "cleanup failed"
    assert out["b1"]["technique_status"] == "dropped"
    assert out["c1"]["technique_status"] == "reserve"
    assert out["l1"]["technique_status"] == "kept"
    assert (out["lx"]["test_runs"], out["lx"]["drop_reason"]) == ("", "filter: needs a domain")


def test_apply_results_ranks_numerically_when_read_from_csv():
    rows = [_row("TEN", "win", "10", "t10"), _row("TWO", "win", "2", "t2")]
    out = apply_results(rows, [_gt("t10"), _gt("t2")], {"win": 1, "lin": 0})
    assert {r["technique"]: r["technique_status"] for r in out} == {"TWO": "kept", "TEN": "reserve"}


def test_apply_results_marks_tests_that_never_ran():
    rows = [_row("A", "win", 1, "a1"), _row("A", "win", 1, "a2")]
    out = apply_results(rows, [_gt("a1", exit_code="")], {"win": 1, "lin": 0})
    assert [r["drop_reason"] for r in out] == ["never ran", "not in results"]
    assert {r["technique_status"] for r in out} == {"dropped"}


def test_main_writes_matrix_and_run_list(tmp_path):
    from lab.build_attack_matrix import write_outputs

    rows = [
        {**_row("T1047", "win", 1, "w1"), "ctid_parent": "T1047", "test_name": "wmi"},
        {
            **_row("T1047", "win", 1, "w2", drop="filter: manual test"),
            "ctid_parent": "T1047",
            "test_name": "m",
        },
    ]
    matrix, runs = tmp_path / "m.csv", tmp_path / "r.csv"
    write_outputs(rows, matrix, runs)
    assert list(csv.DictReader(runs.open())) == [
        {"technique": "T1047", "test_guid": "w1", "endpoint": "win", "set": "runnability"}
    ]
    got = list(csv.DictReader(matrix.open()))
    assert got[0]["log_source"] == "sysmon,security"
    assert got[0]["playbook"] == "no"


def test_later_results_win_so_reruns_and_corrections_override():
    rows = [_row("A", "lin", 1, "a1")]
    results = [_gt("a1", exit_code="1"), _gt("a1"), _gt("a1", cleanup="false")]
    out = apply_results(rows, results, {"win": 0, "lin": 1})
    assert (out[0]["drop_reason"], out[0]["technique_status"]) == ("cleanup failed", "dropped")


def _kept(endpoint, technique, forced="no", status="kept"):
    return {
        "endpoint": endpoint,
        "technique": technique,
        "forced": forced,
        "technique_status": status,
    }


SPLIT_ROWS = (
    [_kept("win", f"T10{i}") for i in range(7)]
    + [_kept("win", "T1685.005", forced="yes")] * 2  # two test rows of one technique
    + [_kept("lin", f"T20{i}") for i in range(3)]
    + [_kept("lin", "T1110.001", forced="yes")]
    + [_kept("win", "T1999", status="reserve"), _kept("lin", "T2999", status="dropped")]
)


def _sets(rows):
    return {(r["endpoint"], r["technique"]): r["set"] for r in rows}


def test_split_halves_each_endpoint_with_forced_in_dev():
    sets = _sets(split([dict(r) for r in SPLIT_ROWS], seed="abc"))
    assert sets[("win", "T1685.005")] == sets[("lin", "T1110.001")] == "dev"
    for endpoint, half in (("win", 4), ("lin", 2)):
        mine = [s for (e, _), s in sets.items() if e == endpoint and s]
        assert mine.count("dev") == mine.count("held-out") == half
    assert sets[("win", "T1999")] == sets[("lin", "T2999")] == ""


def test_split_is_fixed_by_the_seed_not_by_row_order():
    a = _sets(split([dict(r) for r in SPLIT_ROWS], seed="abc"))
    b = _sets(split([dict(r) for r in reversed(SPLIT_ROWS)], seed="abc"))
    assert a == b
    others = [_sets(split([dict(r) for r in SPLIT_ROWS], seed=s)) for s in "defghij"]
    assert any(o != a for o in others)


def test_run_list_points_the_sudo_test_at_its_local_script():
    rows = [
        {
            "technique": "T1110.001",
            "test_guid": SUDO_GUID,
            "endpoint": "lin",
            "set": "dev",
            "test_runs": "yes",
        },
        {
            "technique": "T1055",
            "test_guid": "g",
            "endpoint": "win",
            "set": "dev",
            "test_runs": "yes",
        },
        {
            "technique": "T1055",
            "test_guid": "h",
            "endpoint": "win",
            "set": "dev",
            "test_runs": "no",
        },
    ]
    sudo, other = run_list(rows)
    assert json.loads(sudo["input_args"]) == {"remote_url": f"file://{SUDO_SCRIPT}"}
    assert other["input_args"] == ""
