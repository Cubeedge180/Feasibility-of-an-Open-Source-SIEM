import csv
import json
from datetime import UTC, datetime, timedelta

import pytest

from eval.match_alerts import (
    Alert,
    load_matrix_techniques,
    load_prototype,
    load_wazuh,
    main,
    match,
)

START = datetime(2027, 4, 10, 9, 0, tzinfo=UTC)
ATTACK_MAP = {"T1070.001": "T1685.005", "T1562.001": "T1685"}


def _test(technique="T1685.005", endpoint="win", start=START, guid="g1"):
    return {
        "run_id": "r1",
        "technique": technique,
        "test_guid": guid,
        "endpoint": endpoint,
        "set": "dev",
        "start_utc": start,
    }


def _alert(minutes=1.0, techniques=("T1685.005",), host="win", alert_id="a1"):
    return Alert(alert_id, START + timedelta(minutes=minutes), host, tuple(techniques), "rule")


def _match(tests, alerts, aliases=None):
    return match(tests, alerts, ATTACK_MAP, aliases or {})


def test_alert_in_window_gives_mttd():
    rows, unmatched = _match([_test()], [_alert(minutes=2)])
    assert rows[0]["alerts"] == 1
    assert rows[0]["first_alert_id"] == "a1"
    assert rows[0]["mttd_s"] == 120.0
    assert unmatched == []


@pytest.mark.parametrize("minutes, hit", [(-0.01, False), (0, True), (15, True), (15.01, False)])
def test_window_edges(minutes, hit):
    rows, unmatched = _match([_test()], [_alert(minutes=minutes)])
    assert rows[0]["alerts"] == (1 if hit else 0)
    assert len(unmatched) == (0 if hit else 1)


def test_parent_technique_matches_but_child_or_sibling_does_not():
    tests = [_test(technique="T1059.001")]
    assert _match(tests, [_alert(techniques=["T1059"])])[0][0]["alerts"] == 1
    assert _match(tests, [_alert(techniques=["T1059.003"])])[0][0]["alerts"] == 0
    parent_test = [_test(technique="T1059")]
    assert _match(parent_test, [_alert(techniques=["T1059.001"])])[0][0]["alerts"] == 0


def test_old_attack_ids_are_mapped_on_both_sides():
    # Atomic files the log clear under T1070.001, our rule tags T1685.005 (ATT&CK v19).
    rows, _ = _match([_test(technique="T1070.001")], [_alert(techniques=["T1685.005"])])
    assert rows[0]["alerts"] == 1
    # Wazuh tags the old id, the test uses the old id too.
    rows, _ = _match([_test(technique="T1070.001")], [_alert(techniques=["T1070.001"])])
    assert rows[0]["alerts"] == 1
    # Old sub-technique revoked by a v19 parent: T1562.001 -> T1685.
    rows, _ = _match([_test(technique="T1562.001")], [_alert(techniques=["T1685"])])
    assert rows[0]["alerts"] == 1


def test_host_must_match_endpoint_or_its_alias():
    tests = [_test(endpoint="win")]
    assert _match(tests, [_alert(host="lin")])[0][0]["alerts"] == 0
    rows, _ = _match(tests, [_alert(host="DESKTOP-LAB")], {"desktop-lab": "win"})
    assert rows[0]["alerts"] == 1


def test_overlapping_windows_go_to_latest_earlier_test():
    tests = [_test(guid="g1"), _test(guid="g2", start=START + timedelta(minutes=6))]
    alerts = [_alert(minutes=3, alert_id="early"), _alert(minutes=8, alert_id="late")]
    rows, _ = _match(tests, alerts)
    by_guid = {r["test_guid"]: r for r in rows}
    assert by_guid["g1"]["first_alert_id"] == "early"
    assert by_guid["g1"]["alerts"] == 1
    assert by_guid["g2"]["first_alert_id"] == "late"
    assert by_guid["g2"]["mttd_s"] == 120.0


def test_untagged_alert_never_matches():
    rows, unmatched = _match([_test()], [_alert(techniques=[])])
    assert rows[0]["alerts"] == 0
    assert unmatched[0].alert_id == "a1"


def test_first_alert_is_earliest_not_first_in_file():
    alerts = [_alert(minutes=5, alert_id="second"), _alert(minutes=1, alert_id="first")]
    rows, _ = _match([_test()], alerts)
    assert (rows[0]["alerts"], rows[0]["first_alert_id"]) == (2, "first")


def test_load_prototype_psql_csv(tmp_path):
    path = tmp_path / "alerts-prototype.csv"
    path.write_text(
        "alert_id,created_at,host,technique_ids,rule\n"
        "7,2027-04-10 09:01:00.5+00,DESKTOP-LAB,{T1685.005},Security log cleared\n"
        '8,2027-04-10 09:02:00+00,kali,"{T1059,T1059.004}",Shell\n'
        "9,2027-04-10 09:03:00+00,kali,{},No tag\n"
    )
    alerts = load_prototype(path)
    assert alerts[0] == Alert(
        "7",
        START + timedelta(minutes=1, seconds=0.5),
        "DESKTOP-LAB",
        ("T1685.005",),
        "Security log cleared",
    )
    assert alerts[1].techniques == ("T1059", "T1059.004")
    assert alerts[2].techniques == ()


def test_load_wazuh_alerts_json(tmp_path):
    path = tmp_path / "alerts.json"
    lines = [
        {
            "timestamp": "2027-04-10T09:01:00.000+0000",
            "id": "1712739660.123",
            "agent": {"id": "001", "name": "win"},
            "rule": {"id": "63103", "description": "Log cleared", "mitre": {"id": ["T1070.001"]}},
        },
        {
            "timestamp": "2027-04-10T09:02:00.000+0000",
            "id": "1712739720.456",
            "agent": {"id": "000", "name": "wazuh.manager"},
            "rule": {"id": "502", "description": "Wazuh server started"},
        },
    ]
    path.write_text("\n".join(json.dumps(x) for x in lines) + "\n\n")
    alerts = load_wazuh(path)
    assert alerts[0] == Alert(
        "1712739660.123", START + timedelta(minutes=1), "win", ("T1070.001",), "63103 Log cleared"
    )
    assert alerts[1].techniques == ()


def test_main_writes_matched_and_unmatched(tmp_path):
    gt = tmp_path / "ground-truth.csv"
    gt.write_text(
        "run_id,technique,test_guid,endpoint,set,start_utc,end_utc,exit_code,cleanup_ok\n"
        "r1,T1070.001,g1,win,dev,2027-04-10T09:00:00.000Z,2027-04-10T09:00:05.000Z,0,true\n"
    )
    wazuh = tmp_path / "alerts.json"
    wazuh.write_text(
        json.dumps(
            {
                "timestamp": "2027-04-10T09:00:30.000+0000",
                "id": "x1",
                "agent": {"name": "win"},
                "rule": {
                    "id": "63103",
                    "description": "Log cleared",
                    "mitre": {"id": ["T1070.001"]},
                },
            }
        )
        + "\n"
        + json.dumps(
            {
                "timestamp": "2027-04-10T09:00:40.000+0000",
                "id": "x2",
                "agent": {"name": "win"},
                "rule": {"id": "60106", "description": "Logon"},
            }
        )
        + "\n"
    )
    main([str(gt), "--siem", "wazuh", str(wazuh)])
    with open(tmp_path / "matched.csv", newline="") as f:
        matched = list(csv.DictReader(f))
    assert matched[0]["siem"] == "wazuh"
    assert matched[0]["exit_code"] == "0"  # a test that failed to run stays visible
    assert matched[0]["first_alert_id"] == "x1"
    assert matched[0]["mttd_s"] == "30.0"
    with open(tmp_path / "unmatched-alerts.csv", newline="") as f:
        assert [r["alert_id"] for r in csv.DictReader(f)] == ["x2"]


def test_parent_of_the_old_id_matches():
    # Wazuh 4.14 tags the log clear with T1070, parent of the revoked T1070.001 (now T1685.005).
    rows, _ = _match([_test(technique="T1685.005")], [_alert(techniques=["T1070"])])
    assert rows[0]["alerts"] == 1
    # A parent of some other old id does not count.
    rows, _ = _match([_test(technique="T1685.005")], [_alert(techniques=["T1562"])])
    assert rows[0]["alerts"] == 0


def test_parent_that_is_its_own_matrix_technique_does_not_match_the_child():
    # D19: T1685 and T1685.005 are both kept; a T1685 alert belongs to the T1685 tests only.
    tests = [_test(technique="T1685.005")]
    rows, unmatched = match(
        tests, [_alert(techniques=["T1685"])], ATTACK_MAP, {}, {("win", "T1685")}
    )
    assert rows[0]["alerts"] == 0
    assert len(unmatched) == 1
    # D17 still holds: Wazuh's T1070 is not a matrix technique.
    rows, _ = match(tests, [_alert(techniques=["T1070"])], ATTACK_MAP, {}, {("win", "T1685")})
    assert rows[0]["alerts"] == 1
    # The parent test itself still matches its own id.
    rows, _ = match(
        [_test(technique="T1685")],
        [_alert(techniques=["T1685"])],
        ATTACK_MAP,
        {},
        {("win", "T1685")},
    )
    assert rows[0]["alerts"] == 1


def test_load_matrix_techniques_reads_kept_only(tmp_path):
    path = tmp_path / "attack-matrix.csv"
    path.write_text(
        "endpoint,technique,technique_status\n"
        "win,T1685,kept\nwin,T1685,kept\nwin,T1685.005,kept\nlin,T1090.001,dropped\n"
        "lin,T1105,reserve\n"
    )
    assert load_matrix_techniques(path) == {("win", "T1685"), ("win", "T1685.005")}


def test_parent_kept_only_on_another_endpoint_still_matches():
    # T1055 is kept on win, T1055.009 on lin: a Kali T1055 alert still counts for T1055.009.
    rows, _ = match(
        [_test(technique="T1055.009", endpoint="lin")],
        [_alert(techniques=["T1055"], host="lin")],
        ATTACK_MAP,
        {},
        {("win", "T1055"), ("lin", "T1055.009")},
    )
    assert rows[0]["alerts"] == 1
