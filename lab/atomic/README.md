# Atomic Red Team runs and alert matching (W5-W9)

How attack runs are logged and scored: [ADR 0001](../../docs/decisions/0001-alert-matching.md)
(decision-log D16). `<mac-ip>` is the Mac's UTM address from `lab-local/vms.md`. Never paste
it, a VM IP or a token into git.

## 1. Install Invoke-AtomicRedTeam and the atomics (once per VM, internet on)

Pick the atomics commit once and use the same 40-character SHA on both VMs. In any
PowerShell: `(IRM https://api.github.com/repos/redcanaryco/atomic-red-team/commits/master).sha`.
Write it into section 4 below.

Windows (PowerShell as Administrator):

```powershell
Set-ExecutionPolicy -Scope Process Bypass
Install-Module -Name invoke-atomicredteam -RequiredVersion 2.1.0 -Scope CurrentUser -Force
Import-Module invoke-atomicredteam
$sha = '<atomics-sha>'
Add-MpPreference -ExclusionPath C:\AtomicRedTeam
New-Item -ItemType Directory -Force C:\AtomicRedTeam | Out-Null
IWR "https://github.com/redcanaryco/atomic-red-team/archive/$sha.zip" -OutFile C:\AtomicRedTeam\art.zip -UseBasicParsing
Expand-Archive C:\AtomicRedTeam\art.zip C:\AtomicRedTeam\tmp -Force
Move-Item "C:\AtomicRedTeam\tmp\atomic-red-team-$sha\atomics" C:\AtomicRedTeam\atomics
Remove-Item -Recurse -Force C:\AtomicRedTeam\tmp, C:\AtomicRedTeam\art.zip
Invoke-AtomicTest T1685.005 -TestGuids b13e9306-3351-4b4b-a6e8-477358b0b498 -ShowDetailsBrief
```

Kali: first start PowerShell as root in the terminal (the Linux tests need root); the
prompt changes to `PS /home/...>`. Everything after that line is PowerShell, not zsh:

```bash
sudo pwsh
```

If that says `pwsh: command not found`, install PowerShell 7.6.3 LTS from Microsoft's
arm64 archive first (friction log 5.5):

```bash
VER=7.6.3
curl -fLo /tmp/pwsh.tgz https://github.com/PowerShell/PowerShell/releases/download/v$VER/powershell-$VER-linux-arm64.tar.gz
sudo mkdir -p /opt/microsoft/powershell/7
sudo tar zxf /tmp/pwsh.tgz -C /opt/microsoft/powershell/7
sudo chmod +x /opt/microsoft/powershell/7/pwsh
sudo ln -sf /opt/microsoft/powershell/7/pwsh /usr/bin/pwsh
pwsh --version
```

```powershell
$sha = '<atomics-sha>'   # the same SHA as on Windows
Install-Module -Name invoke-atomicredteam -RequiredVersion 2.1.0 -Scope CurrentUser -Force
Import-Module invoke-atomicredteam
IEX (IWR 'https://raw.githubusercontent.com/redcanaryco/invoke-atomicredteam/master/install-atomicsfolder.ps1' -UseBasicParsing)
Install-AtomicsFolder -Branch $sha -NoPayloads -Force
Invoke-AtomicTest T1082 -ShowDetailsBrief
```

Each last line must list tests, not an error. If `-RequiredVersion 2.1.0` is not found,
run without it and write the version `Get-Module invoke-atomicredteam` shows into section 4.
On Windows, Defender (AMSI) blocks Atomic's `install-atomicsfolder.ps1` as malicious
(friction log 5.2), so the atomics zip is downloaded directly into `C:\AtomicRedTeam`, which
gets a Defender exclusion; Defender stays on elsewhere until W6. On Kali,
`-NoPayloads` skips the `bin/` and `src/` folders; W6 adds them (lab-phase-plan W6).

Get the wrapper and the checkpoint list (replace `<branch>` with `main` once merged):

```powershell
$base = 'https://raw.githubusercontent.com/Cubeedge180/Feasibility-of-an-Open-Source-SIEM/<branch>/lab'
IWR "$base/run_atomic.ps1" -OutFile run_atomic.ps1 -UseBasicParsing
IWR "$base/atomic/w5-checkpoint.csv" -OutFile w5-checkpoint.csv -UseBasicParsing
```

## 2. W5 checkpoint: one log clear, matched in both SIEMs

Test: T1685.005 test 2, "Delete System Logs Using Clear-EventLog" (GUID `b13e9306-...`),
which clears every classic log including Security, so it raises event 1102. Our rule
`win_security_log_cleared` and Wazuh's stock rules both watch 1102. Test 1 clears only the
System log, which neither SIEM watches. Atomic `master` already files it under the v19 id;
Wazuh is expected to tag the old T1070.001, so this test also checks the id map.

One SIEM per pass (D9). There is no `ready` snapshot yet (W7), so no revert between passes.
Write the clock offsets before and after each pass (`lab/check_clocks.md`).

**Pass A: prototype.** Mac: Wazuh down (`docker compose -p single-node down`, from any folder),
prototype up (`docker compose up -d` in the repo).
Windows, as Administrator:

```powershell
Stop-Service WazuhSvc
powershell -ExecutionPolicy Bypass -File run_atomic.ps1 -Tests w5-checkpoint.csv -RunId w5-checkpoint-proto -Endpoint win
```

It takes about 6 minutes (5 min gap). Then on the Mac, export our alerts since the pass started:

```bash
mkdir -p eval/results/w5-checkpoint-proto
docker compose exec -T -e PGTZ=UTC postgres psql -U siem -d siem -c "\copy (SELECT a.alert_id, a.created_at, a.host, a.technique_ids, r.title AS rule FROM alerts a JOIN rules r USING (rule_version_id) WHERE a.created_at >= '<start_utc>') TO STDOUT CSV HEADER" > eval/results/w5-checkpoint-proto/alerts-prototype.csv
```

**Pass B: Wazuh.** Mac: prototype `docker compose down`, Wazuh up (set `vm.max_map_count` first,
`lab/wazuh/README.md`). Windows, as Administrator (disabling fluent-bit stops the D12 task from
restarting it when Security is cleared):

```powershell
Set-Service fluent-bit -StartupType Disabled; Stop-Service fluent-bit
Start-Service WazuhSvc
powershell -ExecutionPolicy Bypass -File run_atomic.ps1 -Tests w5-checkpoint.csv -RunId w5-checkpoint-wazuh -Endpoint win
```

Then on the Mac (any folder; `single-node` is wazuh-docker's compose project name). The export holds lab IPs, so it goes in
`lab-local/` (and is git-ignored under `eval/results/`):

```bash
docker compose -p single-node exec -T wazuh.manager cat /var/ossec/logs/alerts/alerts.json > ~/Documents/Licenta/lab-local/w5-checkpoint-wazuh-alerts.json
```

Afterwards, on Windows: `Set-Service fluent-bit -StartupType Automatic; Start-Service fluent-bit`.

**Copy the results to the Mac.** On Windows, each pass leaves `results\<RunId>\ground-truth.csv`
and `atomic-execution-log.csv` (no IPs in either). Copy both into
`eval/results/<RunId>/` on the Mac. Two short files, so the clipboard is enough for now.

## 3. Match

Once, add the prototype's host names to `lab/hosts.csv` (Wazuh already uses `win`/`lin`):

```bash
docker compose exec -T postgres psql -U siem -d siem -c "SELECT DISTINCT host FROM events"
```

Add one line per endpoint, for example `DESKTOP-ABC123,win` and `kali,lin`. Then:

```bash
python -m eval.match_alerts eval/results/w5-checkpoint-proto/ground-truth.csv \
    --siem prototype eval/results/w5-checkpoint-proto/alerts-prototype.csv
python -m eval.match_alerts eval/results/w5-checkpoint-wazuh/ground-truth.csv \
    --siem wazuh ~/Documents/Licenta/lab-local/w5-checkpoint-wazuh-alerts.json
```

Checkpoint W5 passes when both print `1/1 tests matched`. Each run folder gets `matched.csv`
(MTTD in `mttd_s`) and `unmatched-alerts.csv`. If Wazuh prints `0/1`, open
`unmatched-alerts.csv`: an alert for 1102 with no technique or another id is a finding for
the thesis, not something to fix in the matcher.

## 4. Pinned versions (fill in at install)

| Item | Version |
|---|---|
| PowerShell on Kali | 7.6.3 (linux-arm64 archive) |
| Invoke-AtomicRedTeam module | 2.1.0 (PSGallery, both VMs) |
| atomic-red-team commit | `a0e3f9bc69fed2fd711bd1f1aa87a40c33482fe6`, installed 2026-12-10 on both VMs |
| ATT&CK map | `eval/attack_v19_map.csv` from ATT&CK 19.2 (`python -m eval.build_attack_map`) |
| Technique ranking | `lab/data/ctid-prevalence.csv`: parent techniques of MITRE CTID [top-attack-techniques](https://github.com/center-for-threat-informed-defense/top-attack-techniques) `src/data/Techniques.json` at commit `87cc589ee9b65afc1a333631ccb22ddd29ded80c` (2025-05-28) |

## 5. W6 runnability check (no SIEM looking)

Which techniques are candidates, and why, is fixed by a rule (D18), not by hand:
`python -m lab.build_attack_matrix select <atomics folder>` wrote `lab/attack-matrix.csv`
(one row per test, filtered ones with their reason) and the run list
`lab/atomic/w6-runnability.csv`. This step only finds out which tests execute on the Arm
VMs. No detection result is looked at, so it is not tuning.

Many tests are destructive (uninstall Sysmon, disable LSA protection, AMSI bypass). Every
step below runs on a throw-away state and both VMs are reverted afterwards.

**0. Mac:** both SIEMs down: `docker compose down` in the repo, `docker compose -p single-node down`.

**1. Snapshot `pre-w6`.** Windows first, as Administrator, undo the W5 leftover so the snapshot
is clean: `Set-Service fluent-bit -StartupType Automatic`. Shut down both VMs, take UTM
snapshot `pre-w6` of each, start them again.

**2. Stop the agents** so no event is buffered and sent to a SIEM later.
Windows: `Stop-Service fluent-bit, WazuhSvc`. Kali: `sudo systemctl stop fluent-bit wazuh-agent`.

**3. Windows only: Defender off.** Windows Security, Virus & threat protection settings:
Tamper Protection off, then Real-time protection off. Check in PowerShell:
`(Get-MpComputerStatus).RealTimeProtectionEnabled` must print `False` (it turns itself back on
after a reboot, so check again if the VM restarted).

**4. Get the files and the payloads (internet on).** On both VMs, in the folder with
`run_atomic.ps1` (Kali: in `sudo pwsh`; replace `<branch>` with `main` once merged):

```powershell
$base = 'https://raw.githubusercontent.com/Cubeedge180/Feasibility-of-an-Open-Source-SIEM/<branch>/lab'
IWR "$base/run_atomic.ps1" -OutFile run_atomic.ps1 -UseBasicParsing
IWR "$base/atomic/w6-runnability.csv" -OutFile w6-runnability.csv -UseBasicParsing
```

Kali only: W5 installed the atomics with `-NoPayloads`; add the payloads at the same SHA
(section 4). `Install-AtomicsFolder` exists only after loading Atomic's installer script:

```powershell
IEX (IWR 'https://raw.githubusercontent.com/redcanaryco/invoke-atomicredteam/master/install-atomicsfolder.ps1' -UseBasicParsing)
Install-AtomicsFolder -Branch '<atomics-sha>' -Force
```

**5. Prerequisites, internet still on.** `$ep` is `win` or `lin`:

```powershell
$ep = 'win'
Set-ExecutionPolicy -Scope Process Bypass -Force   # Windows: per window, else Import-Module fails
Import-Module invoke-atomicredteam
Import-Csv w6-runnability.csv | Where-Object endpoint -eq $ep | ForEach-Object {
    Invoke-AtomicTest $_.technique -TestGuids $_.test_guid -GetPrereqs }
```

Some prerequisites will fail (x64-only tools, dead links). Do not fix them: the test then
fails in step 7 and is dropped with its exit code. That is the finding.

**6. Internet off** (the final runs are offline from `ready`, so the check is too).
Windows: `Get-NetRoute -DestinationPrefix 0.0.0.0/0 | Remove-NetRoute -Confirm:$false`.
Kali: `ip route del default`. Check: `Test-NetConnection github.com -Port 443` (Windows) or
`curl -m 5 https://github.com` (Kali) must fail. The revert in step 9 brings the route back.

**7. Run.** About 80 tests on Windows and 30 on Kali, 1-3 minutes each:

```powershell
powershell -ExecutionPolicy Bypass -File run_atomic.ps1 -Tests w6-runnability.csv -RunId w6-run-win -Endpoint win -GapSeconds 10
```

On Kali, in `sudo pwsh`: `./run_atomic.ps1 -Tests w6-runnability.csv -RunId w6-run-lin -Endpoint lin -GapSeconds 10`. If the VM hangs, reboots or the script dies
part-way, the rows already written stay valid. Note which test it was on (friction log), start
the VM again (Defender check, step 3), and continue with the remaining tests under a new
RunId, for example `w6-run-win-b`, with a CSV that holds only the rows not yet in
`results/w6-run-win/ground-truth.csv`.

**8. Copy the results to the Mac:** each `results/<RunId>/ground-truth.csv` and
`atomic-execution-log.csv` into `eval/results/<RunId>/` (no IPs in either).

**9. Revert both VMs to `pre-w6`.** This brings back Sysmon, Defender, the route and the
agents. Delete snapshot `pre-w6` only after W7's `ready` exists.

**10. Mark kept and dropped** (Claude can do this from the copied files):

```bash
python -m lab.build_attack_matrix keep eval/results/w6-run-win/ground-truth.csv \
    eval/results/w6-run-lin/ground-truth.csv eval/results/w6-run-lin-b/ground-truth.csv \
    lab/atomic/w6-corrections.csv
```

Files are read in the order given and a later row for the same test wins, so a re-run goes
after the run it repeats and `w6-corrections.csv` (hand corrections with evidence) goes last.
`Invoke-AtomicTest -Cleanup` does not report a failing cleanup command, so `cleanup_ok` can say
`true` when the console shows the cleanup failed; such cases go in `w6-corrections.csv`.

2026-12-11: on Kali, T1574.006-1 left `/etc/ld.so.preload` behind (its `sudo` cleanup failed),
so every later Kali test ran with Atomic's preload library loaded. The 17 Kali tests from
T1574.006-2 on are re-run on a reverted VM with `lab/atomic/w6-runnability-lin-b.csv`
(RunId `w6-run-lin-b`).

Checkpoint W6: about 12 kept techniques (`technique_status` = kept), dropped tests and
techniques listed with their reason. Add every snag to `docs/thesis/setup-friction-log.md`
(week 6).


## 6. W7 snapshot `ready` (start state of every attack and benign run)

The split is fixed (D19): `lab/attack-matrix.csv` column `set`, and the run list
`lab/atomic/attack-run.csv` (37 kept tests that ran in W6: win 15 dev + 12 held-out, lin 5 +
5). `ready` must hold everything those tests need, with the internet off, so every pass starts
from the same state (D9).

**0. Mac:** both SIEMs down, as in section 5 step 0.

**1. Start from the current VMs** (reverted to `pre-w6` after W6). Windows first:

- **Disk:** C: ran full on 12-12 and cannot be extended, so the added space is a second volume
  D: (friction 7.1). Lab files go on D: from now on: work in `D:\lab` (`run_atomic.ps1`, the
  run list, and `results\<RunId>` are written to the current folder). Atomic itself stays in
  `C:\AtomicRedTeam`, where W6 checked the tests, because moving it changes test paths.
  `Get-PSDrive C` should still show at least 5 GB free for prerequisites; if not, run
  `cleanmgr /sageset:1` then `cleanmgr /sagerun:1` (tick Windows Update Cleanup).
- **Windows Update:** Settings > Windows Update > Pause updates (friction 6.5). With the
  internet off in `ready` nothing can download later anyway.
- **Defender:** Tamper Protection and Real-time protection off and checked, as in section 5
  step 3 (lab-only, stated in the limitations).

- **Kali:** close Firefox (it floods auditd) and cap syslog, which had grown to 39 GB
  (friction 7.3): add `maxsize 200M` under `weekly` in `/etc/logrotate.d/rsyslog` and run
  `logrotate.timer` hourly (drop-in `OnCalendar=hourly`). `df -h /` before the snapshot.
- **Time server:** use the Mac's address on the UTM shared network (same /24 as the VMs) for
  `NTP_BIND`, `w32tm` and chrony (friction 7.2).

**2. Agents installed but stopped and on Manual** (Q6), so each pass starts only its own SIEM's
agent and nothing is buffered for the other one. Windows, as Administrator:

```powershell
Set-Service fluent-bit -StartupType Manual; Set-Service WazuhSvc -StartupType Manual
Stop-Service fluent-bit, WazuhSvc
Disable-ScheduledTask -TaskName 'SIEM agent restart on log clear'   # it would start fluent-bit (D12)
```

Kali: `sudo systemctl disable --now fluent-bit wazuh-agent`.

**3. Files (internet on).** Windows: `mkdir D:\lab; cd D:\lab`. Kali: `mkdir -p /root/lab`, then
start `sudo pwsh` from `/root/lab`. Kali also needs the Atomic payloads (section 5 step 4) if the
VM was reverted to a state before W6 (friction 7.4); after `Install-AtomicsFolder -Force` start a
fresh `sudo pwsh`, because the old one's working folder was deleted. `<branch>` = `main`:

```powershell
$base = 'https://raw.githubusercontent.com/Cubeedge180/Feasibility-of-an-Open-Source-SIEM/<branch>/lab'
IWR "$base/run_atomic.ps1" -OutFile run_atomic.ps1 -UseBasicParsing
IWR "$base/atomic/attack-run.csv" -OutFile attack-run.csv -UseBasicParsing
```

**4. Prerequisites (internet on).** As section 5 step 5, with `attack-run.csv`. Every test in
the list got its prerequisites in W6, so a failure now is new: note it (friction log), do not fix.

**5. Internet off**, as section 5 step 6, and check it fails.

**6. Clocks:** `lab/check_clocks.md` on both VMs; note the offsets.

**7. Shut down both VMs, take UTM snapshot `ready`.** Then delete `pre-w6`. Tell Claude: free
disk on win (before/after), any prerequisite that failed, clock offsets.

**Starting a pass from `ready`** (W9 onwards): revert, check Defender is still off and the
route is still gone, then start only one agent. Prototype: `Start-Service fluent-bit;
Enable-ScheduledTask -TaskName 'SIEM agent restart on log clear'` (Kali: `sudo systemctl start fluent-bit`). Wazuh: `Start-Service WazuhSvc` (Kali:
`sudo systemctl start wazuh-agent`). Then `docker compose ps` and the events `last_seen` check
before the first test.

## 7. W8: Kali `ready` update (sudo brute force offline)

"SUDO Brute Force - Debian" (T1110.001, the only Kali test for it) downloads its script from
GitHub at run time. Offline it guesses nothing and still exits 0 (friction 8.1). The run list now
has an `input_args` column that points it at a local copy (`lab/build_attack_matrix.py`,
`SUDO_SCRIPT`), and `run_atomic.ps1` passes it to the test. Kali's `ready` needs the new script,
the new run list and that copy. Windows `ready` stays as it is: no Windows test uses
`input_args`, and the old script ignores the extra column.

The VM is offline in `ready`, so the files come from the Mac over the lab network.

1. **Mac**, in the repo (after `git pull`), serve only `lab/`, only on the UTM address:
   `python3 -m http.server 8080 --bind <mac-ip> --directory lab` (allow it if macOS asks). Not 8000: ingest listens there.
2. **Kali**: revert to `ready`, boot, then in a terminal:

   ```bash
   sudo -i
   cd /root/lab
   curl -fO http://<mac-ip>:8080/run_atomic.ps1
   curl -fO http://<mac-ip>:8080/atomic/attack-run.csv
   install -D -m 644 /root/AtomicRedTeam/atomics/T1110.001/src/sudo_bruteforce.sh /usr/local/share/atomic/sudo_bruteforce.sh
   sudo -u nobody curl -s file:///usr/local/share/atomic/sudo_bruteforce.sh | head -3   # must print the script
   grep -c ba1bf0b6 attack-run.csv                                                      # must print 1
   systemctl is-enabled fluent-bit wazuh-agent                                          # both: disabled
   ```

3. **Mac**: Ctrl+C the server. **Kali**: `poweroff`. In UTM delete the old `ready` on lin and
   take a new `ready`.

**Also clear the Fluent Bit buffer in Kali `ready`** (friction 8.4): before `poweroff`, run
`systemctl stop fluent-bit; rm -rf /var/lib/fluent-bit/buffer/* /var/lib/fluent-bit/*.db` (the
`.db` files hold the read offsets; without them the agent starts at the end of each log, so a pass
never replays older lines, friction 8.6) and add the open-file limit the
installer now sets: `printf '[Service]\nLimitNOFILE=65536\n' >
/etc/systemd/system/fluent-bit.service.d/nofile.conf; systemctl daemon-reload`. Cap the journal so
an agent error loop cannot fill the disk again (friction 8.5): `mkdir -p
/etc/systemd/journald.conf.d; printf '[Journal]\nSystemMaxUse=500M\n' >
/etc/systemd/journald.conf.d/size.conf`. Check `df -h /` before `poweroff`. Keep one VM
running while the other is reverted: the Mac's UTM address, which ingest binds to, exists only
while a VM runs.

## 8. W9 pilot: first end-to-end MTTD (dev set, both SIEMs)

Tests: the dev-set tests of the two techniques the prototype has rules for, T1685.005 (3 tests
on win) and T1110.001 (1 test on lin). About 15 min on win and 5 min on lin per pass (5 min gap
per test). A pilot, not a result: nothing here goes into the thesis numbers.
`<run>` below is `w9-pilot-proto` or `w9-pilot-wazuh`.

**Before each pass** (run order, `docs/lab-phase-plan.md` section 3): Mac on power,
`df -h ~` (at least 20 GB free), `caffeinate -dimsu` in a spare terminal, Docker Desktop running,
the lab time server up (`docker compose -p lab-ntp ps`). Revert win and lin to `ready`; on
Windows check `(Get-MpComputerStatus).RealTimeProtectionEnabled` is `False`. Write clock offsets
(`lab/check_clocks.md`), commit and snapshot names into `eval/results/<run>/run.md` on the Mac.

**Pass A: prototype.** Mac: `docker compose -p single-node down` (Wazuh), then in the repo
`docker compose up -d --build` (the build picks up the new rule). A VM must already be running:
ingest binds to the Mac's UTM address, which exists only while a VM runs; otherwise ingest stays
`Created` and never starts (friction 8.3). `docker compose ps` must show ingest `Up`. Check both
rules are loaded and note the start time:

```bash
docker compose ps
docker compose exec -T postgres psql -U siem -d siem -c "SELECT title FROM rules"
date -u +%Y-%m-%dT%H:%M:%SZ        # <start_utc>
```

Endpoints, start only the prototype agent: Windows (Administrator)
`Start-Service fluent-bit; Enable-ScheduledTask -TaskName 'SIEM agent restart on log clear'`;
Kali `sudo systemctl start fluent-bit`. Then on the Mac, both hosts must show a fresh time:

```bash
docker compose exec -T postgres psql -U siem -d siem -c "SELECT host, service, max(received_at) FROM events GROUP BY 1, 2 ORDER BY 3 DESC"
```

Run the tests. Windows, Administrator PowerShell in `D:\lab`:

```powershell
Import-Csv attack-run.csv | ? technique -eq 'T1685.005' | Export-Csv w9-pilot.csv -NoTypeInformation
powershell -ExecutionPolicy Bypass -File run_atomic.ps1 -Tests w9-pilot.csv -RunId w9-pilot-proto -Endpoint win
```

Kali, `sudo pwsh` in `/root/lab` (both endpoints may run at the same time):

```powershell
Import-Csv attack-run.csv | ? technique -eq 'T1110.001' | Export-Csv w9-pilot.csv -NoTypeInformation
./run_atomic.ps1 -Tests w9-pilot.csv -RunId w9-pilot-proto -Endpoint lin
```

Export the alerts (as section 2) and run the duplicate check for friction 5.10. Two rows for one
`EventRecordID` means the agent sent the same 1102 twice; different ids mean two real clears:

```bash
mkdir -p eval/results/w9-pilot-proto
docker compose exec -T -e PGTZ=UTC postgres psql -U siem -d siem -c "\copy (SELECT a.alert_id, a.created_at, a.host, a.technique_ids, r.title AS rule FROM alerts a JOIN rules r USING (rule_version_id) WHERE a.created_at >= '<start_utc>') TO STDOUT CSV HEADER" > eval/results/w9-pilot-proto/alerts-prototype.csv
docker compose exec -T -e PGTZ=UTC postgres psql -U siem -d siem -c "SELECT e.fields->>'EventRecordID' AS record, count(*), min(e.received_at), max(e.received_at) FROM events e WHERE e.fields->>'EventID' = '1102' AND e.received_at >= '<start_utc>' GROUP BY 1 ORDER BY 1"
```

Stop the agents (Windows `Stop-Service fluent-bit`, Kali `sudo systemctl stop fluent-bit`) and
copy each VM's `results\w9-pilot-proto\` (`ground-truth.csv`, `atomic-execution-log.csv`) into
`eval/results/w9-pilot-proto/`: append Kali's `ground-truth.csv` rows (without its header) to
the Windows one so the folder has one file. Kali's file is in `/root/lab/results/`.

**Pass B: Wazuh**, from a fresh revert to `ready`. Mac: prototype `docker compose down`, Wazuh up
(`lab/wazuh/README.md`). Endpoints: Windows `Start-Service WazuhSvc`, Kali
`sudo systemctl start wazuh-agent`; check both agents are active in the dashboard. Run the same
commands with `-RunId w9-pilot-wazuh`, then export as section 2 into
`~/Documents/Licenta/lab-local/w9-pilot-wazuh-alerts.json` and copy the ground truth into
`eval/results/w9-pilot-wazuh/`.

**Match** (section 3; add the prototype's Kali host name to `lab/hosts.csv` if missing):

```bash
python -m eval.match_alerts eval/results/w9-pilot-proto/ground-truth.csv \
    --siem prototype eval/results/w9-pilot-proto/alerts-prototype.csv
python -m eval.match_alerts eval/results/w9-pilot-wazuh/ground-truth.csv \
    --siem wazuh ~/Documents/Licenta/lab-local/w9-pilot-wazuh-alerts.json
```

Expected for the prototype: T1685.005 test 1 ("Clear Logs") is missed, because it clears only
logs the rule does not watch; tests 2 and 4 clear Security (1102); T1110.001 gives three alerts
(three wrong guesses before `password123`). Send Claude both match outputs, the duplicate check,
and the clock offsets.
