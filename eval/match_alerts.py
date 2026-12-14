"""Join one SIEM's alerts to an attack run's ground truth (F3 detection, F5 MTTD).

Matching rule, fixed before the runs (lab-build-guide 6.3, ADR 0001): an alert counts for a
test if it is on the test's host, carries the test's technique or its parent, and its time is
within [start_utc, start_utc + 15 min]. Technique ids on both sides are first mapped to
ATT&CK v19 (eval/attack_v19_map.csv), because Atomic Red Team and Wazuh still use revoked ids;
the parent of a revoked id also counts (D17). The parent does not count when it is itself a
kept technique of the attack matrix on the same endpoint (D19: T1685 and T1685.005 are both
kept on win, so a T1685 alert belongs to the T1685 tests).
An alert inside two tests' windows goes to the latest test that started before it. Alerts
without a technique never match; they are listed in unmatched-alerts.csv.

    python -m eval.match_alerts eval/results/<run_id>/ground-truth.csv \
        --siem prototype eval/results/<run_id>/alerts-prototype.csv

Writes matched.csv (one row per test) and unmatched-alerts.csv next to ground-truth.csv.
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parent.parent
ATTACK_MAP = REPO / "eval" / "attack_v19_map.csv"
HOSTS = REPO / "lab" / "hosts.csv"
MATRIX = REPO / "lab" / "attack-matrix.csv"
WINDOW = timedelta(minutes=15)
MATCHED_COLUMNS = [
    "run_id",
    "technique",
    "test_guid",
    "endpoint",
    "set",
    "start_utc",
    "exit_code",
    "siem",
    "alerts",
    "first_alert_id",
    "first_alert_utc",
    "first_alert_rule",
    "mttd_s",
]


class Alert(NamedTuple):
    alert_id: str
    time: datetime
    host: str
    techniques: tuple[str, ...]
    rule: str


def _time(text: str) -> datetime:
    t = datetime.fromisoformat(text)
    if t.tzinfo is None:
        raise ValueError(f"timestamp without time zone: {text!r}")
    return t


def load_ground_truth(path: Path) -> list[dict]:
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["start_utc"] = _time(row["start_utc"])
    return rows


def load_prototype(path: Path) -> list[Alert]:
    """CSV from the psql \\copy in eval/README.md; technique_ids is a PostgreSQL array."""
    with open(path, newline="") as f:
        return [
            Alert(
                r["alert_id"],
                _time(r["created_at"]),
                r["host"],
                tuple(t for t in r["technique_ids"].strip("{}").split(",") if t),
                r["rule"],
            )
            for r in csv.DictReader(f)
        ]


def load_wazuh(path: Path) -> list[Alert]:
    """Wazuh manager's alerts.json: one JSON alert per line."""
    alerts = []
    with open(path) as f:
        for line in f:
            if not line.strip():
                continue
            a = json.loads(line)
            rule = a["rule"]
            alerts.append(
                Alert(
                    a["id"],
                    _time(a["timestamp"]),
                    a["agent"]["name"],
                    tuple(rule.get("mitre", {}).get("id", [])),
                    f"{rule['id']} {rule.get('description', '')}".strip(),
                )
            )
    return alerts


LOADERS = {"prototype": load_prototype, "wazuh": load_wazuh}


def load_attack_map(path: Path = ATTACK_MAP) -> dict[str, str]:
    with open(path, newline="") as f:
        return {r["old_id"]: r["v19_id"] for r in csv.DictReader(f)}


def load_host_aliases(path: Path = HOSTS) -> dict[str, str]:
    """SIEM host name (lower case) -> lab endpoint name (win, lin)."""
    with open(path, newline="") as f:
        return {r["host"].lower(): r["endpoint"] for r in csv.DictReader(f)}


def load_matrix_techniques(path: Path = MATRIX) -> set[tuple[str, str]]:
    """Kept (endpoint, technique) pairs of the attack matrix."""
    with open(path, newline="") as f:
        return {
            (r["endpoint"], r["technique"])
            for r in csv.DictReader(f)
            if r["technique_status"] == "kept"
        }


def _parent(technique: str) -> str:
    return technique.split(".")[0]


def _accepted(technique: str, attack_map: dict[str, str], own: set[str]) -> set[str]:
    """Ids (after mapping) an alert may carry to count for a test of v19 `technique`: the id,
    its parent, or the parent of an old id it replaced (D17: Wazuh tags T1070, the parent of
    the revoked T1070.001 that became T1685.005). Parents in `own`, the endpoint's kept matrix
    techniques, are left out (D19)."""
    old_parents = {_parent(old) for old, new in attack_map.items() if new == technique}
    parents = {_parent(technique)} | {attack_map.get(p, p) for p in old_parents}
    return {technique} | {p for p in parents if p not in own}


def match(
    tests: list[dict],
    alerts: list[Alert],
    attack_map: dict[str, str],
    aliases: dict[str, str],
    matrix: set[tuple[str, str]] = frozenset(),
) -> tuple[list[dict], list[Alert]]:
    by_start = sorted(tests, key=lambda t: t["start_utc"], reverse=True)
    hits: dict[int, list[Alert]] = {id(t): [] for t in tests}
    accepted = {
        id(t): _accepted(
            attack_map.get(t["technique"], t["technique"]),
            attack_map,
            {tech for endpoint, tech in matrix if endpoint == t["endpoint"]},
        )
        for t in tests
    }
    unmatched = []
    for alert in alerts:
        host = aliases.get(alert.host.lower(), alert.host)
        mapped = {attack_map.get(t, t) for t in alert.techniques}
        test = next(
            (
                t
                for t in by_start
                if t["endpoint"] == host
                and t["start_utc"] <= alert.time <= t["start_utc"] + WINDOW
                and mapped & accepted[id(t)]
            ),
            None,
        )
        if test is None:
            unmatched.append(alert)
        else:
            hits[id(test)].append(alert)

    rows = []
    for t in tests:
        found = sorted(hits[id(t)], key=lambda a: a.time)
        first = found[0] if found else None
        rows.append(
            {
                **{k: t[k] for k in ("run_id", "technique", "test_guid", "endpoint", "set")},
                "start_utc": t["start_utc"],
                "exit_code": t.get("exit_code", ""),
                "alerts": len(found),
                "first_alert_id": first.alert_id if first else "",
                "first_alert_utc": first.time if first else "",
                "first_alert_rule": first.rule if first else "",
                "mttd_s": (first.time - t["start_utc"]).total_seconds() if first else "",
            }
        )
    return rows, unmatched


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("ground_truth", type=Path)
    p.add_argument("--siem", choices=sorted(LOADERS), required=True)
    p.add_argument("alerts", type=Path)
    p.add_argument("--attack-map", type=Path, default=ATTACK_MAP)
    p.add_argument("--hosts", type=Path, default=HOSTS)
    p.add_argument("--matrix", type=Path, default=MATRIX)
    args = p.parse_args(argv)

    rows, unmatched = match(
        load_ground_truth(args.ground_truth),
        LOADERS[args.siem](args.alerts),
        load_attack_map(args.attack_map),
        load_host_aliases(args.hosts),
        load_matrix_techniques(args.matrix),
    )
    out = args.ground_truth.parent
    with open(out / "matched.csv", "w", newline="") as f:
        w = csv.DictWriter(f, MATCHED_COLUMNS)
        w.writeheader()
        w.writerows({**r, "siem": args.siem} for r in rows)
    with open(out / "unmatched-alerts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["alert_id", "time", "host", "techniques", "rule"])
        w.writerows([a.alert_id, a.time, a.host, " ".join(a.techniques), a.rule] for a in unmatched)
    detected = sum(1 for r in rows if r["alerts"])
    print(f"{detected}/{len(rows)} tests matched, {len(unmatched)} alerts unmatched -> {out}")


if __name__ == "__main__":
    main()
