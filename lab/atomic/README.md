# Atomic Red Team runs and alert matching (W5)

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
