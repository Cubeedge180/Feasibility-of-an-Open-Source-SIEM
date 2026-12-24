"""Count false alarms and missed attacks in the model's verdicts.

Usage: python -m eval.score_verdict <outputs.jsonl> <alerts.csv> <out.json> [--run 1]

<alerts.csv> is the file eval/score_triage.py reads, with the column `label` (attack or benign)
from the reference labels. The verdict is a field of the output, so no hand rating is needed.
Per condition:

- missed attack: an attack judged likely_false_positive (the dangerous error)
- false alarm:   a benign alert judged likely_true_positive
- undecided:     judged uncertain; counted apart, so "uncertain" everywhere cannot look like success
- no answer:     output that is not JSON or has no verdict
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

CORRECT = {"attack": "likely_true_positive", "benign": "likely_false_positive"}
WRONG = {"attack": "likely_false_positive", "benign": "likely_true_positive"}


def load_labels(path: Path) -> dict[str, str]:
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    labels: dict[str, str] = {}
    for row in rows:
        alert_id, label = row["alert_id"].strip(), (row.get("label") or "").strip()
        if label not in CORRECT:
            raise ValueError(f"{alert_id}: label must be attack or benign, not {label!r}")
        if alert_id in labels:
            raise ValueError(f"{alert_id} is listed twice in {path.name}")
        labels[alert_id] = label
    return labels


def score(records: list[dict], labels: dict[str, str], run: int) -> dict[str, dict]:
    counts: dict[str, Counter[tuple[str, str]]] = defaultdict(Counter)
    seen = set()
    for r in records:
        if r["run"] != run:
            continue
        key = (r["condition"], r["alert_id"])
        if key in seen:
            raise ValueError(f"alert {r['alert_id']} has two outputs for {r['condition']}")
        seen.add(key)
        if r["alert_id"] not in labels:
            raise ValueError(f"alert {r['alert_id']} has no label")
        label = labels[r["alert_id"]]
        verdict = (r["output"] or {}).get("assessment")
        outcome = (
            "correct"
            if verdict == CORRECT[label]
            else "wrong"
            if verdict == WRONG[label]
            else "undecided"
            if verdict == "uncertain"
            else "no_answer"
        )
        counts[r["condition"]][label, outcome] += 1
    return {condition: _summary(c) for condition, c in sorted(counts.items())}


def _summary(c: Counter[tuple[str, str]]) -> dict:
    result = {}
    for label, wrong_name in (("attack", "missed_attacks"), ("benign", "false_alarms")):
        n = sum(v for (row_label, _), v in c.items() if row_label == label)
        result[label] = {
            "n": n,
            "correct": c[label, "correct"],
            wrong_name: c[label, "wrong"],
            f"{wrong_name}_rate": c[label, "wrong"] / n if n else None,
            "undecided": c[label, "undecided"],
            "no_answer": c[label, "no_answer"],
        }
    return result


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("outputs", type=Path)
    parser.add_argument("alerts", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--run", type=int, default=1)
    args = parser.parse_args(argv)

    lines = args.outputs.read_text(encoding="utf-8").splitlines()
    records = [json.loads(line) for line in lines if line.strip()]
    result = score(records, load_labels(args.alerts), args.run)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for condition, r in result.items():
        a, b = r["attack"], r["benign"]
        print(
            f"{condition}: missed attacks {a['missed_attacks']}/{a['n']}, "
            f"false alarms {b['false_alarms']}/{b['n']}, "
            f"undecided {a['undecided'] + b['undecided']}/{a['n'] + b['n']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
