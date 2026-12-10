"""Build eval/attack_v19_map.csv: revoked ATT&CK technique id -> the id that replaces it.

Atomic Red Team and Wazuh 4.14 still tag pre-v19 ids (e.g. T1070.001, now T1685.005), so
eval/match_alerts.py maps both sides through this table. Built from the same pinned ATT&CK
release CI validates rule tags against (ATTACK_VERSION in .github/workflows/ci.yml):

    curl -fLo /tmp/ea.json https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/enterprise-attack/enterprise-attack-19.2.json
    python -m eval.build_attack_map /tmp/ea.json eval/attack_v19_map.csv
"""

from __future__ import annotations

import csv
import json
import sys


def _attack_id(obj: dict) -> str | None:
    for ref in obj.get("external_references", []):
        if ref.get("source_name") == "mitre-attack":
            return ref.get("external_id")
    return None


def revoked_map(bundle: dict) -> dict[str, str]:
    objs = {o["id"]: o for o in bundle["objects"]}
    step = {}
    for r in bundle["objects"]:
        if r["type"] == "relationship" and r.get("relationship_type") == "revoked-by":
            src, dst = objs.get(r["source_ref"]), objs.get(r["target_ref"])
            if src and dst and src["type"] == "attack-pattern":
                step[_attack_id(src)] = _attack_id(dst)
    final = {}
    for old in step:  # follow chains: A revoked by B, B revoked by C -> A maps to C
        seen, new = {old}, step[old]
        while new in step and new not in seen:
            seen.add(new)
            new = step[new]
        final[old] = new
    return final


def main(src: str, dst: str) -> None:
    with open(src) as f:
        mapping = revoked_map(json.load(f))
    with open(dst, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["old_id", "v19_id"])
        w.writerows(sorted(mapping.items()))
    print(f"{len(mapping)} revoked techniques -> {dst}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
