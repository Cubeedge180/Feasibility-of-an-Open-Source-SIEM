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

## Week 4 (planned Nov 23-29, run Dec 9): Wazuh baseline, result GO

Run 2026-12-09, 22:42-23:16 UTC (about 35 min end to end, server and both
agents). Go/no-go: **GO**, the first raw Sysmon event from `win` reached
`archives.json` at 23:09:33 UTC. Times below come from the project thread.

| # | Date | Symptom | Cause | Fix | Time lost | Criterion | Status |
|---|------|---------|-------|-----|-----------|-----------|--------|
| 4.1 | 12-09 | Wazuh Windows agent 4.14.11 has no Arm64 MSI. | Vendor ships x86/x64 only. | Installed the x64 MSI; it runs under emulation, enrols, and ships Sysmon (IDs 1 and 11 seen in `archives.json`) and Security 4625 (alert 60122). | 0 | F1 Wazuh, Limitations | Confirmed (hit, works) |
| 4.2 | 12-09 | `vm.max_map_count` must be 262144 for the indexer and resets with Docker Desktop. | Docker Desktop's VM keeps no sysctl. | Set with a privileged `alpine` container before `docker compose up`; indexer came up green. Not observed failing, because it was set first. | 0 | F1 Wazuh | Confirmed (prevented) |
| 4.3 | 12-09 | Kali agent installed but would not start: `wazuh-control start` exit 1, `ERROR: (1226): Error reading XML file 'etc/ossec.conf'`. | The guide's `<MAC_LAB_IP>` placeholder was pasted literally into `WAZUH_MANAGER`; the `<` `>` broke the XML. Same class of problem as 3.4. | Replaced the address in `ossec.conf`, restarted; agent Active. Guide now derives the Mac address from the VM's default gateway. | ~3 min | F1 Wazuh (docs quality) | Confirmed |
| 4.4 | 12-09 | Right after start the Kali agent logged `Target 'agent' message queue is full (1024). Log lines may be lost.`; the manager raised alert 203 (level 9) "Agent event queue is full. Events may be lost", then 205 back to normal. | Burst from the busy `audit.log` (205 auditd rules) at agent start, default queue size. | Not fixed; stock `wazuh-default` kept. Watch for it in the 24 h benign run and the F2 load test. | 0 | F2, F4 (possible event loss in Wazuh), Limitations | Confirmed (open) |
| 4.5 | 12-09 | Turning archives on as the guide said (edit `config/wazuh_cluster/wazuh_manager.conf`, `docker compose restart wazuh.manager`) changed nothing: live `ossec.conf` still had `logall_json` no. | wazuh-docker copies the mounted config into the `/var/ossec/etc` volume only on first start. | Edited `/var/ossec/etc/ossec.conf` inside the container and ran `wazuh-control restart`; guide section 7 corrected. | ~2 min | F1 Wazuh (config changes after install) | Confirmed |
| 4.6 | 12-09 | Pinning the agent on Kali: `apt-get update` failed with `Could not open lock file ... Permission denied`. | Run from a user shell; `sudo` only covered the `sed` before `&&`. | `sudo apt-get update`. | ~1 min | none (operator slip) | Confirmed |

Not a problem, recorded for honesty: the first wrong-password `sudo` test on
Kali looked like it made no alert, because Claude checked the manager before the
attempt was logged. The alerts were there (5401, 5503, 5557); the retest with
three wrong passwords gave 5404 (level 10).

## Week 5 (planned Nov 30 - Dec 6, run from Dec 10): Atomic install and first matched run

| # | Date | Symptom | Cause | Fix | Time lost | Criterion | Status |
|---|------|---------|-------|-----|-----------|-----------|--------|
| 5.1 | 12-10 | Planned checkpoint test T1070.001 no longer exists in Atomic Red Team `master`. | Atomic moved its tests to ATT&CK v19 ids (now T1685.005); test 1 there clears only the System log, which no rule watches. | Checkpoint uses T1685.005 test 2 (clears Security, event 1102). Wazuh ids mapped via `eval/attack_v19_map.csv` (ADR 0001). | 0 (found before the run) | Lab, F3 (id mapping) | Confirmed |
| 5.2 | 12-10 | Windows: `IEX (IWR .../install-atomicsfolder.ps1)` failed with `This script contains malicious content and has been blocked by your antivirus software` (ScriptContainedMaliciousContent); `Invoke-AtomicTest` then found no `C:\AtomicRedTeam\atomics`. | Defender's AMSI scan flags Atomic's installer script; the guide did not plan for Defender before W6. | Skip the installer: Defender exclusion for `C:\AtomicRedTeam` only, download the atomics zip at the pinned SHA with `IWR`, extract `atomics/`. Guide `lab/atomic/README.md` fixed. | n/r (reported 12:19 local; Lucian to confirm) | F1-like setup effort for the attack tooling, Lab | Confirmed (fix worked 12-10) |
| 5.3 | 12-10 | `Install-AtomicsFolder -Branch <atomics-sha>` failed: `The '<' operator is reserved for future use`. | The guide's placeholder was pasted literally (same class as 3.4 and 4.3). | Paste the real SHA; guide now sets it once in `$sha`. | ~1 min | F1-like (docs quality) | Confirmed |
| 5.4 | 12-10 | Kali: `Install-Module: command not found`, `zsh: no such file or directory: atomics-sha`. | PowerShell commands pasted into zsh; the guide only said "(`sudo pwsh`)" in a heading instead of a separate first command. | Run `sudo pwsh` first, then the PowerShell block; guide now shows it as its own step. | n/r (Lucian to confirm) | F1-like (docs quality) | Confirmed |
| 5.5 | 12-10 | Kali: `sudo pwsh` gave `pwsh: command not found`. | PowerShell 7 was planned in W2 (lab-phase-plan) but never installed; nothing used it until W5. | Installed PowerShell 7.6.3 from Microsoft's linux-arm64 archive into `/opt/microsoft/powershell/7`; guide step added. | n/r | F1-like (attack tooling), Lab | Confirmed (fix worked 12-10) |
| 5.6 | 12-10 | Kali: `Install-AtomicsFolder` failed with `Central Directory corrupt`. | A 48-character value (not a commit) was used as the SHA, so GitHub returned an error page instead of a zip. The guide said to copy the SHA from a web page, which invites the wrong string. | Get the SHA with `(IRM https://api.github.com/repos/redcanaryco/atomic-red-team/commits/master).sha` and use the same one on both VMs; guide changed. | n/r | F1-like (docs quality) | Confirmed |
| 5.7 | 12-10 | Mac: `zsh: no such file or directory: your` when stopping Wazuh before pass A. | Claude's step said `cd <your wazuh-docker>/single-node`; the placeholder was pasted literally (same class as 3.4, 4.3, 5.3). | `docker compose -p single-node down` stops Wazuh without its folder path. | ~1 min | F1-like (docs quality) | Confirmed |
| 5.8 | 12-10 | Pass A ran (exit 0, Security log cleared) but the prototype stack was down: `service "postgres" is not running`. | The Mac step `docker compose up -d` did not run after the Wazuh stop (step 3 was a multi-line paste that broke at the placeholder line, 5.7). | Run `w5-checkpoint-proto` kept and labelled failed (no SIEM up); stack started and pass repeated as `w5-checkpoint-proto-2`. Lesson: check `docker compose ps` before every pass (run order step 2). | ~10 min | Lab (run procedure) | Confirmed |
| 5.9 | 12-10 | Prototype ingest in a restart loop (`Restarting (3)`): `OSError: [Errno 5] Input/output error` reading a rule file from the `./rules` bind mount at start; no agent events stored since 11-23 on either host. | The repo lives in `~/Documents`, which syncs to iCloud with storage optimisation: `ls -lO` showed the rule file as `compressed,dataless` (evicted to iCloud). Docker Desktop's file share cannot trigger the download, so the read fails with EIO. | `cat` the files on the Mac to download them, `docker compose up -d --force-recreate ingest`; Finder "Keep Downloaded" on the Licenta folder so it cannot recur. | n/r (silent since at least 11-23) | F1 prototype (install location breaks the stack silently), Limitations | Confirmed |
| 5.10 | 12-10 | Every Security log clear raised two prototype alerts for one 1102 (alerts 3/4 0.13 s apart, 5/6 16 s apart). The failed run's event arrived 28 min late from the agent's disk buffer once ingest was back. | Probably the agent re-sends the 1102 record after the D12 restart task (bookmark not yet saved); not yet confirmed. Late arrival is the 500 MB disk buffer working as designed. | None yet: duplicates do not change F3 (first alert counts, MTTD 22.8 s for `w5-checkpoint-proto-2`), but they add F4 noise. Check event ids in `events` before the benign run. | 0 | F4 (duplicate alerts), F5 (buffered events give late alerts) | Open |
| 5.11 | 12-10 | Lab time server `lab-ntp-ntp-1` in a restart loop: `Fatal error : Another chronyd may already be running (pid=1)`. | After a container restart (e.g. Docker Desktop restart) the old pid file is still in the container; chronyd is pid 1 again and takes it for a running copy. Time sync for the endpoints was down for an unknown time. | Recreate the container (`--force-recreate`); `lab/ntp/Dockerfile` now deletes the stale pid file before start. | n/r | Lab (clock offsets, F5 validity) | Confirmed |
| 5.12 | 12-10 | Wazuh pass `w5-checkpoint-wazuh-2`: matcher 0/1 although Wazuh alerted 1.8 s after start (63103 "The audit log was cleared" plus seven 63104, one per cleared log). | Wazuh 4.14 tags these rules T1070 (parent of the revoked T1070.001); in ATT&CK v19 the sub-technique moved to T1685.005, whose parent is T1685, so the strict v19 parent rule rejects the tag. | D17 (Lucian, 12-10): the parent of a revoked id counts; matcher changed and tested. Wazuh pass then matches 1/1, MTTD 1.8 s. | 0 | F3 Wazuh (taxonomy version lag), Limitations | Confirmed |
| 5.13 | 12-10 | Wazuh fires rule 92217 "Executable dropped in Windows root folder" (T1570) every few seconds on `win`, before, during and after the test (hundreds in 15 min). | Stock Sysmon-based rule matching normal file activity in the Windows folder on this VM (source process not yet checked). | None (wazuh-default stays stock); counts toward Wazuh F4 noise; candidate for the 1 h tuning (W19). | 0 | F4 Wazuh (noise) | Open |

## Week 6 (planned Dec 7-13, run from Dec 11): attack matrix and runnability check

| # | Date | Symptom | Cause | Fix | Time lost | Criterion | Status |
|---|------|---------|-------|-----|-----------|-----------|--------|
| 6.1 | 12-11 | Every Windows Atomic test for T1110.001 (password guessing) needs an Active Directory domain controller, Kerbrute against a domain, or an ESXi host. | The lab has no domain (Windows 11 Home cannot join one). | T1110.001 runs on Kali instead ("SUDO Brute Force - Debian", the only usable test, repeated for the 5 variants). | 0 (found before the run) | Lab, Limitations (no domain-based attacks tested) | Confirmed |
| 6.2 | 12-11 | Kali: `Install-AtomicsFolder: The term 'Install-AtomicsFolder' is not recognized` when adding the payloads. | The W6 step omitted loading Atomic's installer script (`IEX (IWR .../install-atomicsfolder.ps1)`), which defines the function; it is not part of the Invoke-AtomicRedTeam module. | Load the installer script first, then `Install-AtomicsFolder -Branch <sha> -Force`; `lab/atomic/README.md` section 5 fixed. | n/r | Lab (attack tooling setup) | Confirmed (fix sent 12-11) |
| 6.3 | 12-11 | Windows: `Import-Module invoke-atomicredteam` failed: `powershell-yaml.psm1 cannot be loaded because running scripts is disabled on this system`. | Windows 11 default execution policy blocks module scripts; W5's `Set-ExecutionPolicy -Scope Process Bypass` only lasted for that PowerShell window, and the W6 steps did not repeat it. | Run `Set-ExecutionPolicy -Scope Process Bypass -Force` in each new window; start `run_atomic.ps1` via `powershell -ExecutionPolicy Bypass -File`. README section 5 fixed. | n/r | Lab (attack tooling setup) | Confirmed (fix sent 12-11) |
| 6.4 | 12-11 | Kali run `w6-run-lin`: after T1574.006-1 every process printed `Loaded Atomic Red Team Library successfully!`; its cleanup showed `sudo: account validation failure`, yet `cleanup_ok` was recorded as true. | The test writes `/etc/ld.so.preload`; its cleanup removes it with `sudo`, which failed, and `Invoke-AtomicTest -Cleanup` does not surface a failing cleanup command. The preload library then stayed in every later process. | Hand correction with evidence in `lab/atomic/w6-corrections.csv` (cleanup failed, test dropped); Kali reverted to `pre-w6` and the 17 later tests re-run (`w6-run-lin-b`). | ~30 min run repeated | Lab, Limitations (wrapper cannot see cleanup failures) | Confirmed |
| 6.5 | 12-11 | Windows restarted for an update after the W6 prerequisites, before the run started. | An update was already pending in the `pre-w6` state; it installed and restarted on its own. | Revert to `pre-w6` (so the check runs on the same OS build as the later `ready` snapshot), pause Windows Update first thing after boot, redo setup and prerequisites, then run. Pause updates before W7's `ready` snapshot too. | ~20 min (prerequisites repeated) | Lab (unattended runs on Windows 11 Home) | Confirmed |
| 6.6 | 12-11 | Windows run `w6-run-win` stalled for 25+ min at T1105-9 (BITSAdmin download) with the internet off; it hung again in the re-run. | BITS keeps retrying a transfer with no network; Atomic's 120 s timeout does not stop bitsadmin. | Ctrl+C, `Remove-BitsTransfer`, test recorded as dropped ("hang") in `lab/atomic/w6-corrections.csv`; remaining 10 tests run as `w6-run-win-c`. A list of remaining tests is built on the VM from `ground-truth.csv`, so no internet is needed (`ipconfig /renew` did not restore it). | ~35 min | Lab, Limitations (download techniques cannot be tested offline) | Confirmed |

## Week 7 (planned Dec 14-20): dev / held-out split, `ready` snapshots

| # | Date | Symptom | Cause | Fix | Time lost | Criterion | Status |
|---|------|---------|-------|-----|-----------|-----------|--------|
| 7.1 | 12-12 | Windows VM ran out of disk space. | Not recorded; likely Atomic prerequisites, Windows updates and W6 runs filling the VM disk. | Resized in UTM: +10 GB disk, and 4 CPU (was 2). C: could not be extended into the new space (12-14), so Lucian created volume D: (19.9 GB) and lab files go there; C: 8.63 GB free of 48.9 GB after cleanup. Atomic stays on C:. | n/r | Lab (endpoint sizing; Mac CPU budget now 10 of 12) | Confirmed (screenshot 12-14) |
| 7.2 | 12-15 | Windows `w32tm /stripchart` to the time server failed with `0x80072743` (network unreachable). | The command (and `NTP_BIND`) used an address of another Mac interface, not the Mac's address on the UTM shared network. Removing the default route was not the cause: the lab subnet route stays. | Use the Mac's shared-network address (from `ifconfig` on the Mac, same /24 as the VMs) for `NTP_BIND`, `w32tm` and chrony. Docker Desktop also had to be started first. | ~10 min | Lab (time sync) | Confirmed |
| 7.3 | 12-15 | Kali: `No space left on device`; `/var/log/syslog` was 39 GB of a 59 GB disk, and `audit.log` rotated every minute. | Firefox left open on Kali produced ~15,000 audit events in minutes; syslog growth most likely came from the agents (Fluent Bit / Wazuh) retrying while the SIEMs were down for days. Exact source not seen (file truncated first). | `truncate` syslog, close Firefox, agents stopped (Manual in `ready`); syslog capped with logrotate `maxsize 200M` and an hourly `logrotate.timer`. 37 GB free after. | ~10 min | Lab, F4 (endpoint log volume), Limitations | Confirmed (cause likely) |
| 7.4 | 12-15 | Kali prerequisite for T1055.009-5 failed: `.../atomics/T1055.009/src: No such file or directory`; after reinstalling, every prerequisite failed with `Unable to find the specified file`. | Reverting to `pre-w6` removed the Atomic payloads added in W6. `Install-AtomicsFolder -Force` then deleted the folder pwsh was started in; child processes inherit that deleted working directory. | Re-install payloads at the pinned SHA, exit and start a fresh `sudo pwsh` from `/root/lab`, re-run `-GetPrereqs`. | ~10 min | Lab (attack tooling) | Confirmed |

## Week 8 (planned Dec 21-27): buffer, W9 preparation

| # | Date | Symptom | Cause | Fix | Time lost | Criterion | Status |
|---|------|---------|-------|-----|-----------|-----------|--------|
| 8.1 | 12-17 | Found while preparing W9, before any measured run: "SUDO Brute Force - Debian" (T1110.001, the only Kali test for it) would guess no password in an offline pass yet exit 0, so the ground truth would record an attack that never happened. W6 run `w6-run-lin-b` recorded exit 0 for it; whether it guessed anything then is not known. | The test runs `curl -s <GitHub URL> \| bash` at run time; with the internet off curl fails silently and `bash` gets an empty script. T1059.004 "Command-Line Interface" also pipes a GitHub script to `bash`; offline only its command line is logged. | `input_args` column in `lab/atomic/attack-run.csv` points the test at a local copy of the script from the pinned atomics folder; `run_atomic.ps1` passes it as `-InputArgs` (D21). Kali `ready` retaken with that copy (`lab/atomic/README.md` section 7). T1059.004-1 left as is: limitation. | 0 (found in review) | Lab, F3 (ground-truth validity), Limitations (download techniques offline) | Confirmed (from the test's YAML) |

| 8.2 | 12-17 | Kali `ready` update: the check for the local sudo script printed nothing; `/usr/local/share/atomic/` did not exist. | The `install` line of the pasted block did not run (lost in the paste); the source file was present. | Ran the line on its own; checks passed; `ready` taken. | ~5 min | Lab (operator steps) | Confirmed |
| 8.3 | 12-17 | First W9 pilot pass `w9-pilot-proto`: no events reached the prototype (newest from 12-10); `docker compose ps` showed only postgres, ingest stayed `Created` with no log. | Ingest publishes its port on the Mac's UTM address, which exists only while a VM runs; at `docker compose up` it could not bind (the 12-17 file server on the same port 8000 may also have been running). | `docker compose up -d ingest` with the VMs running; README section 8 now requires a running VM and ingest `Up` before the tests; the section 7 file server moved to port 8080. Pass kept, labelled failed; re-run as `w9-pilot-proto-2`. | ~30 min (pass repeated) | F1 prototype (start order), F5 | Confirmed (cause likely) |
| 8.4 | 12-17 | Same pass: Kali Fluent Bit logged `Too many open files` (errno 24) for every buffer chunk and shipped nothing. | The disk buffer in `ready` held 3,191 chunks (157 MB) from 12-10 to 12-15, when ingest was down and the agent kept retrying; at start Fluent Bit opens each chunk, above the default limit of 1024 open files. | Buffer cleared in Kali `ready` (old lab noise, not evidence); `LimitNOFILE=65536` in the unit drop-in, now also set by `agent/linux/install.sh`. | (within 8.3) | F1 prototype, F4/F5 (agent recovery after an outage), Limitations | Confirmed |
| 8.5 | 12-17 | Kali booted from the retaken `ready` to a black screen; it answered ping. Text console (fn+control+option+F2): `/` 100% full. | Fluent Bit's `Too many open files` errors (8.4) were written to the journal and `/var/log/syslog` continuously until the disk filled; the hourly 200 MB syslog cap from 7.3 was not fast enough, the journal had no cap. `ready` was taken in that state. | Emptied syslog, `journalctl --vacuum-time=1h` (37 GB free after), journal capped at 500 MB (`SystemMaxUse`), `ready` retaken again. | ~20 min | Lab, F4 (endpoint log volume), Limitations | Confirmed |
