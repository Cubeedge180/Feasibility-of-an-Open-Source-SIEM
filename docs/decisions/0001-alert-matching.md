# 0001: Ground truth and alert matching for the attack runs

Status: accepted, 2026-12-10 (Lucian). Thesis decision log: D16. Issue #22.

## Context

F3 (detection) and F5 (MTTD) need every Atomic Red Team test tied to the alerts it caused,
in both SIEMs, by a rule fixed before any run (`docs/lab-build-guide.md` 6.3). Two facts
made the plain rule ambiguous:

- **Host names differ.** Wazuh names hosts by agent (`win`, `lin`); the prototype stores the
  host the log itself names (Windows `Computer`, the Kali hostname).
- **ATT&CK ids differ.** ATT&CK v19 revoked ids such as T1070.001 (now T1685.005). Our rules
  and the Atomic Red Team `master` atomics (checked 2026-12-10) use v19 ids; Wazuh 4.14's
  ruleset is expected to still tag the old ones.

## Decision

1. `lab/run_atomic.ps1` (PowerShell 7, win and Kali) runs a CSV of tests in file order. Per
   test: `start_utc`, run, `end_utc` from the script's own UTC clock, wait 5 min, `-Cleanup`,
   append one row to `ground-truth.csv`. The Atomic execution log is kept as a backup, minus
   its IP column.
2. `eval/match_alerts.py` reads exported files only: a `psql \copy` CSV of prototype alerts
   (time = `alerts.created_at`) or the Wazuh manager's `alerts.json` (time = `timestamp`).
3. An alert matches a test when all hold:
   - its host is the test's endpoint, directly or through `lab/hosts.csv`;
   - after mapping both sides through `eval/attack_v19_map.csv` (revoked id to replacement,
     built from ATT&CK 19.2, the version CI pins), one of its techniques equals the test's
     technique or that technique's parent;
   - `start_utc <= alert time <= start_utc + 15 min`.
4. An alert inside two tests' windows goes to the latest test that started before it.
5. Alerts with no technique never match. They are listed in `unmatched-alerts.csv` and named
   in the limitations, because many stock Wazuh rules carry no MITRE tag.
6. Clock offsets are recorded per run (`lab/check_clocks.md`), never subtracted.
7. Outputs per run: `matched.csv` (one row per test: alert count, first alert, MTTD seconds)
   and `unmatched-alerts.csv`.

## Amendment D17 (2026-12-10)

The W5 Wazuh checkpoint showed Wazuh 4.14 tagging the log clear with T1070, the parent of the
revoked T1070.001. Rule 3 now also accepts the parent of any old id that maps to the test's
technique (T1070 for a T1685.005 test), because that tag was correct in the ATT&CK version
Wazuh ships; rejecting it would measure taxonomy lag, not detection. Decided by Lucian before
any measured run.

## Amendment D19 (2026-12-14)

W6 kept both T1685 and its sub-technique T1685.005 on win. Under rule 3 a generic T1685 alert
(for example a Wazuh rule tagged T1562.001, mapped to T1685) would also count for a log-clear
test, giving one alert credit in two techniques. Rule 3's parent credit, including D17's parent
of an old id, now skips any parent that is itself a kept technique on the same endpoint
(`lab/attack-matrix.csv`): such alerts belong to that parent's own tests. Parents kept on the
other endpoint still count (T1055 is kept on win, so a Kali T1055 alert still counts for a
T1055.009 test). Decided by Lucian before any measured run.

## Alternatives considered

- 15 min gap so windows cannot overlap: no tie rule needed, but a 25-test pass takes ~6 h.
- Renaming the VMs to `win`/`lin` instead of an alias file: touches working agents.
- Exact technique ids only: our one rule (T1685.005) could never match a Wazuh T1070.001 tag.
- Matching untagged Wazuh alerts by hand: bends the pre-registered rule after seeing data.
- Reading timestamps from the Atomic log: it has one-second resolution and only a start time.

## Consequences

- Wazuh may score lower on F3 because of untagged rules; reported, not corrected.
- The tie rule can move an alert from an earlier test to a later one of the same technique
  on the same host; only repeated techniques within 15 min are affected.
- Raw Wazuh exports hold lab IPs: they stay in `lab-local/` (git-ignored in `eval/results/`).
