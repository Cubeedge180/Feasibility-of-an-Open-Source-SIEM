# Graph Report - Feasibility-of-an-Open-Source-SIEM  (2026-12-24)

## Corpus Check
- 149 files · ~75,353 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 48 file(s) not represented in the graph (top: .csv 30, (none) 5, .conf 3)
- WARNING: 48 of 200 files seen (24%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 1203 nodes · 2053 edges · 105 communities (74 shown, 31 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 79 edges (avg confidence: 0.85)
- Token cost: 903,731 input · 0 output

## Graph Freshness
- Built from commit: `0695c60c`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Lab Build and Attack Runs
- normalise_text.py
- typing
- Fluent Bit Agent Installers
- PostgreSQL Schema Migrations
- CI Pipeline
- Blind Rating and Scoring
- lin_sudo_password_guessing.yml
- test_ollama_client.py
- Docker Compose Stack
- Codebase Design Vocabulary
- Wazuh Baseline Setup
- Log Clear Sigma Rule
- test_ingest.py
- Code Review Skill
- Implement Spec Skill
- ADR and Glossary Rules
- GitHub Issue Tracker
- Storage Design Note
- Changelog and Audit Fixes
- test_match_alerts.py
- Playbook T1110.001
- Playbook T1685.005
- Title and Defendability
- test_build_attack_matrix.py
- store.py
- Atomic Red Team runs and alert matching (W5-W9)
- Diagnosing Bugs Skill
- Spec Skill
- lint.py
- Claude Code Toolkit
- Human Approval and Grounding
- run.py
- Ingest Service Readme
- Events and Alerts Tables
- Evidence Logging and Status
- F8 Threshold Decisions
- YAML Lint Config
- Lab Decisions and Secret Guards
- Domain Docs Layout
- Lab Time Server
- Evidence Check Fixes
- Grill-me Agent Config
- Grill-with-docs Agent Config
- Handoff Agent Config
- Implement Agent Config
- Implement-spec Agent Config
- Setup Skills Agent Config
- To-spec Agent Config
- To-tickets Agent Config
- Statistics and Fallback Claim
- To Tickets Skill
- Code-review Agent Config
- Codebase-design Agent Config
- Diagnosing-bugs Agent Config
- HITL Loop Script
- Domain-modeling Agent Config
- Grilling Agent Config
- TDD Agent Config
- 2x2 Triage Experiment
- app.py
- Ingest Rejects Table
- Graphify Stale Hook
- Ground Truth and F3
- Fallback Ladder
- Defence Rehearsal
- Premortem
- AI Use Record
- Labelled Alert Set
- F4 Noise Run
- Arm64 Audit Rules Fix
- Project Package
- D11: Prototype agent (Fluent Bit 5.1.3) and inline detection path
- agent/ README
- F5 Speed (MTTD, MTTA)
- Lab phase plan (Nov 2026 - Apr 2027)
- triage_alert
- client
- pytest
- evaluator.py
- ingest_events
- matches
- test_rules.py
- normalise
- re
- w9-pilot-proto-2/run.md
- w9-pilot-wazuh/run.md
- Project README
- check
- ollama_client.py
- hashlib
- git_commit
- conn
- w10-triage-one/run.md

## God Nodes (most connected - your core abstractions)
1. `triage_alert()` - 24 edges
2. `check()` - 19 edges
3. `matches()` - 19 edges
4. `triage()` - 17 edges
5. `normalise()` - 16 edges
6. `normalise()` - 15 edges
7. `RQ1 feasibility scorecard (F1-F8)` - 15 edges
8. `_alert()` - 13 edges
9. `Event` - 12 edges
10. `NormaliseError` - 12 edges

## Surprising Connections (you probably didn't know these)
- `Human in the loop response` --semantically_similar_to--> `Human approval of actions`  [INFERRED] [semantically similar]
  README.md → docs/thesis/research-design.md
- `Destructive steps require approval` --semantically_similar_to--> `Human approval of actions`  [INFERRED] [semantically similar]
  playbooks/README.md → docs/thesis/research-design.md
- `triage_outputs table (append-only)` --semantically_similar_to--> `Reproducible triage calls`  [INFERRED] [semantically similar]
  docs/design/postgresql-storage.md → CHANGELOG.md
- `alerts.csv (alert_id, technique)` --shares_data_with--> `load_techniques()`  [INFERRED]
  eval/README.md → eval/score_triage.py
- `PostgreSQL schema and storage design` --references--> `PostgreSQL storage and SQL-compiled detection`  [EXTRACTED]
  CHANGELOG.md → docs/design/postgresql-storage.md

## Import Cycles
- 2-file cycle: `normalize/__init__.py -> normalize/linux.py -> normalize/__init__.py`
- 2-file cycle: `normalize/__init__.py -> normalize/windows.py -> normalize/__init__.py`

## Hyperedges (group relationships)
- **Spec chain publishing to issue tracker** — _claude_skills_setup_matt_pocock_skills_skill_setup_matt_pocock_skills, _claude_skills_to_spec_skill_to_spec, _claude_skills_to_tickets_skill_to_tickets, claude_issue_tracker [EXTRACTED 1.00]
- **Deep Module Vocabulary** — _claude_skills_codebase_design_skill_module, _claude_skills_codebase_design_skill_interface, _claude_skills_codebase_design_skill_depth, _claude_skills_codebase_design_skill_seam, _claude_skills_codebase_design_skill_adapter, _claude_skills_codebase_design_skill_leverage, _claude_skills_codebase_design_skill_locality [EXTRACTED 1.00]
- **F8 threshold evidence sources** — docs_thesis_research_design_f8_triage_trustworthiness, docs_thesis_research_design_vectara_hhem_leaderboard, docs_thesis_research_design_tamber_2025, docs_thesis_research_design_hanley_lippman_hand_1983, docs_thesis_research_design_owasp_llm06_excessive_agency [EXTRACTED 1.00]
- **Lab-hardware constraint decisions (Docker Desktop host, one SIEM per pass, native Ollama)** — docs_thesis_decision_log_d8, docs_thesis_decision_log_d9, docs_thesis_decision_log_d10, docs_lab_phase_plan_p1_docker_desktop_server, docs_lab_phase_plan_p2_one_siem_per_pass, docs_lab_phase_plan_p3_ollama_native_replay [EXTRACTED 1.00]
- **RQ2 grounding experiment (hypotheses, 2x2 design, measures, blind rating, clustered analysis)** — docs_thesis_research_design_rq2, docs_thesis_research_design_h1, docs_thesis_research_design_h2, docs_thesis_research_design_2x2_triage_experiment, docs_thesis_research_design_triage_measures, docs_thesis_research_design_blind_rating, docs_thesis_research_design_clustered_analysis [EXTRACTED 1.00]
- **Event pipeline: agent ships, ingest normalises, detects and stores** — ingest_readme_post_v1_events, normalize_readme_server_side_normalisers, docs_design_postgresql_storage_events_table, docs_design_postgresql_storage_alerts_table, changelog_ingest_rejects_table [EXTRACTED 1.00]
- **Safeguards against H2 circularity** — docs_thesis_research_design_wrong_playbook_control, docs_thesis_defendability_review_fix3_h2_circularity [EXTRACTED 1.00]
- **RQ2 2x2 grounding experiment design** — docs_project_source_thesis_plan_rq2_grounding_experiment, docs_project_source_thesis_plan_h1_normalisation, docs_project_source_thesis_plan_h2_structured_playbooks, docs_project_source_thesis_plan_normalised_alert_text, docs_project_source_thesis_plan_machine_structured_playbooks [EXTRACTED 1.00]
- **Spec-to-Implementation Pipeline** — _claude_skills_setup_matt_pocock_skills_skill_setup_matt_pocock_skills, _claude_skills_to_spec_skill_to_spec, _claude_skills_to_tickets_skill_to_tickets, _claude_skills_implement_spec_skill_implement_spec, _claude_skills_code_review_skill_code_review [EXTRACTED 1.00]
- **Related work chapter sources (thesis outline)** — docs_project_related_work_related_theses_top5_bjork_2022, docs_project_related_work_related_theses_top5_dahlberg_2025, docs_project_related_work_related_theses_top5_danho_2026, docs_project_related_work_related_theses_top5_nyman_2026, docs_project_related_work_related_theses_top5_ilia_2026 [EXTRACTED 1.00]
- **Atomic run to matched alert flow** — docs_lab_build_guide_atomic_red_team, docs_lab_build_guide_run_atomic_ps1, docs_lab_build_guide_ground_truth_log, docs_lab_build_guide_alert_matching_rule [INFERRED 0.85]
- **Reproducible, append-only triage records** — triage_readme_ollama_client_py, docs_design_postgresql_storage_triage_outputs_table, changelog_reproducible_triage_calls, changelog_run_info_allow_dirty [INFERRED 0.85]
- **Issue Tracker Backends** — _claude_skills_setup_matt_pocock_skills_issue_tracker_github_issue_tracker_github, _claude_skills_setup_matt_pocock_skills_issue_tracker_gitlab_issue_tracker_gitlab, _claude_skills_setup_matt_pocock_skills_issue_tracker_local_issue_tracker_local [INFERRED 0.95]

## Communities (105 total, 31 thin omitted)

### Community 0 - "Lab Build and Attack Runs"
Cohesion: 0.05
Nodes (72): Lab build guide, Alert matching rule (same host, technique, 15 min window), Atomic Red Team / Invoke-AtomicRedTeam, 24 h benign run with activity plan, Chrony time sync across lab VMs, F6 privacy egress packet capture, Ground-truth log (ground-truth.csv), Isolated lab network (no internet during runs) (+64 more)

### Community 1 - "normalise_text.py"
Cohesion: 0.12
Nodes (16): test_attack_tags(), test_deterministic_and_order_independent(), test_empty_and_list_fields_keep_the_raw_facts(), test_known_fields_are_labelled_with_their_source(), test_nested_ecs_fields(), test_no_event_value_is_lost(), test_every_rule_technique_has_a_playbook(), test_playbook_valid() (+8 more)

### Community 2 - "typing"
Cohesion: 0.20
Nodes (8): Event, NormaliseError, _line(), parse_auditd(), parse_auth(), _local(), parse(), _parse_time()

### Community 3 - "Fluent Bit Agent Installers"
Cohesion: 0.10
Nodes (16): Disk budget (weekly df check, <15 GB stop rule), Lab risks and their checkpoints, Run order for each measured pass, W4 Wazuh baseline and Arm go/no-go, Ilia (Malardalen 2026): Wazuh out-of-box and tuned, Wazuh baseline (out of the box and 1 h tuned), Wazuh known issues: no Arm64 MSI, vm.max_map_count reset, convert() (+8 more)

### Community 4 - "PostgreSQL Schema Migrations"
Cohesion: 0.07
Nodes (28): playbook_steps, playbooks, rules, rules_enabled_idx, schema_migrations, alert_events, alert_events_event_idx, alerts (+20 more)

### Community 5 - "CI Pipeline"
Cohesion: 0.05
Nodes (47): env, ATTACK_DATA_BASE, ATTACK_VERSION, GITLEAKS_SHA256, GITLEAKS_VERSION, POSTGRES_PASSWORD, POSTGRES_USER, SIGMA_ATTACK_DATA (+39 more)

### Community 6 - "Blind Rating and Scoring"
Cohesion: 0.10
Nodes (25): blind(), main(), _without_step_ids(), alerts.csv (alert_id, technique), eval/: harness, metrics, analysis, _ci95(), clustered_test(), differences() (+17 more)

### Community 7 - "lin_sudo_password_guessing.yml"
Cohesion: 0.11
Nodes (18): author, date, description, detection, condition, selection, falsepositives, id (+10 more)

### Community 8 - "test_ollama_client.py"
Cohesion: 0.13
Nodes (15): _client(), info(), prompt(), test_missing_model_raises(), test_non_json_output_is_kept_not_dropped(), test_ollama_error_text_reaches_the_user(), test_request_fixes_temperature_seed_and_schema(), test_run_info_collects_digest_and_version() (+7 more)

### Community 9 - "Docker Compose Stack"
Cohesion: 0.06
Nodes (39): context, dockerfile, postgres, DATABASE_URL, INGEST_TOKEN, POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER (+31 more)

### Community 10 - "Codebase Design Vocabulary"
Cohesion: 0.09
Nodes (23): Parallel Review Sub-agents, Deepening (guide), Dependency Categories, In-process Dependency, Local-substitutable Dependency, Ports & Adapters (remote but owned), True External Dependency (Mock), Compare by Depth, Locality, Seam Placement (+15 more)

### Community 11 - "Wazuh Baseline Setup"
Cohesion: 0.14
Nodes (21): Isolated lab (host-only network, Atomic Red Team, ground truth), lab/ README, Dashboard default credentials, [M2] Microsoft x86 emulation on Arm, Sysmon go/no-go check (logall_json archives), Sysmon localfile channel, vm.max_map_count 262144, [W1] Wazuh Docker deployment docs (+13 more)

### Community 12 - "Log Clear Sigma Rule"
Cohesion: 0.11
Nodes (18): author, date, description, detection, condition, selection, falsepositives, id (+10 more)

### Community 13 - "test_ingest.py"
Cohesion: 0.25
Nodes (9): _query(), test_bad_token_is_refused(), test_record_the_database_refuses_does_not_block_the_batch(), test_rules_are_registered_once_across_restarts(), test_security_log_cleared_raises_alert(), test_startup_refuses_without_token(), test_unparseable_record_goes_to_rejects(), test_wrong_sudo_password_raises_one_alert() (+1 more)

### Community 14 - "Code Review Skill"
Cohesion: 0.19
Nodes (13): Code Review Skill, Fixed Point (diff base), Spec Axis, Standards Axis, Implement Skill, Implementer Subagent (worktree per ticket), TDD Anti-patterns (implementation-coupled, tautological, horizontal slicing), Rules of the Loop (red before green, refactor in review) (+5 more)

### Community 15 - "Implement Spec Skill"
Cohesion: 0.17
Nodes (13): Redact Secrets, Grill Me Skill, Grill With Docs Skill, Design Tree, Decision Frontier (rounds), Grilling Skill, Handoff Skill, Handoff Document (in OS temp dir, suggested skills, redacted) (+5 more)

### Community 16 - "ADR and Glossary Rules"
Cohesion: 0.16
Nodes (11): ADR Format, Sequential ADR Numbering (docs/adr/NNNN-slug.md), GLOSSARY.md Format, GLOSSARY-MAP.md (multi-context), Challenge Terms Against Glossary, Domain Modeling Skill, Lazy Creation of GLOSSARY.md and docs/adr/, Offer ADRs Sparingly (+3 more)

### Community 17 - "GitHub Issue Tracker"
Cohesion: 0.21
Nodes (15): Issue Tracker: GitHub (gh CLI), GitHub Native Issue Dependencies (blocking), PRs as a Request Surface Flag, Wayfinding Operations (GitHub), Issue Tracker: GitLab (glab CLI), GitLab Native Blocking Link, Wayfinding Operations (GitLab), Issue Tracker: Local Markdown (.scratch/) (+7 more)

### Community 18 - "Storage Design Note"
Cohesion: 0.17
Nodes (15): Bearer token auth (INGEST_TOKEN), alerts / alert_events tables, approvals table, audit_log table (append-only, siem.actor), detect.watermarks (dropped in 0006), events table (JSONB fields), F2 load test on this schema, PostgreSQL as the single store (+7 more)

### Community 19 - "Changelog and Audit Fixes"
Cohesion: 0.13
Nodes (15): Remaining fixes from the 2026-11-23 audit, Changelog, Claim record decision log defendability review, db/migrate.py startup migrations, Knowledge graph and clustered scoring, Lab build guide for Apple-silicon Mac, Migration 0006 (approval tied to alert technique playbook), PostgreSQL schema and storage design (+7 more)

### Community 20 - "test_match_alerts.py"
Cohesion: 0.11
Nodes (33): _attack_id(), main(), revoked_map(), _accepted(), Alert, load_attack_map(), load_ground_truth(), load_host_aliases() (+25 more)

### Community 21 - "Playbook T1110.001"
Cohesion: 0.14
Nodes (13): attack_version, false_positive_hints, indicators, steps, action, case, destructive, id (+5 more)

### Community 22 - "Playbook T1685.005"
Cohesion: 0.15
Nodes (12): attack_version, false_positive_hints, indicators, steps, action, destructive, id, phase (+4 more)

### Community 23 - "Title and Defendability"
Cohesion: 0.18
Nodes (5): Defendability review against the Student's Guide, Nordstrom and Wideen (Sigma rule evasion), Clim & Aldrigo, Student's Guide to Research Projects, Object under test: lightweight Sigma-based prototype with local LLM triage, Uzodinma (Lulea 2026): Wazuh with local Mistral

### Community 24 - "test_build_attack_matrix.py"
Cohesion: 0.13
Nodes (31): apply_results(), lab_impossible(), load_atomics(), main(), _on(), _read(), _rows(), run_list() (+23 more)

### Community 25 - "store.py"
Cohesion: 0.17
Nodes (9): applies(), condition_fields(), walk(), DeployedRule, _raise_alert(), register_rules(), _reject(), store_batch() (+1 more)

### Community 26 - "Atomic Red Team runs and alert matching (W5-W9)"
Cohesion: 0.11
Nodes (16): 0001: Ground truth and alert matching for the attack runs, Alternatives considered, Amendment D17 (2026-12-10), Amendment D19 (2026-12-14), Consequences, Context, Decision, 1. Install Invoke-AtomicRedTeam and the atomics (once per VM, internet on) (+8 more)

### Community 27 - "Diagnosing Bugs Skill"
Cohesion: 0.22
Nodes (7): Diagnosing Bugs Skill, HITL Loop Script (scripts/hitl-loop.template.sh), Phase 2: Reproduce + Minimise, Phase 3: Ranked Falsifiable Hypotheses, Phase 4: Instrument (tagged debug logs), Phase 5: Fix + Regression Test, Phase 6: Cleanup

### Community 28 - "Spec Skill"
Cohesion: 0.22
Nodes (7): ready-for-agent Label, Spec Template (problem, solution, user stories, decisions, testing, scope), To Spec Skill, Issue tracker (GitHub Issues), Issue tracker: GitHub, Native GitHub issue dependencies for blocking, Wayfinder map issue with child tickets

### Community 29 - "lint.py"
Cohesion: 0.20
Nodes (3): main(), rule_files(), detect/: Sigma detection engine

### Community 30 - "Claude Code Toolkit"
Cohesion: 0.33
Nodes (8): agent-skills plugin (addyosmani), Claude Code toolkit, diagnosing-bugs skill, graphify knowledge graph, graphify-stale Stop hook, ponytail plugin, /ponytail-review, tdd skill

### Community 31 - "Human Approval and Grounding"
Cohesion: 0.25
Nodes (7): Human approval of actions, Nyman (Halmstad 2026): grounded/hallucinated/steps-correct scoring, over-reliance, OWASP LLM06:2025 Excessive Agency, Wrong-playbook control (over-reliance), Remediation playbooks, response/: SOAR-lite actions and approval, ui/: dashboard

### Community 32 - "run.py"
Cohesion: 0.15
Nodes (7): load(), load_all(), playbook_files(), problems(), steps_by_id(), load_alert(), user_content()

### Community 33 - "Ingest Service Readme"
Cohesion: 0.22
Nodes (6): GET /health endpoint, FastAPI ingest service, fastapi==0.142.2 / uvicorn==0.54.0, psycopg[binary]==3.3.9, pysigma==1.5.1, Dev tooling (pytest, httpx, ruff, yamllint, jsonschema, scipy)

### Community 34 - "Events and Alerts Tables"
Cohesion: 0.40
Nodes (4): linux.py (auditd and auth.log), NormaliseError, Server-side normalisers (native Sigma field names, no ECS), windows.py (Security and Sysmon event XML)

### Community 35 - "Evidence Logging and Status"
Cohesion: 0.25
Nodes (6): Where each F-criterion is logged (eval/results/<run_id>/), Project status table (2026-11-15), Strongest supported claim (lab, simulated attacks, this matrix/hardware/model), Bjork (KTH 2022): open-source SIEM feasibility, Feasibility criteria F1-F8, RQ1 (feasibility)

### Community 36 - "F8 Threshold Decisions"
Cohesion: 0.32
Nodes (5): F8 Triage trustworthiness (hallucinated <=10%, unsafe = 0), Hanley and Lippman-Hand 1983 (rule of three, JAMA), To fill in before prereg-v1, Tamber et al. 2025 (arXiv:2505.04847), Vectara hallucination leaderboard (HHEM-2.3)

### Community 37 - "YAML Lint Config"
Cohesion: 0.25
Nodes (7): extends, max, rules, document-start, line-length, truthy, check-keys

### Community 38 - "Lab Decisions and Secret Guards"
Cohesion: 0.29
Nodes (4): gitleaks config, pre-commit hook and CI secret scan, Lab plan week 1-2 lab setup and secret guards, F2 Hardware fit (4 vCPU / 8 GB, 500 events/s), F7 Cost (EUR 0 licence)

### Community 39 - "Domain Docs Layout"
Cohesion: 0.38
Nodes (5): Domain docs (single-context), Domain Docs (agent guide), Single-context repo layout, Decision log (ADRs), ADR 0001 storage choice (planned)

### Community 40 - "Lab Time Server"
Cohesion: 0.29
Nodes (6): name, build, ports, restart, services, ntp

### Community 41 - "Evidence Check Fixes"
Cohesion: 0.24
Nodes (10): Evidence-check fixes from the 2026-11-23 audit, Reproducible triage calls, run_info() refuses uncommitted code, Condition fixes inputs (C1/C2 raw, C3/C4 normalised), triage_outputs table (append-only), ollama_client.py, output_schema.json, research-design.md (+2 more)

### Community 42 - "Grill-me Agent Config"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 43 - "Grill-with-docs Agent Config"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 44 - "Handoff Agent Config"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 45 - "Implement Agent Config"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 46 - "Implement-spec Agent Config"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 47 - "Setup Skills Agent Config"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 48 - "To-spec Agent Config"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 49 - "To-tickets Agent Config"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 50 - "Statistics and Fallback Claim"
Cohesion: 0.40
Nodes (6): Weaker fallback claim (report which criteria failed), Wilcoxon tests with technique-clustered bootstrap, Danho (KTH 2026): normalise alerts to one text form, H1: Normalised alert text lowers hallucination, H2: Structured playbooks raise steps_correct, RQ2 (grounding)

### Community 51 - "To Tickets Skill"
Cohesion: 0.40
Nodes (4): Vertical Slices / Tracer Bullets, Local Ticket / Issue Templates, To Tickets Skill, Tracer-bullet Vertical Slice Tickets

### Community 52 - "Code-review Agent Config"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 53 - "Codebase-design Agent Config"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 54 - "Diagnosing-bugs Agent Config"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 55 - "HITL Loop Script"
Cohesion: 0.83
Nodes (3): capture(), hitl-loop.template.sh script, step()

### Community 56 - "Domain-modeling Agent Config"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 57 - "Grilling Agent Config"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 58 - "TDD Agent Config"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 59 - "2x2 Triage Experiment"
Cohesion: 0.50
Nodes (4): 10-alert pilot (January), 2x2 triage experiment (C1-C4: raw/normalised x playbook), Schedule, pilot and fallbacks, Triage measures (grounded, hallucinated, steps_correct, severity_agree, unsafe)

### Community 60 - "app.py"
Cohesion: 0.18
Nodes (3): migrate(), health(), lifespan()

### Community 82 - "D11: Prototype agent (Fluent Bit 5.1.3) and inline detection path"
Cohesion: 0.25
Nodes (7): ingest_rejects table (migration 0005), POST /v1/events endpoint, Week 3 agent, normalisers and inline detection, Code track (normalize/, detect/, agent/, ui/, response/, eval/), W3 checkpoint: first real end-to-end alert (win_security_log_cleared), Project phases: Design, Lab setup, Ground truth, Pilot, Build, Freeze and measure, Writing, Defence, Fluent Bit winevtlog stall after Security log clear (3.7)

### Community 83 - "agent/ README"
Cohesion: 0.36
Nodes (6): install.sh script, agent/ README, Fluent Bit 5.1.3, On-disk buffer (500 MB cap, unlimited retries), Scheduled task: SIEM agent restart on log clear (event 1102), rsyslog on Kali (auth.log)

### Community 84 - "F5 Speed (MTTD, MTTA)"
Cohesion: 0.33
Nodes (5): Dahlberg 2025 (MTTD/MTTA reporting), F5 Speed (MTTD, MTTA), Clock checks, Lab chrony time server (lab/ntp/), Clock offset target under 1 s

### Community 85 - "Lab phase plan (Nov 2026 - Apr 2027)"
Cohesion: 0.23
Nodes (12): Lab phase plan (Nov 2026 - Apr 2027), Timeline (Oct 2026 - Jun 2027 defence), docs/ README (documentation index), Claim record, Rejected stronger claim (replace a commercial SIEM or SOC), Decision log and controlled-change record, Research design and pre-registration, F1 Install effort (+4 more)

### Community 87 - "triage_alert"
Cohesion: 0.21
Nodes (10): _inputs(), _ollama(), _output(), test_all_conditions_are_stored_in_database_and_results_file(), test_bad_output_is_kept_with_its_errors(), test_conditions_differ_only_in_alert_form_and_playbook(), test_linux_alert_names_host_and_time_in_both_forms(), test_repeating_a_stored_run_is_refused_before_the_model_is_called() (+2 more)

### Community 90 - "evaluator.py"
Cohesion: 0.23
Nodes (3): _eval(), _match_value(), _wildcard_regex()

### Community 92 - "matches"
Cohesion: 0.32
Nodes (10): matches(), rule(), test_exact_match_is_case_insensitive(), test_list_values_are_or(), test_modifiers(), test_not_and_missing_fields(), test_null_and_one_of(), test_regex_and_cidr() (+2 more)

### Community 93 - "test_rules.py"
Cohesion: 0.29
Nodes (5): load_rule(), _events(), _id(), test_negative_events_do_not_match(), test_positive_events_match()

### Community 94 - "normalise"
Cohesion: 0.32
Nodes (7): normalise(), sample(), test_auditd_record(), test_auth_log_line(), test_sysmon_process_creation(), test_unparseable_records_raise(), test_windows_security_log_cleared()

### Community 95 - "re"
Cohesion: 0.21
Nodes (6): test_buffering_survives_outages(), test_installer_fills_every_placeholder(), test_windows_channels_are_separate_inputs_and_restart_on_clear(), test_migrate_applies_only_missing_files(), test_migration_is_transactional_and_records_itself(), test_migrations_are_numbered_without_gaps()

### Community 98 - "Project README"
Cohesion: 0.25
Nodes (9): F6 Privacy (zero outbound connections), Ingest bound to UTM bridge100 address, Detection as code, Human in the loop response, MVP scope, Private local AI triage, Project README, Writing a rule workflow (+1 more)

### Community 99 - "check"
Cohesion: 0.24
Nodes (11): test_action_must_match_its_step(), test_action_step_must_be_in_steps(), test_good_output_passes(), test_invented_field_and_step(), test_no_playbook_condition(), test_no_playbook_condition_accepts_plain_list_numbers(), test_no_playbook_condition_flags_cited_action_step(), test_no_playbook_condition_still_flags_an_invented_playbook_id() (+3 more)

### Community 100 - "ollama_client.py"
Cohesion: 0.21
Nodes (4): git_commit(), ollama_version(), run_info(), main()

## Knowledge Gaps
- **100 isolated node(s):** `accessible-siem`, `Kali VM reused as Linux endpoint`, `Versions to pin before prereg-v1`, `VMware Fusion Pro`, `Definition of done` (+95 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 451 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **31 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PostgreSQL storage and SQL-compiled detection` connect `Storage Design Note` to `PostgreSQL Schema Migrations`, `Changelog and Audit Fixes`, `Evidence Check Fixes`, `app.py`, `evaluator.py`?**
  _High betweenness centrality (0.099) - this node is a cross-community bridge._
- **What connects `accessible-siem`, `Kali VM reused as Linux endpoint`, `Versions to pin before prereg-v1` to the rest of the system?**
  _100 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Lab Build and Attack Runs` be split into smaller, more focused modules?**
  _Cohesion score 0.05153153153153153 - nodes in this community are weakly interconnected._
- **Why does `D11: Prototype agent (Fluent Bit 5.1.3) and inline detection path` connect `D11: Prototype agent (Fluent Bit 5.1.3) and inline detection path` to `Fluent Bit Agent Installers`, `Storage Design Note`, `agent/ README`, `Lab phase plan (Nov 2026 - Apr 2027)`?**
  _High betweenness centrality (0.057) - this node is a cross-community bridge._
- **Should `normalise_text.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11827956989247312 - nodes in this community are weakly interconnected._
- **Should `Fluent Bit Agent Installers` be split into smaller, more focused modules?**
  _Cohesion score 0.10333333333333333 - nodes in this community are weakly interconnected._
- **Should `PostgreSQL Schema Migrations` be split into smaller, more focused modules?**
  _Cohesion score 0.06972789115646258 - nodes in this community are weakly interconnected._