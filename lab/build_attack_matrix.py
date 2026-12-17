"""Build the W6 attack matrix (lab/attack-matrix.csv) by a fixed rule, so the author does not
pick the techniques (research-design section 3, decision-log D18).

Rule:
1. Rank ATT&CK parent techniques by MITRE CTID Top ATT&CK Techniques prevalence_score
   (lab/data/ctid-prevalence.csv, pinned commit), ties by CTID cumulative_score. Old ids are
   mapped to ATT&CK v19 with eval/attack_v19_map.csv.
2. Per endpoint (win, lin) separately: for each parent in that order, take the sub-technique
   (or the parent itself) with the most Atomic tests for that platform at the pinned atomics
   commit (ties: lowest id); skip parents with none. Top 16 win, top 9 lin.
3. Per technique the first 5 tests in Atomic order that are not lab-impossible (manual, needs
   a domain, Office, cloud, a second host, or another Linux distribution). Filtered tests before
   the 5th are listed with the reason.
4. Forced extras on top: T1685.005 (win) and T1110.001 (lin), which already have a rule or
   playbook.

After the runnability check (`keep`): a test runs when exit_code is 0 and cleanup_ok is true;
a technique runs when at least one of its tests runs. Kept: the runnable forced techniques plus
the top 7 win and top 3 lin runnable ones by rank; other runnable ones are reserve.

Split (`split`, W7, D19): per endpoint, half the kept techniques go to `dev` and half to
`held-out`. Forced techniques are always dev (rules or playbooks were already written for them);
the other dev slots are drawn at random with SPLIT_SEED, the hash of the commit that fixed the
kept list, so the seed was set before anyone could see a draw. It also writes the run list
lab/atomic/attack-run.csv: every kept test that ran in W6, with its set.

    python -m lab.build_attack_matrix select ~/AtomicRedTeam/atomics
    python -m lab.build_attack_matrix keep results/w6-run-win/ground-truth.csv \
        results/w6-run-lin/ground-truth.csv
    python -m lab.build_attack_matrix split
"""

from __future__ import annotations

import csv
import json
import random
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CTID_CSV = ROOT / "lab/data/ctid-prevalence.csv"
V19_CSV = ROOT / "eval/attack_v19_map.csv"
MATRIX_CSV = ROOT / "lab/attack-matrix.csv"
RUNS_CSV = ROOT / "lab/atomic/w6-runnability.csv"
ATTACK_RUN_CSV = ROOT / "lab/atomic/attack-run.csv"
PLAYBOOKS = ROOT / "playbooks"

PER_ENDPOINT = {"win": 16, "lin": 9}
KEEP = {"win": 7, "lin": 3}
FORCED = [("T1685.005", "win"), ("T1110.001", "lin")]
VARIANTS = 5
SPLIT_SEED = "4a65b57fd2c239de351061b3f588c842db5f3084"  # W6 checkpoint commit
PLATFORM = {"win": "windows", "lin": "linux"}
# Passes run offline from `ready`. "SUDO Brute Force - Debian" curls its script from GitHub at
# run time, so offline it guesses nothing and still exits 0 (friction 8.1). Point it at the copy
# from the pinned atomics folder; it runs as user `art`, so not under /root.
SUDO_GUID = "ba1bf0b6-f32b-4db0-b7cc-d78cacc76700"
SUDO_SCRIPT = "/usr/local/share/atomic/sudo_bruteforce.sh"
INPUT_ARGS = {SUDO_GUID: json.dumps({"remote_url": f"file://{SUDO_SCRIPT}"})}
LOG_SOURCE = {"win": "sysmon,security", "lin": "auditd"}

# Lab-impossible in a two-VM lab (Windows 11 Home, no domain, no Office; Kali = Debian).
# Most patterns look at the test name only: descriptions mention Office, "macro" or cloud in
# passing, and many "remote" tests default to localhost, so those stay in and may fail later.
# (reason, pattern, also search the description). First hit wins.
IMPOSSIBLE = [
    (
        "needs a domain",
        re.compile(r"active directory|domain controller|domain[- ]joined|kerberos|\bldap\b", re.I),
        True,
    ),
    ("needs a domain", re.compile(r"\bAD\b"), False),  # case-sensitive: "AD", not "ad"
    (
        "needs Microsoft Office",
        re.compile(r"\b(microsoft office|word|excel|outlook|powerpoint|vba|macro)\b", re.I),
        False,
    ),
    (
        "needs cloud",
        re.compile(
            r"\b(aws|azure|gcp|google cloud|office ?365|o365|entra|kubernetes|kubectl)\b", re.I
        ),
        False,
    ),
    ("needs a second host", re.compile(r"\besxi\b", re.I), False),
    (
        "wrong Linux distribution",
        re.compile(r"freebsd|red ?hat|centos|rhel|fedora|macos", re.I),
        False,
    ),
]
MATRIX_FIELDS = [
    "endpoint",
    "rank",
    "ctid_parent",
    "technique",
    "forced",
    "test_number",
    "test_guid",
    "test_name",
    "log_source",
    "playbook",
    "test_runs",
    "technique_status",
    "drop_reason",
    "set",
]


def lab_impossible(test: dict) -> str | None:
    if test.get("executor", {}).get("name") == "manual":
        return "manual test"
    name, description = test.get("name", ""), test.get("description", "")
    for reason, pattern, in_description in IMPOSSIBLE:
        if pattern.search(name) or (in_description and pattern.search(description)):
            return reason
    return None


def load_atomics(atomics_dir: Path) -> dict[str, list[dict]]:
    """technique id -> its Atomic tests in file order."""
    out = {}
    for f in sorted(Path(atomics_dir).glob("T*/T*.yaml")):
        doc = yaml.safe_load(f.read_text(encoding="utf-8"))
        out[doc["attack_technique"]] = doc.get("atomic_tests") or []
    return out


def _on(tests: list[dict], endpoint: str) -> list[tuple[int, dict]]:
    return [
        (i, t)
        for i, t in enumerate(tests, 1)
        if PLATFORM[endpoint] in t.get("supported_platforms", [])
    ]


def _rows(technique, parent, endpoint, rank, forced, tests):
    rows, ok = [], 0
    for number, t in tests:
        if ok == VARIANTS:
            break
        reason = lab_impossible(t)
        ok += reason is None
        rows.append(
            {
                "endpoint": endpoint,
                "rank": rank,
                "ctid_parent": parent,
                "technique": technique,
                "forced": "yes" if forced else "no",
                "test_number": number,
                "test_guid": t["auto_generated_guid"],
                "test_name": t["name"],
                "drop_reason": f"filter: {reason}" if reason else "",
            }
        )
    return rows


def select(ctid, v19, atomics, per_endpoint=PER_ENDPOINT, forced=FORCED) -> list[dict]:
    order = sorted(
        ctid, key=lambda r: (-float(r["prevalence_score"]), -float(r["cumulative_score"]), r["tid"])
    )
    rows = []
    for endpoint, n in per_endpoint.items():
        seen, rank = set(), 0
        for r in order:
            if rank == n:
                break
            parent = v19.get(r["tid"], r["tid"]).split(".")[0]
            if parent in seen:
                continue
            seen.add(parent)
            usable = {
                tid: [t for t in _on(tests, endpoint) if not lab_impossible(t[1])]
                for tid, tests in atomics.items()
                if tid.split(".")[0] == parent
            }
            usable = {tid: tests for tid, tests in usable.items() if tests}
            if not usable:
                continue
            best = max(sorted(usable), key=lambda tid: len(usable[tid]))
            rank += 1
            rows += _rows(best, r["tid"], endpoint, rank, False, _on(atomics[best], endpoint))
    for technique, endpoint in forced:
        rows += _rows(technique, "", endpoint, "", True, _on(atomics[technique], endpoint))
    return rows


def apply_results(rows: list[dict], results: list[dict], keep=KEEP) -> list[dict]:
    by_guid = {r["test_guid"]: r for r in results}
    runs = {}  # (endpoint, technique) -> any test ran
    for row in rows:
        row["test_runs"] = ""
        if row["drop_reason"].startswith("filter:"):
            continue
        res = by_guid.get(row["test_guid"])
        if res is None:
            row["drop_reason"] = "not in results"
        elif res["exit_code"] == "":
            row["drop_reason"] = "never ran"
        elif res["exit_code"] != "0":
            row["drop_reason"] = f"exit code {res['exit_code']}"
        elif res["cleanup_ok"] != "true":
            row["drop_reason"] = "cleanup failed"
        else:
            row["drop_reason"] = ""
        row["test_runs"] = "no" if row["drop_reason"] else "yes"
        key = (row["endpoint"], row["technique"])
        runs[key] = runs.get(key, False) or row["test_runs"] == "yes"

    status, taken = {}, dict.fromkeys(keep, 0)
    ranked = sorted(
        {(r["forced"] != "yes", int(r["rank"] or 0), r["endpoint"], r["technique"]) for r in rows}
    )
    for not_forced, _, endpoint, technique in ranked:
        key = (endpoint, technique)
        if not runs.get(key):
            status[key] = "dropped"
        elif not not_forced:
            status[key] = "kept"
        elif taken[endpoint] < keep[endpoint]:
            status[key] = "kept"
            taken[endpoint] += 1
        else:
            status[key] = "reserve"
    for row in rows:
        row["technique_status"] = status[(row["endpoint"], row["technique"])]
    return rows


def split(rows: list[dict], seed: str = SPLIT_SEED) -> list[dict]:
    rng = random.Random(seed)
    sets = {}  # (endpoint, technique) -> dev / held-out
    for endpoint in sorted(PLATFORM):
        kept = {
            (r["technique"], r["forced"] == "yes")
            for r in rows
            if r["endpoint"] == endpoint and r["technique_status"] == "kept"
        }
        forced = sorted(t for t, f in kept if f)
        others = sorted(t for t, f in kept if not f)
        dev = set(forced) | set(rng.sample(others, len(kept) // 2 - len(forced)))
        for t in forced + others:
            sets[(endpoint, t)] = "dev" if t in dev else "held-out"
    for r in rows:
        r["set"] = sets.get((r["endpoint"], r["technique"]), "")
    return rows


def run_list(rows: list[dict]) -> list[dict]:
    """Tests of the split that ran in W6, with any -InputArgs they need offline."""
    runnable = [r for r in rows if r["set"] and r["test_runs"] == "yes"]
    return [{**r, "input_args": INPUT_ARGS.get(r["test_guid"], "")} for r in runnable]


def _read(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _write(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def write_outputs(rows: list[dict], matrix: Path = MATRIX_CSV, runs: Path = RUNS_CSV) -> None:
    for r in rows:
        r["log_source"] = LOG_SOURCE[r["endpoint"]]
        r["playbook"] = "yes" if (PLAYBOOKS / f"{r['technique']}.yml").exists() else "no"
        r.setdefault("test_runs", "")
        r.setdefault("technique_status", "")
    _write(matrix, MATRIX_FIELDS, rows)
    todo = [{**r, "set": "runnability"} for r in rows if not r["drop_reason"]]
    _write(runs, ["technique", "test_guid", "endpoint", "set"], todo)


def main(argv: list[str]) -> None:
    if len(argv) == 2 and argv[0] == "select":
        v19 = {r["old_id"]: r["v19_id"] for r in _read(V19_CSV)}
        rows = select(_read(CTID_CSV), v19, load_atomics(Path(argv[1]).expanduser()))
        write_outputs(rows)
    elif len(argv) >= 2 and argv[0] == "keep":
        results = [r for p in argv[1:] for r in _read(Path(p))]
        rows = apply_results(_read(MATRIX_CSV), results)
        _write(MATRIX_CSV, MATRIX_FIELDS, rows)
    elif argv == ["split"]:
        rows = split(_read(MATRIX_CSV))
        _write(MATRIX_CSV, MATRIX_FIELDS, rows)
        _write(
            ATTACK_RUN_CSV,
            ["technique", "test_guid", "endpoint", "set", "input_args"],
            run_list(rows),
        )
    else:
        sys.exit(__doc__)
    rows = _read(MATRIX_CSV)
    techniques = {(r["endpoint"], r["technique"], r["technique_status"]) for r in rows}
    print(f"{len(rows)} tests, {len(techniques)} techniques -> {MATRIX_CSV.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1:])
