# lab/wazuh: Wazuh baseline (W4)

How to bring up the Wazuh baseline for the comparison, step W4 of
[docs/lab-phase-plan.md](../../docs/lab-phase-plan.md). Day 1 is the server
(sections 1-4), day 2 is the two agents and the go/no-go (sections 5-8).

Versions checked against the official Wazuh docs on 2026-12-08:

| Item | Pinned value | Source |
|---|---|---|
| `wazuh-docker` tag | `v4.14.11` (images `wazuh/wazuh-*:4.14.11`) | [W1] |
| Linux agent (Kali, arm64) | `wazuh-agent=4.14.11-1` (`wazuh-agent_4.14.11-1_arm64.deb`) | [W2], [W3] |
| Windows agent | `wazuh-agent-4.14.11-1.msi`, 32/64-bit only, **no Arm64 build** | [W3], [W4] |

Wazuh 5.0 is in beta/RC at the time of writing. Stay on 4.14.11 for the whole
thesis; the agents must never be newer than the manager.

Placeholders (real values live only in the local Licenta folder, never in git):

- `<MAC_LAB_IP>`: the Mac's address on the UTM shared network, the one the VMs
  can reach.
- `<WAZUH_ADMIN_PASSWORD>`: only if you change the default (section 4).

## 1. Before you start

1. Free disk: `df -h /System/Volumes/Data`. Wazuh asks for 50 GB [W1]; the lab
   plan budgets 5-10 GB of real use. Under 15 GB free, stop and clean up first.
2. Stop the prototype (one SIEM per pass, D9), from the repo root:

   ```sh
   docker compose down          # keep volumes; no -v
   ```

3. Docker Desktop > Settings > Resources: **4 CPUs, 8 GB memory** (D8). Wazuh
   single-node needs at least 4 cores and 8 GB [W1], so this is the minimum, not
   a margin. Apply and restart Docker Desktop.

## 2. `vm.max_map_count` inside Docker Desktop's VM

The Wazuh indexer needs `vm.max_map_count=262144` on the Docker host [W1]. On a
Mac the "host" is Docker Desktop's Linux VM, which the Wazuh docs do not cover.
The setting is not namespaced, so a privileged container can read and set it for
the whole VM.

```sh
# Read the current value
docker run --rm alpine sysctl vm.max_map_count

# If it is below 262144, set it
docker run --rm --privileged alpine sysctl -w vm.max_map_count=262144

# Read again; must print 262144
docker run --rm alpine sysctl vm.max_map_count
```

It resets when Docker Desktop restarts, so repeat the read (and the set if
needed) after every Docker Desktop restart, before `docker compose up`.
(Docker-Desktop-specific behaviour is unverified in Wazuh's docs; the read
command is the check.)

## 3. Deploy Wazuh single-node

Keep the clone outside the repo, e.g. next to it in the Licenta folder.

```sh
git clone https://github.com/wazuh/wazuh-docker.git -b v4.14.11
cd wazuh-docker/single-node/
docker compose -f generate-indexer-certs.yml run --rm generator
docker compose up -d
```

The indexer takes about a minute; "Failed to connect to Wazuh indexer port
9200" in the first minute is expected [W1]. Check:

```sh
docker compose ps            # three services Up: wazuh.manager, wazuh.indexer, wazuh.dashboard
```

Ports published on the Mac [W1]:

| Port | Use |
|---|---|
| 1514/tcp | agent events |
| 1515/tcp | agent enrolment |
| 514/udp | syslog (not used here) |
| 55000/tcp | manager API |
| 9200/tcp | indexer API |
| 443/tcp | dashboard (`https://localhost`) |

The prototype's ingest uses 8000 and is down, so there is no clash.

## 4. Dashboard login

Open `https://localhost` and accept the self-signed certificate. Default login is
`admin` / `SecretPassword` [W1].

Docker publishes these ports on all of the Mac's interfaces, so on any network
you do not control the dashboard and indexer are reachable with a public default
password. Either run the Wazuh pass only on your home network, or change the
default passwords with the official procedure [W5] and keep the new ones only in
the local Licenta folder. Record which one you did in the run notes.

## 5. Agent on Kali (lin, arm64 Debian package)

In a root shell on Kali (`sudo -i`), from the official APT steps [W2]:

```sh
apt-get install -y gnupg apt-transport-https curl
curl -s https://packages.wazuh.com/key/GPG-KEY-WAZUH | gpg --no-default-keyring --keyring gnupg-ring:/usr/share/keyrings/wazuh.gpg --import && chmod 644 /usr/share/keyrings/wazuh.gpg
echo "deb [signed-by=/usr/share/keyrings/wazuh.gpg] https://packages.wazuh.com/4.x/apt/ stable main" | tee /etc/apt/sources.list.d/wazuh.list
apt-get update
# The Mac is the VM's default gateway on the UTM shared network
MAC=$(ip route | awk '/default/{print $3; exit}'); echo "$MAC"
WAZUH_MANAGER="$MAC" WAZUH_AGENT_NAME="lin" apt-get install -y wazuh-agent=4.14.11-1
systemctl daemon-reload
systemctl enable --now wazuh-agent

# Pin it: no accidental upgrades during the thesis [W2]
sed -i "s/^deb /#deb /" /etc/apt/sources.list.d/wazuh.list
apt-get update
```

Do not paste a literal `<MAC_LAB_IP>` into the install line: the `<` `>` end up
in `ossec.conf`, break the XML (`ERROR: (1226): Error reading XML file`) and the
agent will not start. If that happened, replace the address in
`/var/ossec/etc/ossec.conf` and `systemctl restart wazuh-agent`.

Make sure the agent reads the same logs the prototype reads (auditd and
auth.log):

```sh
grep -B1 -A2 'audit.log\|auth.log\|journald' /var/ossec/etc/ossec.conf
```

The 4.14.11 default already has `audit.log` and `journald` (sudo and PAM
failures arrive through the journal), so on the W4 run nothing was added on lin.

If `/var/log/audit/audit.log` is missing, add this inside `<ossec_config>` and
`systemctl restart wazuh-agent`:

```xml
<localfile>
  <log_format>audit</log_format>
  <location>/var/log/audit/audit.log</location>
</localfile>
```

Every block you add is part of the `wazuh-default` state; note it (section 8).

## 6. Agent on Windows 11 on Arm (win, x64 MSI under emulation)

Wazuh publishes one Windows MSI, listed as 32/64-bit; there is no Arm64 build in
4.14.11 [W3]. On Windows 11 on Arm it runs under x86/x64 emulation, which covers
user-mode code only [M2]; the agent has no kernel driver, so it should work, but
this is exactly what the go/no-go tests.

Admin PowerShell [W4]:

```powershell
# The Mac is the VM's default gateway on the UTM shared network
$mgr = (Get-NetRoute -DestinationPrefix 0.0.0.0/0 | Select-Object -First 1).NextHop; $mgr
Invoke-WebRequest -Uri https://packages.wazuh.com/4.x/windows/wazuh-agent-4.14.11-1.msi -OutFile $env:TEMP\wazuh-agent.msi
Start-Process msiexec.exe -Wait -ArgumentList '/i', "$env:TEMP\wazuh-agent.msi", '/q', "WAZUH_MANAGER=$mgr", 'WAZUH_AGENT_NAME=win'
```

Before starting it, add the Sysmon channel [W6]. Either paste this (it inserts
the block before the last `</ossec_config>`):

```powershell
$c = 'C:\Program Files (x86)\ossec-agent\ossec.conf'; $t = Get-Content $c -Raw
$t = $t.Insert($t.LastIndexOf('</ossec_config>'), "  <localfile>`r`n    <location>Microsoft-Windows-Sysmon/Operational</location>`r`n    <log_format>eventchannel</log_format>`r`n  </localfile>`r`n")
Set-Content $c $t -Encoding ASCII
```

or open that file in Notepad as admin and add, inside `<ossec_config>`:

```xml
<localfile>
  <location>Microsoft-Windows-Sysmon/Operational</location>
  <log_format>eventchannel</log_format>
</localfile>
```

Security, System and Application are already in the default file. Then:

```powershell
Start-Service WazuhSvc
Get-Service WazuhSvc                       # Status must be Running
Get-Content 'C:\Program Files (x86)\ossec-agent\ossec.log' -Tail 30
```

In `ossec.log`, look for a line saying it connected to the server, and no
`ERROR` about the Sysmon channel. Task Manager > Details, column Architecture,
should show the agent as x86 or x64 (emulated); write down which.

## 7. Check: events from both endpoints (checkpoint W4)

On the Mac, in `wazuh-docker/single-node/`:

```sh
docker compose exec wazuh.manager /var/ossec/bin/agent_control -l
```

Both `lin` and `win` must be `Active`. Then make one alert on each:

- Kali: `sudo -k; sudo true` and type a wrong password once (PAM login failure).
- Windows: `runas /user:nosuchuser cmd` and type anything (Security event 4625).

```sh
docker compose exec wazuh.manager grep -c '"name":"lin"' /var/ossec/logs/alerts/alerts.json
docker compose exec wazuh.manager grep -c '"name":"win"' /var/ossec/logs/alerts/alerts.json
```

Both counts must be above 0, and both alerts show in the dashboard under
Threat Hunting.

**Sysmon is the real go/no-go.** Many default Sysmon rules are level 0 and make
no alert, so check the raw events instead:

1. Turn archives on in the live config. Editing
   `config/wazuh_cluster/wazuh_manager.conf` and `docker compose restart` does
   **not** work: that file is only copied into the `/var/ossec/etc` volume on
   first start (seen on the W4 run). Instead:

   ```sh
   docker compose exec wazuh.manager sh -c "sed -i 's|<logall_json>no|<logall_json>yes|' /var/ossec/etc/ossec.conf && /var/ossec/bin/wazuh-control restart"
   docker compose exec wazuh.manager grep logall_json /var/ossec/etc/ossec.conf
   ```
2. On Windows, start any program (Notepad), which makes Sysmon event 1.
3. On the Mac:

   ```sh
   docker compose exec wazuh.manager grep -m1 'Microsoft-Windows-Sysmon' /var/ossec/logs/archives/archives.json
   ```

   One line printed = **GO**.
4. Set `logall_json` back to `no` the same way (`yes|` to `no|` in the `sed`),
   and confirm it again.
   Archives on is not the default state.

## 8. Record the `wazuh-default` state

`wazuh-default` = stock wazuh-docker v4.14.11 single-node, stock rules, agents at
4.14.11, plus only these input changes: the Sysmon `localfile` on win and any
`localfile` added on lin in section 5. No rule changes. Write in the local run
notes:

- the tag, the three image digests (`docker compose images`), the agent versions;
- the `localfile` blocks you added (copy them);
- password changed or not (section 4);
- GO / NO-GO and the date.

Then snapshot both VMs (`wazuh-default` is the server state; the endpoints keep
their `ready` snapshots). Tuning for `wazuh-tuned` comes later (W19) in
`lab/wazuh/tuning/`.

To switch back to the prototype:

```sh
cd wazuh-docker/single-node/ && docker compose down     # keep volumes
cd <repo> && docker compose up -d
```

## 9. Fallback: the Windows agent fails

NO-GO means any of: the MSI will not install, `WazuhSvc` does not stay
Running, `win` never shows Active, or no Sysmon line reaches `archives.json`.

Try these, about one hour in total:

1. Read `C:\Program Files (x86)\ossec-agent\ossec.log` for the first `ERROR`.
2. Enrolment: from Windows, `Test-NetConnection <MAC_LAB_IP> -Port 1515` and
   `-Port 1514` must both succeed. If not, check the Mac firewall and that
   Docker Desktop is up.
3. Name clash after a reinstall: remove the old agent on the manager
   (`docker compose exec wazuh.manager /var/ossec/bin/manage_agents`, option R),
   then restart `WazuhSvc`.
4. Sysmon channel only: check Sysmon itself logs
   (`Get-WinEvent -LogName Microsoft-Windows-Sysmon/Operational -MaxEvents 1`)
   and the `<location>` spelling.

Still NO-GO: stop and decide with Claude, then record it as a new row in
[docs/thesis/decision-log.md](../../docs/thesis/decision-log.md). The options
from the lab plan:

| Option | Cost | Effect on the thesis |
|---|---|---|
| Linux-only Wazuh comparison | none | RQ1 detection/noise vs Wazuh only on Kali techniques; Windows techniques prototype-only. State it as a limitation. |
| Second machine (used x86 mini PC, guide section 2) | a few hundred euros, a week | Full comparison on x64 Windows, but the endpoint differs from the prototype's Arm one. |
| Keep fixing | time from W5-W6 | Only if the log shows a concrete, fixable error. |

The Linux-only option is the cheapest and keeps the schedule.

## Sources

- [W1] Wazuh Docker deployment (single-node, `vm.max_map_count`, ports, default login): https://documentation.wazuh.com/current/docker/wazuh-container.html
- [W2] Wazuh agent, Linux packages (APT steps, disable repo): https://documentation.wazuh.com/current/installation-guide/wazuh-agent/wazuh-agent-package-linux.html
- [W3] Wazuh packages list (arm64 .deb, Windows MSI 32/64-bit): https://documentation.wazuh.com/current/installation-guide/packages-list.html
- [W4] Wazuh agent, Windows (MSI, `WazuhSvc`): https://documentation.wazuh.com/current/installation-guide/wazuh-agent/wazuh-agent-package-windows.html
- [W5] Changing the default password in Docker: https://documentation.wazuh.com/current/deployment-options/docker/changing-default-password.html
- [W6] Log data collection, Windows event channels (Sysmon channel name, `ossec.conf` path): https://documentation.wazuh.com/current/user-manual/capabilities/log-data-collection/configuration.html
- [M2] Microsoft, How x86 emulation works on Arm: https://learn.microsoft.com/windows/arm/apps-on-arm-x86-emulation
- wazuh-docker `single-node/docker-compose.yml` at `v4.14.11` (service names, config mount): https://github.com/wazuh/wazuh-docker/blob/v4.14.11/single-node/docker-compose.yml
