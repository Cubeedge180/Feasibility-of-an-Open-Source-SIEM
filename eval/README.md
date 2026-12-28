# eval/

Test harness, metrics and thesis analysis. Raw outputs of every run go in
`results/`, with the command, date and commit hash, so every number in the
thesis can be rebuilt.

Triage experiment (RQ2 in [docs/thesis/research-design.md](../docs/thesis/research-design.md)):

```sh
python -m eval.blind outputs.jsonl eval/results/<run>/    # hide conditions, make rating sheet
# rate eval/results/<run>/ratings.csv by hand, without opening key.csv
python -m eval.score_triage eval/results/<run>/key.csv eval/results/<run>/ratings.csv \
    eval/triage_set/alerts.csv eval/results/<run>/scores.json
```

`alerts.csv` (columns `alert_id,technique`) gives each alert its one ATT&CK
technique, from the reference labels. The scores report each test per alert
and technique-clustered; `claim_supported` is the clustered verdict.

False alarms and missed attacks come from the model's own verdict, so they need no hand rating:

```sh
python -m eval.score_verdict eval/results/<run>/outputs.jsonl eval/triage_set/alerts.csv \
    eval/results/<run>/verdict.json
```

It needs a third column in `alerts.csv`, `label` (`attack` or `benign`). "Uncertain" is counted
apart from right and wrong.

`python -m eval.check_triage_cases` runs made-up alerts through the real model while the prompt is
being improved. Its results are not thesis data.

- `triage_set/`: the labelled alert set and reference labels (to come).
Attack runs (F3, F5): `python -m eval.match_alerts <run>/ground-truth.csv --siem prototype|wazuh <alerts file>`
writes `matched.csv` (MTTD per test) and `unmatched-alerts.csv`; rule in
[ADR 0001](../docs/decisions/0001-alert-matching.md), steps in [lab/atomic/README.md](../lab/atomic/README.md).
`attack_v19_map.csv` maps revoked ATT&CK ids to v19 (`python -m eval.build_attack_map`).

- Feasibility scorecard (RQ1) and the remaining metrics (MTTA, FP rate): to come.
