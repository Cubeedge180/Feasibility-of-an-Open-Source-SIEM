# w9-pilot-proto-2 (W9 pilot, prototype; not a thesis result)

- Date: 2026-12-18, start_utc 2026-12-18T14:25:08Z. Commit: main after PR #29 (rule `lin_sudo_password_guessing`).
- Snapshots: win `ready` (2026-12-15), lin `ready` (retaken 2026-12-17, friction 8.4/8.5).
- Tests: dev tests of T1685.005 (win, 3) and T1110.001 (lin, 1), 5 min gap.
- Clock offsets: win +0.09 s (w32tm stripchart vs Mac lab NTP), lin +0.00004 s (chronyc) (measured 2026-12-18 18:30Z, after the Wazuh pass the same day; not before this pass).
- Earlier attempt `w9-pilot-proto` (2026-12-17) failed: ingest never started, Kali agent stuck (friction 8.3, 8.4); its VM files were lost with the revert.

Result: 3/4 matched. T1685.005-1 missed as expected (clears only System, no rule). MTTD: T1685.005-2 12.0 s,
T1685.005-4 21.8 s, T1110.001 3.0 s (3 alerts, one per wrong guess). One event and one alert per 1102 record:
friction 5.10 (duplicate alert) not reproduced. Unmatched alerts 9-11: event_time 2026-12-17 16:25, the failed
attempt's sudo guesses, still unread in auth.log in Kali `ready` and shipped at agent start (friction 8.6).
