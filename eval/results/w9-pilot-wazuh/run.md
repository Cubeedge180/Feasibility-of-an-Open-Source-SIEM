# w9-pilot-wazuh (W9 pilot, Wazuh 4.14.11; not a thesis result)

- Date: 2026-12-18, start_utc 2026-12-18T17:56:24Z (both agents Active in the dashboard).
- Snapshots: win `ready` (2026-12-15), lin `ready` (retaken 2026-12-18 after emptying the 40 GB syslog, friction 8.5).
- Tests: same as w9-pilot-proto-2: dev tests of T1685.005 (win, 3) and T1110.001 (lin, 1), 5 min gap.
- Clock offsets: win +0.09 s (w32tm stripchart vs Mac lab NTP), lin +0.00004 s (chronyc).
- Alerts export: `~/Documents/Licenta/lab-local/w9-pilot-wazuh-alerts.json` (holds lab IPs, not committed).

Result: 4/4 matched. MTTD and alerts in each test's window:

| Test | Wazuh MTTD | Wazuh alerts | First Wazuh rule | Prototype MTTD (w9-pilot-proto-2) |
|---|---|---|---|---|
| T1685.005-1 Clear Logs (System only) | 1.1 s | 1 | 63104 A Windows log file was cleared | missed |
| T1685.005-2 Clear-EventLog (incl. Security) | 1.1 s | 8 | 63104 | 12.0 s |
| T1685.005-4 BlackCat-style clear | 0.3 s | 454 | 63104 | 21.8 s |
| T1110.001 sudo brute force (Debian) | 6.4 s | 6 | 5557 unix_chkpwd: Password check failed | 3.0 s |

Notes:
- Wazuh rule 63104 fires on any Windows log clear (event 104), so it catches test 1, which the
  prototype rule (Security 1102 only) misses by design.
- Test 4 produced 454 Wazuh alerts in its 15 min window (the BlackCat command clears every log;
  each clear raises its own alert). The prototype raised 1.
- unmatched-alerts.csv holds every alert in alerts.json since the Wazuh install, not only this
  pass. Checked: no lab IPs in it (`grep -c 192.168` = 0).

Unmatched alerts from start_utc on (noise during the pass; top 10 by rule, about 1,190 in all):
1,125 x 92032 Suspicious Windows cmd shell execution (mostly the Atomic runner itself), 18 x 81101
Attached USB Storage (UTM virtual devices), 12 x 61102 Windows System error, 10 x 1007 File system
full (all at 17:57, right after agent start: old disk-full messages from before the syslog fix,
shipped once, like friction 8.6 for the prototype), 5 x 61634 and 5 x 61618 Sysmon suspicious process (taskhost, svchost), 5 x 5501 and 4 x 5502
PAM session, 4 x 92052 cmd started by abnormal process, 4 x 60608. The prototype raised 0 unmatched
alerts in its pass (only the 3 stale replays, friction 8.6). Input for RQ1 noise (F4).
