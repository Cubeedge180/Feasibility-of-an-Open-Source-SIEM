# Setup friction log

Every setup problem met while building the lab and the two SIEMs, week by week:
what went wrong, why, how it was fixed and roughly how long it cost. It is
evidence for two parts of the thesis:

- **F1 install effort** (RQ1): problems a new operator would also meet when
  installing the prototype or Wazuh. Tagged `F1 prototype` or `F1 Wazuh`.
- **Limitations**: problems that come from this lab (Apple-silicon Mac, UTM,
  Windows 11 on Arm, Kali) rather than from either SIEM. Tagged `Lab` and
  reported in the limitations chapter, not counted against F1. Some carry an
  F-number too where they bias a measurement (for example F5 MTTD).

Weeks follow `docs/lab-phase-plan.md`. Lab IP addresses and credentials never
appear here (project security rule); placeholders only.

## How to read the columns

- **Status**: `Confirmed` = recorded at the time (project thread messages with
  timestamps, commits, decision log). `Reconstructed` = taken from later
  working notes only; Lucian should confirm or correct it.
- **Time lost**: wall-clock span from the first report of the problem to the
  confirmed fix, read from message timestamps. It is a lower bound of the real
  effort and excludes waiting time while Lucian was away. `n/r` = not recorded.

## How to add an entry (every week from now on)

Add a row as soon as something blocks you for more than a few minutes, even if
the fix is not known yet; fill in cause and fix later. Keep the symptom in your
own words, the exact error message if there was one, and the date.

## Week 0 (Nov 3-4): Docker on the Mac

| # | Date | Symptom | Cause | Fix | Time lost | Criterion | Status |
|---|------|---------|-------|-----|-----------|-----------|--------|
| 0.1 | 11-04 | Unclear whether there was room for Docker Desktop plus VMs: tools saw about 33 GB free, macOS Settings showed about 100 GB. | macOS counts "purgeable" space (data it frees on demand) as available; `df` does not. | Treated purgeable space as available; kept a weekly free-space check because VM disks can grow faster than macOS frees space. | ~15 min | Lab | Confirmed |
| 0.2 | 11-04 | First runtime choice (Colima) replaced by Docker Desktop. | Colima was picked to save disk; Lucian preferred the official runtime once disk was not the constraint. | Installed Docker Desktop 4.98.0 with Homebrew. | ~10 min | Lab | Confirmed |
| 0.3 | 11-04 | `brew install --cask docker-desktop` stopped half-way. | The cask needs the user's sudo password. | Lucian ran the command himself. | n/r | F1 prototype, F1 Wazuh (both need Docker) | Confirmed |
| 0.4 | 11-04 | `docker version` printed `failed to connect to the docker API at unix:///var/run/docker.sock`. | Docker Desktop installed but never started; the engine only runs while the app is open. | `open -a Docker`, accept the licence, wait for the engine. | ~5 min | F1 prototype, F1 Wazuh | Confirmed |
| 0.5 | 11-04 | Docker Desktop used all 12 CPUs by default. | Default resource settings. | Capped at 4 CPU / 8 GB in Settings, Resources (D8, F2 test condition). | 0 | F2 (test condition) | Confirmed |

## Week 1 (Nov 4-8): VMs and network

| # | Date | Symptom | Cause | Fix | Time lost | Criterion | Status |
|---|------|---------|-------|-----|-----------|-----------|--------|
| 1.1 | 11-04 | UTM 4.7.4 did not offer what the plan needed for `clean-os` snapshots. | Snapshot support needed a newer UTM. | Upgraded UTM to 5.0.8. | n/r | Lab | Reconstructed |
| 1.2 | 11-04 | The plan first called for a separate Ubuntu server VM; Lucian uses Kali, and a server VM costs about 60 GB. | Lab design choice. | SIEMs run in Docker Desktop on the Mac, one at a time (D8, D9); Kali stays an endpoint. | ~1.5 h of discussion | Lab (D8 shapes F2 and F6) | Confirmed |
| 1.3 | 11-04 | Both VMs were set to 4 CPU / 8 GB; Windows + Kali + Docker + Ollama + macOS came to about 34 GB on a 24 GB Mac. | VM defaults chosen at creation. | Shrunk to Windows 4 GB / 2 CPU and Kali 2 GB / 2 CPU for snapshots and measured runs. | ~10 min | Lab (swap would distort F2, F5) | Confirmed |
| 1.4 | 11-04 | Mac address given for the lab was the Wi-Fi address (en0), not the UTM one. | The Mac has two addresses: the home network one and UTM's `bridge100`. | Use the `bridge100` address for everything in the lab; ingest binds only there so home-network devices cannot reach it. | ~5 min | F1 prototype (operator must pick the right interface) | Confirmed |
| 1.5 | 11-04 | The UTM bridge address on the Mac only exists while a VM runs; `docker compose up` cannot bind to it otherwise. | UTM creates `bridge100` when the first VM starts. | Start a VM before `docker compose up` (written in `lab/check_clocks.md` and the W3 steps). Hit again in W3 (3.2). | n/r | Lab | Confirmed |
| 1.6 | 11-04 | VM addresses can change after a reboot. | UTM shared network hands out addresses by DHCP. | Record addresses at the start of each run in the local VM record (or set fixed ones before measured runs). | 0 | Lab | Confirmed |
| 1.7 | 11-04 | Windows VM is the Home edition. | Windows 11 Home 26H2 was installed. | No Group Policy editor, so audit policy is set with `auditpol`; Atomic tests that need Pro features are dropped in W6 with "Home edition" as the reason. | 0 so far | Limitations | Confirmed |
| 1.8 | 11-04 | First `/health` check was done in the Mac's browser, not from the VMs. | Ambiguous check step. | Re-checked from both VMs with `Invoke-WebRequest` / `curl`. | n/r | Lab | Confirmed |

## Week 2 (Nov 9-15): endpoint telemetry and clocks

| # | Date | Symptom | Cause | Fix | Time lost | Criterion | Status |
|---|------|---------|-------|-----|-----------|-----------|--------|
| 2.1 | 11-10 | x64 `Sysmon64.exe` installs on Windows 11 on Arm, but its driver is blocked. | x64 emulation covers user-mode code only; drivers must be native Arm64. | Use `Sysmon64a.exe` (Arm64 build). Known in advance from the lab guide, so no time lost. | 0 | Lab, F1 Wazuh (both SIEMs rely on Sysmon) | Confirmed |
| 2.2 | 11-10 | `augenrules --load` on Kali: many `Syscall name unknown: open/chmod/mkdir/...` errors; 184 rules loaded, file-permission, delete and timestomp monitoring missing. | The pinned Neo23x0 rules were written for x86_64; arm64 has no legacy syscalls, so each rule mixing old and new names was rejected whole. | `lab/arm64_audit_rules.py` drops only the missing syscall names; `audit.rules.arm64` loads with 0 errors and 205 rules. | ~5 min | Lab, F1 Wazuh (same rules feed both) | Confirmed |
| 2.3 | 11-10 | Fetching the arm64 rules from the Mac returned `curl: (22) ... 404`. | The temporary file server on the Mac was started from the wrong folder. | Restarted it in the repo folder; hash checked. | ~1 min | Lab | Confirmed |
| 2.4 | 11-10 | Docker refused to start the time server: `Cannot bind privileged port 123`. | Docker Desktop blocks privileged ports on external interfaces by default; Windows `w32tm` only uses port 123. | Docker Desktop Settings, Advanced, "Allow privileged port forwarding to external machines", Apply & restart. | ~8 min | Lab (clock sync for F5) | Confirmed |
| 2.5 | 11-10 | Windows: `w32tm /config` failed ("service has not been started", `0x80070426`); resync timed out with `0x800705B4`. | The Windows Time service is stopped by default; and the time server was not yet up. | `Start-Service w32time` before `/config`; added to `lab/check_clocks.md`. Offset afterwards +0.146 s. | (within 2.4) | Lab | Confirmed |
| 2.6 | 11-10 | Kali: `chronyc tracking` said "Not synchronised". | Kali does not start network services on install, so chrony was not running; the time server was also not up yet. | `systemctl enable --now chrony` with the lab server; offset 0.00001 s. | (within 2.4) | Lab | Confirmed |
| 2.7 | 11-10 | Windows VM clock showed US Pacific time. | VM time zone left at install default. | No effect on data (Sysmon logs UTC); optionally set Bucharest time. | 0 | Lab | Confirmed |

## Week 3 (Nov 16-23): prototype agent and first alert

| # | Date | Symptom | Cause | Fix | Time lost | Criterion | Status |
|---|------|---------|-------|-----|-----------|-----------|--------|
| 3.1 | 11-23 | Vector (first shipper candidate) has no Windows Arm64 build. | Vendor ships no Arm64 Windows binary. | Chose Fluent Bit 5.1.3, which has an official Windows Arm64 build with a published SHA-256 (D11). | 0 (design time) | F1 prototype, Lab | Reconstructed |
| 3.2 | 11-23 | Kali had no `/var/log/auth.log`. | Recent Kali logs authentication to the systemd journal only. | Installer adds rsyslog so both SIEMs read the same file (D11). | 0 (design time) | F1 prototype, F1 Wazuh | Reconstructed |
| 3.3 | 11-23 | Existing W1 PostgreSQL volume did not get the new `ingest_rejects` table. | PostgreSQL runs init migrations only on an empty volume. | Applied migration 0005 by hand. Fixed for good in PR #15: ingest now applies missing migrations at start (`db/migrate.py`). | ~2 min | F1 prototype (upgrade path) | Confirmed |
| 3.4 | 11-23 | Pasted setup block failed in zsh: `tail` tried to open the comment words as files; `<mac-ip>` placeholder pasted literally. | zsh does not treat pasted `# ...` as comments; placeholder not replaced. | Ran the lines one by one with the real address. Install steps no longer mix comments into command lines. | ~2 min | F1 prototype (docs quality) | Confirmed |
| 3.5 | 11-23 | Ingest stopped right after start. | `.env` had no `INGEST_TOKEN`; ingest refuses to run without one (by design). | Generated a token with `openssl rand -hex 24` and added it. | (within 3.6) | F1 prototype | Confirmed |
| 3.6 | 11-23 | `docker compose up` still failed after adding the token; Docker printed the token inside the error. | The token was pasted onto the `INGEST_BIND=` line, replacing the lab address; no `INGEST_TOKEN=` line existed. | Rewrote `.env` as two correct lines, old file backed up. | ~16 min (3.4-3.6 together) | F1 prototype (manual `.env` editing is error-prone) | Confirmed |
| 3.7 | 11-23 | After `wevtutil cl Security`, no alert; Windows sent nothing from either channel. | Fluent Bit 5.1.3 `winevtlog` (one input, both channels, one bookmark) stalls after the Security log is cleared until the service restarts. | Restart proved it (alert 1 arrived 1 min 59 s late). D12: one input per channel and a SYSTEM task that restarts Fluent Bit on event 1102. Re-test: alert 2 after 11 s, Sysmon kept flowing. | ~21 min to diagnose and fix, plus a ~1.5 h pause before the re-test was checked | F5 MTTD for log clearing, F1 prototype (extra install step), Limitations | Confirmed |
| 3.8 | 11-23 | Two Windows logon events arrived 1.5-3 min late around the reinstall. | Probably the reinstall catching up. | Open: watch for agent lag in the longer W4 run. | n/r | F5 MTTD | Confirmed (open) |

## Repo and tooling (cross-week)

| # | Date | Symptom | Cause | Fix | Time lost | Criterion | Status |
|---|------|---------|-------|-----|-----------|-----------|--------|
| R.1 | 11-23 | Ponytail audit of the whole repo found 16 issues (evidence checks, migrations, pinning). | Code grew fast across weeks 1-3. | 5 evidence fixes in PR #11, the rest in PR #15 (merged 12-08). | n/r | Limitations (threats to validity, fixed before runs) | Confirmed |
| R.2 | 12-10 | Stale local branches on the Mac after the `claude/` remote branches were deleted. | Deleting remote branches does not delete local ones. | `git fetch --prune` and delete the local branches. | n/r | none (repo housekeeping) | Reconstructed |

## Week 4 (planned Nov 23-29, run from Dec 9): Wazuh baseline (open)

To be filled by the Wazuh run. Two problems are already known from writing
`lab/wazuh/README.md`; add whether they actually bit, and everything else met.

| # | Date | Symptom | Cause | Fix | Time lost | Criterion | Status |
|---|------|---------|-------|-----|-----------|-----------|--------|
| 4.1 | | Wazuh Windows agent 4.14.11 has no Arm64 MSI. | Vendor ships x86/x64 only. | Install the x64 MSI; it runs under emulation. Go/no-go: a raw Sysmon event reaches `archives.json`. | | F1 Wazuh, Limitations | Known in advance, not yet hit |
| 4.2 | | `vm.max_map_count` inside Docker Desktop resets to the default after a Docker Desktop restart; the Wazuh indexer needs 262144. | Docker Desktop's VM is rebuilt on restart and keeps no sysctl; Wazuh docs do not cover Docker Desktop. | Set it again with a privileged `alpine` container after every restart (guide section 2). | | F1 Wazuh | Known in advance, not yet hit |
