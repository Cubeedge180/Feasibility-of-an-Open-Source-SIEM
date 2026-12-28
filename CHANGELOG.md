# Changelog

What changed in this repository, newest first, one entry per pull request. Each pull request also
carries GitHub labels (`area: lab`, `area: thesis`, `area: detection`, `area: triage`,
`area: infra`, `area: security`, `documentation`) so changes can be filtered on GitHub.

No measured results exist yet; entries describe code, documents and lab setup only.

## Unreleased (open pull requests)

- **Missed attacks in the first live run** (this PR, D25): three real password-guessing alerts were
  judged harmless because the model cited a fact about another account. Only a fact that names the
  acting account counts now, and unedited example facts are refused.
- **Triage for real use** (this PR, D24): the model sees related events from the same host and
  organisation facts; "likely harmless" needs evidence and only lowers the priority; names
  and addresses in the explanation are checked; repeated sudo failures form one alert (migration
  0007, view `alert_queue`); `python -m triage.watch` triages new alerts;
  `eval/score_verdict.py` counts missed attacks and false alarms; `eval/check_triage_cases.py`
  tests the judgement of the real model on made-up alerts. `qwen3:8b` passed 13 of 14; it still
  judges three mistyped passwords by a real user as an attack.
- **First real triage run** (this PR, D23): one log-clear alert triaged by `qwen3:8b` on the Mac in
  all four conditions (`eval/results/w10-triage-one/`); plain step numbers no longer count as
  invented playbook steps when no playbook was given; friction rows 10.1-10.2.
- **Week 10 triage of a stored alert** (this PR, D22): `python -m triage.run` triages one alert
  from the database in conditions C1-C4 and saves each output to `outputs.jsonl` and
  `triage_outputs`; first prompt `triage/prompts/triage_v1.txt`; context size fixed and recorded;
  PostgreSQL published on localhost only; the T1110.001 playbook covers remote and local guessing.
- **Remaining fixes from the 2026-11-23 audit** (this PR): migration 0006 ties an approval to a
  playbook for the alert's own technique and drops the unused `detect.watermarks`; the ingest
  service applies missing migrations at start (`db/migrate.py`), so existing lab databases get
  new files; a no-playbook output that cites a step for its proposed action is flagged; normalised
  text keeps empty, null and list fields as raw JSON does; the ingest base image is pinned by
  digest; unread `OLLAMA_MODEL`/`OLLAMA_SEED` removed from `.env.example`; the condition and
  rating-column lists are defined once; two playbook step-id rules gained tests.
- **Week 3 agent, normalisers and inline detection** (this PR, D11): `agent/` has Fluent Bit 5.1.3
  configs and one-command installers for Windows (Security + Sysmon) and Kali (auditd + auth.log,
  installs rsyslog), with an on-disk buffer and token auth. `normalize/` parses event XML, auditd
  and auth.log into events with native Sigma field names. `POST /v1/events` stores each event with
  its raw record, runs the Sigma rules inline and writes alerts in the same transaction;
  unparseable records go to the new `ingest_rejects` table (migration 0005). CI runs the ingest
  tests against PostgreSQL. Windows agent: one input per channel and a restart-on-1102 task,
  because Fluent Bit stalls after the Security log is cleared (D12).
- **Knowledge graph and clustered scoring** (#13): `graphify-out/` holds a graphify knowledge graph
  of code and docs, kept current by a Stop hook (`.claude/hooks/graphify-stale.sh`).
  `score_triage` takes a required `alerts.csv` (one technique per alert) and repeats every test on
  per-technique means with a technique-clustered bootstrap CI; `claim_supported` is the clustered
  verdict (research design 4.5). Claim record and decision log link to the design and the code.
- **Evidence-check fixes from the 2026-11-23 audit** (this PR): blinded outputs no longer show
  `playbook_step_id` (it revealed C2/C4 to the rater); `score_triage` refuses key outputs with no
  rating; Sigma `|re|i`, `|re|m`, `|re|s` flags are honoured; triage records store input text,
  input SHA-256 and latency; `run_info()` refuses uncommitted code unless `allow_dirty=True`.
- **Project overview and changelog** (this PR): `docs/project/` with goal, approach, timeline and
  an index of all documents; snapshots of the project brief and thesis plan; literature search
  notes; this changelog; a "What's new" section in the README.
- **Lab plan, week 1-2 lab setup and secret guards** (#9): week-by-week lab plan
  (`docs/lab-phase-plan.md`), decisions D8-D10 (SIEM on Docker Desktop, one SIEM per pass, native
  Ollama with triage replay), pinned Sysmon and auditd configs with an arm64 audit-rule converter,
  lab time server (`lab/ntp/`), gitleaks config, pre-commit hook and CI secret scan.
- **Thesis structure model** (#8): ASE rules, chapter outline and mapping of chapters to code.

## 2026-11-04

- **PostgreSQL schema and storage design** (#7): `db/migrations/`,
  `docs/design/postgresql-storage.md`.
- **Lab build guide for an Apple-silicon Mac** (#6): `docs/lab-build-guide.md`.
- **Reproducible triage calls** (#5): Ollama image pinned by digest; triage calls send
  temperature 0 and a fixed seed and record model digest, prompt hash and commit.

## 2026-10-21

- **Claim record, decision log and defendability review** (#4): `docs/thesis/claim-record.md`,
  `decision-log.md`, `defendability-review.md`; seven review fixes adopted (D7).

## 2026-10-14

- **Thesis title set, SME focus dropped** (#3): decisions D2 and D3.
- **Research design, playbooks and triage experiment tooling** (#2):
  `docs/thesis/research-design.md`, `playbooks/` with schema, alert-to-text normaliser, blinding
  and scoring scripts.

## 2026-10-04

- **Repository scaffold** (#1): layout, first Sigma rule (`win_security_log_cleared`) with tests,
  rule linting, CI.
