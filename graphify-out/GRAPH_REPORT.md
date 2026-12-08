# Graph Report - Feasibility-of-an-Open-Source-SIEM  (2026-12-08)

## Corpus Check
- 23 files · ~54,919 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1029 nodes · 1676 edges · 83 communities (64 shown, 19 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 69 edges (avg confidence: 0.85)
- Token cost: 78,580 input · 0 output

## Community Hubs (Navigation)
- Triage Scoring and H2
- Sigma Rule Evaluator
- Lab Phase Weekly Plan
- PostgreSQL Schema Migrations
- CI Pipeline
- Defendability Review Fixes
- Ollama Triage Client
- Docker Compose Stack
- Sigma Rule Evaluator
- Module Design Vocabulary
- Alert Text Normaliser Tests
- Lab Build and Ground Truth
- Lab Build and Ground Truth
- Security Log Cleared Rule
- Lab Build and Ground Truth
- Playbook Loader
- PostgreSQL Storage Design
- Ingest API
- ADR and Glossary Formats
- Ingest API Tests
- Code Review Skill
- Issue Tracker Backends
- Bug Diagnosis Skill
- Triage Output Validation Tests
- Thesis Claim Record
- Arm64 Auditd Rules
- Brute Force Playbook
- T1685.005 Playbook
- Playbook Coverage Tests
- Implement Spec Skill
- GitHub Issue Tracker Rules
- Database Migrations
- Sigma Rule Linting
- Decision Log D1-D7
- PostgreSQL Storage Design
- Ingest API
- Claude Code Toolkit
- Test Database Fixture
- Lab Build and Ground Truth
- SQL-Compiled Detection Plan
- Linux Agent Installer
- Fluent Bit Agent Design
- Domain Docs and ADRs
- Lab Build and Ground Truth
- YAML Lint Config
- Grilling Skills
- NTP Time Server
- Agent Template Tests
- Fluent Bit Agent Design
- Skill Agent Metadata
- Skill Agent Metadata
- Skill Agent Metadata
- Skill Agent Metadata
- Skill Agent Metadata
- Skill Agent Metadata
- Skill Agent Metadata
- Skill Agent Metadata
- 2x2 Triage Conditions
- Fluent Bit Agent Design
- Skill Agent Metadata
- Skill Agent Metadata
- Skill Agent Metadata
- HITL Loop Script
- Skill Agent Metadata
- Skill Agent Metadata
- Skill Agent Metadata
- Ingest Rejects Table
- Pilot and Schedule Risk
- Graphify Stale Hook
- Fallback Ladder
- Hostile Questions
- Premortem
- AI Use Record
- Python Package Config

## God Nodes (most connected - your core abstractions)
1. `Lab phase plan (Nov 2026 - Apr 2027)` - 27 edges
2. `lab/wazuh: Wazuh baseline (W4)` - 23 edges
3. `Thesis plan (Option C)` - 22 edges
4. `Lab build guide` - 21 edges
5. `matches()` - 19 edges
6. `PostgreSQL storage and SQL-compiled detection` - 18 edges
7. `Codebase Design Skill` - 16 edges
8. `Decision log` - 16 edges
9. `normalise()` - 15 edges
10. `RQ1 feasibility scorecard (F1-F8)` - 15 edges

## Surprising Connections (you probably didn't know these)
- `Human in the loop response` --semantically_similar_to--> `Human approval of actions`  [INFERRED] [semantically similar]
  README.md → docs/thesis/research-design.md
- `Destructive steps require approval` --semantically_similar_to--> `Human approval of actions`  [INFERRED] [semantically similar]
  playbooks/README.md → docs/thesis/research-design.md
- `Where the evidence comes from` --references--> `clustered_test()`  [INFERRED]
  docs/thesis/claim-record.md → eval/score_triage.py
- `Technique-clustered robustness check` --references--> `clustered_test()`  [INFERRED]
  docs/thesis/research-design.md → eval/score_triage.py
- `Technique-clustered robustness check` --references--> `load_techniques()`  [INFERRED]
  docs/thesis/research-design.md → eval/score_triage.py

## Import Cycles
- 2-file cycle: `normalize/__init__.py -> normalize/linux.py -> normalize/__init__.py`
- 2-file cycle: `normalize/__init__.py -> normalize/windows.py -> normalize/__init__.py`

## Hyperedges (group relationships)
- **Spec chain publishing to issue tracker** — _claude_skills_setup_matt_pocock_skills_skill_setup_matt_pocock_skills, _claude_skills_to_spec_skill_to_spec, _claude_skills_to_tickets_skill_to_tickets, claude_issue_tracker [EXTRACTED 1.00]
- **Deep Module Vocabulary** — _claude_skills_codebase_design_skill_module, _claude_skills_codebase_design_skill_interface, _claude_skills_codebase_design_skill_depth, _claude_skills_codebase_design_skill_seam, _claude_skills_codebase_design_skill_adapter, _claude_skills_codebase_design_skill_leverage, _claude_skills_codebase_design_skill_locality [EXTRACTED 1.00]
- **Event pipeline: agent ships, ingest normalises, detects and stores** — ingest_readme_post_v1_events, normalize_readme_server_side_normalisers, docs_design_postgresql_storage_events_table, docs_design_postgresql_storage_alerts_table, changelog_ingest_rejects_table [EXTRACTED 1.00]
- **Safeguards against H2 circularity** — docs_thesis_research_design_reference_labels, docs_thesis_research_design_wrong_playbook_control, docs_thesis_research_design_benign_run_24h, docs_thesis_defendability_review_fix3_h2_circularity [EXTRACTED 1.00]
- **Agent-to-alert inline detection path (D11)** — agent_readme_fluent_bit_5_1_3, changelog_post_v1_events, detect_evaluator, docs_design_postgresql_storage_events_table, docs_design_postgresql_storage_alerts_table, docs_thesis_decision_log_d11 [EXTRACTED 1.00]
- **24 GB Mac resource constraints shaping the lab** — docs_thesis_decision_log_d8, docs_thesis_decision_log_d9, docs_thesis_decision_log_d10, docs_lab_phase_plan_p1_server_is_docker_desktop_on_the_mac, docs_lab_phase_plan_p2_one_siem_per_pass, docs_lab_phase_plan_p3_ollama_native_triage_as_replay [EXTRACTED 1.00]
- **RQ2 2x2 grounding experiment design** — docs_project_source_thesis_plan_rq2_grounding_experiment, docs_project_source_thesis_plan_h1_normalisation, docs_project_source_thesis_plan_h2_structured_playbooks, docs_project_source_thesis_plan_normalised_alert_text, docs_project_source_thesis_plan_machine_structured_playbooks [EXTRACTED 1.00]
- **Spec-to-Implementation Pipeline** — _claude_skills_setup_matt_pocock_skills_skill_setup_matt_pocock_skills, _claude_skills_to_spec_skill_to_spec, _claude_skills_to_tickets_skill_to_tickets, _claude_skills_implement_spec_skill_implement_spec, _claude_skills_code_review_skill_code_review [EXTRACTED 1.00]
- **Related work chapter sources (thesis outline)** — docs_project_related_work_related_theses_top5_bjork_2022, docs_project_related_work_related_theses_top5_dahlberg_2025, docs_project_related_work_related_theses_top5_danho_2026, docs_project_related_work_related_theses_top5_nyman_2026, docs_project_related_work_related_theses_top5_ilia_2026 [EXTRACTED 1.00]
- **Atomic run to matched alert flow** — docs_lab_build_guide_atomic_red_team, docs_lab_build_guide_run_atomic_ps1, docs_lab_build_guide_ground_truth_log, docs_lab_build_guide_alert_matching_rule [INFERRED 0.85]
- **Reproducible, append-only triage records** — triage_readme_ollama_client_py, docs_design_postgresql_storage_triage_outputs_table, changelog_reproducible_triage_calls, changelog_run_info_allow_dirty [INFERRED 0.85]
- **Technique-clustered scoring flow** — eval_readme_alerts_csv, eval_score_triage_load_techniques, eval_score_triage_clustered_test, docs_thesis_research_design_technique_clustering [INFERRED 0.85]
- **Issue Tracker Backends** — _claude_skills_setup_matt_pocock_skills_issue_tracker_github_issue_tracker_github, _claude_skills_setup_matt_pocock_skills_issue_tracker_gitlab_issue_tracker_gitlab, _claude_skills_setup_matt_pocock_skills_issue_tracker_local_issue_tracker_local [INFERRED 0.95]

## Communities (83 total, 19 thin omitted)

### Community 0 - "Triage Scoring and H2"
Cohesion: 0.08
Nodes (31): Danho (KTH 2026), H2 playbooks raise correct steps, Nyman (Halmstad 2026), Reference labels, RQ2 grounding experiment, Wilcoxon signed-rank analysis with bootstrap CI, blind(), main() (+23 more)

### Community 1 - "Sigma Rule Evaluator"
Cohesion: 0.08
Nodes (24): applies(), condition_fields(), walk(), DeployedRule, _raise_alert(), register_rules(), _reject(), store_batch() (+16 more)

### Community 2 - "Lab Phase Weekly Plan"
Cohesion: 0.05
Nodes (48): gitleaks config, pre-commit hook and CI secret scan, Knowledge graph and clustered scoring, Lab plan week 1-2 lab setup and secret guards, score_triage (technique-clustered bootstrap), 10-alert pilot (January), 2x2 triage experiment (C1-C4), lab/attack-matrix.csv, Code track (+40 more)

### Community 3 - "PostgreSQL Schema Migrations"
Cohesion: 0.07
Nodes (28): playbook_steps, playbooks, rules, rules_enabled_idx, schema_migrations, alert_events, alert_events_event_idx, alerts (+20 more)

### Community 4 - "CI Pipeline"
Cohesion: 0.05
Nodes (47): env, ATTACK_DATA_BASE, ATTACK_VERSION, GITLEAKS_SHA256, GITLEAKS_VERSION, POSTGRES_PASSWORD, POSTGRES_USER, SIGMA_ATTACK_DATA (+39 more)

### Community 5 - "Defendability Review Fixes"
Cohesion: 0.05
Nodes (36): What would reopen the claim, Defendability review against the Student's Guide, Nordstrom and Wideen (Sigma rule evasion), Clim & Aldrigo, Student's Guide to Research Projects, Atomic Red Team, 24 h benign run, Bjork (KTH 2022), Dahlberg 2025 (+28 more)

### Community 6 - "Ollama Triage Client"
Cohesion: 0.11
Nodes (17): _client(), info(), prompt(), test_missing_model_raises(), test_non_json_output_is_kept_not_dropped(), test_request_fixes_temperature_seed_and_schema(), test_run_info_collects_digest_and_version(), test_run_info_refuses_dirty_tree() (+9 more)

### Community 7 - "Docker Compose Stack"
Cohesion: 0.06
Nodes (38): context, dockerfile, postgres, DATABASE_URL, INGEST_TOKEN, POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER (+30 more)

### Community 8 - "Sigma Rule Evaluator"
Cohesion: 0.10
Nodes (18): _eval(), load_rule(), _match_value(), matches(), _wildcard_regex(), rule(), test_exact_match_is_case_insensitive(), test_list_values_are_or() (+10 more)

### Community 9 - "Module Design Vocabulary"
Cohesion: 0.10
Nodes (23): Parallel Review Sub-agents, Deepening (guide), Dependency Categories, In-process Dependency, Local-substitutable Dependency, Ports & Adapters (remote but owned), True External Dependency (Mock), Compare by Depth, Locality, Seam Placement (+15 more)

### Community 10 - "Alert Text Normaliser Tests"
Cohesion: 0.21
Nodes (11): test_deterministic_and_order_independent(), test_empty_and_list_fields_keep_the_raw_facts(), test_known_fields_are_labelled_with_their_source(), test_nested_ecs_fields(), test_no_event_value_is_lost(), flatten(), get_field(), normalise() (+3 more)

### Community 11 - "Lab Build and Ground Truth"
Cohesion: 0.13
Nodes (19): Ollama native on the Mac (Metal GPU), Project overview, Detection as code (Sigma in Git, CI-tested), Private local LLM triage (no data leaves the network), Related theses: top 5 master's, Ghaffarzadegan 2026: AutoSigma CTI-derived Sigma rules, Lundberg & Garbrant 2026: LLM-assisted SOC alert analysis, MORDOR 2019 labelled dataset (+11 more)

### Community 12 - "Lab Build and Ground Truth"
Cohesion: 0.15
Nodes (19): Lab build guide, Alert matching rule (same host, technique, 15 min window), Atomic Red Team / Invoke-AtomicRedTeam, 24 h benign run with activity plan, Chrony time sync across lab VMs, F6 privacy egress packet capture, Ground-truth log (ground-truth.csv), Isolated lab network (no internet during runs) (+11 more)

### Community 13 - "Security Log Cleared Rule"
Cohesion: 0.11
Nodes (18): author, date, description, detection, condition, selection, falsepositives, id (+10 more)

### Community 14 - "Lab Build and Ground Truth"
Cohesion: 0.21
Nodes (18): Human in the loop (approval before any response), Björk 2022: Feasibility to implement a SIEM based on open-source applications, Nyman 2026: Preparing CSOC SOPs for RAG-based decision support, SOAR-lite semi-automated response, Thesis plan (Option C), F8 triage trustworthiness, Fallbacks if behind by end of February, H2: structured playbooks raise correct steps (+10 more)

### Community 15 - "Playbook Loader"
Cohesion: 0.19
Nodes (9): load(), load_all(), playbook_files(), problems(), steps_by_id(), output_schema.json, research-design.md, triage/ README (+1 more)

### Community 16 - "PostgreSQL Storage Design"
Cohesion: 0.14
Nodes (16): Remaining fixes from the 2026-11-23 audit, Changelog, db/migrate.py startup migrations, Evidence-check fixes from the 2026-11-23 audit, Lab build guide for Apple-silicon Mac, Migration 0006 (approval tied to alert technique playbook), PostgreSQL schema and storage design, Project overview and changelog (+8 more)

### Community 17 - "Ingest API"
Cohesion: 0.17
Nodes (4): git_commit(), health(), lifespan(), test_git_commit_reads_this_checkout()

### Community 18 - "ADR and Glossary Formats"
Cohesion: 0.16
Nodes (11): ADR Format, Sequential ADR Numbering (docs/adr/NNNN-slug.md), GLOSSARY.md Format, GLOSSARY-MAP.md (multi-context), Challenge Terms Against Glossary, Domain Modeling Skill, Lazy Creation of GLOSSARY.md and docs/adr/, Offer ADRs Sparingly (+3 more)

### Community 19 - "Ingest API Tests"
Cohesion: 0.23
Nodes (8): client(), _query(), test_bad_token_is_refused(), test_record_the_database_refuses_does_not_block_the_batch(), test_rules_are_registered_once_across_restarts(), test_security_log_cleared_raises_alert(), test_unparseable_record_goes_to_rejects(), _windows()

### Community 20 - "Code Review Skill"
Cohesion: 0.21
Nodes (12): Code Review Skill, Fixed Point (diff base), Spec Axis, Standards Axis, Implement Skill, TDD Anti-patterns (implementation-coupled, tautological, horizontal slicing), Rules of the Loop (red before green, refactor in review), TDD Skill (+4 more)

### Community 21 - "Issue Tracker Backends"
Cohesion: 0.23
Nodes (14): Issue Tracker: GitHub (gh CLI), GitHub Native Issue Dependencies (blocking), PRs as a Request Surface Flag, Wayfinding Operations (GitHub), Issue Tracker: GitLab (glab CLI), GitLab Native Blocking Link, Wayfinding Operations (GitLab), Issue Tracker: Local Markdown (.scratch/) (+6 more)

### Community 22 - "Bug Diagnosis Skill"
Cohesion: 0.15
Nodes (10): Diagnosing Bugs Skill, HITL Loop Script (scripts/hitl-loop.template.sh), Phase 2: Reproduce + Minimise, Phase 3: Ranked Falsifiable Hypotheses, Phase 4: Instrument (tagged debug logs), Phase 5: Fix + Regression Test, Phase 6: Cleanup, Redact Secrets (+2 more)

### Community 23 - "Triage Output Validation Tests"
Cohesion: 0.31
Nodes (8): test_action_must_match_its_step(), test_action_step_must_be_in_steps(), test_good_output_passes(), test_invented_field_and_step(), test_no_playbook_condition(), test_no_playbook_condition_flags_cited_action_step(), test_schema_violation(), check()

### Community 24 - "Thesis Claim Record"
Cohesion: 0.22
Nodes (7): Claim record, Where the evidence comes from, Residual uncertainty, H1 normalised text lowers hallucination, prereg-v1 freeze tag, Research design and pre-registration, Triage measures (grounded, hallucinated, steps_correct, severity_agree, unsafe)

### Community 25 - "Arm64 Auditd Rules"
Cohesion: 0.24
Nodes (6): convert(), convert_line(), main(), test_convert_keeps_line_count_plus_header(), test_convert_line(), test_rule_with_only_missing_syscalls_is_commented_out()

### Community 26 - "Brute Force Playbook"
Cohesion: 0.15
Nodes (12): attack_version, false_positive_hints, indicators, steps, action, destructive, id, phase (+4 more)

### Community 27 - "T1685.005 Playbook"
Cohesion: 0.15
Nodes (12): attack_version, false_positive_hints, indicators, steps, action, destructive, id, phase (+4 more)

### Community 28 - "Playbook Coverage Tests"
Cohesion: 0.20
Nodes (5): test_attack_tags(), test_every_rule_technique_has_a_playbook(), test_playbook_valid(), test_step_id_rules(), attack_tags()

### Community 29 - "Implement Spec Skill"
Cohesion: 0.20
Nodes (10): Implement Spec Skill, Implementer Subagent (worktree per ticket), Integration Branch, Merger Subagent, Ticket Task Graph, Vertical Slices / Tracer Bullets, Blocking Edges, Local Ticket / Issue Templates (+2 more)

### Community 30 - "GitHub Issue Tracker Rules"
Cohesion: 0.18
Nodes (7): ready-for-agent Label, Spec Template (problem, solution, user stories, decisions, testing, scope), To Spec Skill, Issue tracker (GitHub Issues), Issue tracker: GitHub, Native GitHub issue dependencies for blocking, Wayfinder map issue with child tickets

### Community 31 - "Database Migrations"
Cohesion: 0.22
Nodes (4): migrate(), test_migrate_applies_only_missing_files(), test_migration_is_transactional_and_records_itself(), test_migrations_are_numbered_without_gaps()

### Community 32 - "Sigma Rule Linting"
Cohesion: 0.20
Nodes (3): main(), rule_files(), detect/: Sigma detection engine

### Community 33 - "Decision Log D1-D7"
Cohesion: 0.27
Nodes (4): Claim record decision log defendability review, claim-record.md, Decision log, research-design.md

### Community 34 - "PostgreSQL Storage Design"
Cohesion: 0.29
Nodes (10): alerts / alert_events tables, detect.watermarks (dropped in 0006), events table (JSONB fields), F2 load test on this schema, PostgreSQL as the single store, PostgreSQL storage and SQL-compiled detection, pySigma-backend-sqlite, RSigma (+2 more)

### Community 36 - "Claude Code Toolkit"
Cohesion: 0.33
Nodes (8): agent-skills plugin (addyosmani), Claude Code toolkit, diagnosing-bugs skill, graphify knowledge graph, graphify-stale Stop hook, ponytail plugin, /ponytail-review, tdd skill

### Community 38 - "Lab Build and Ground Truth"
Cohesion: 0.28
Nodes (8): Danho 2026: Classification of security alerts using LLM embeddings, Project brief (snapshot), Definition of done, ECS-like normalized event schema, Proposed pipeline architecture, SOC metrics targets (MTTD/MTTA/MTTR, TryHackMe), H1: normalised text reduces hallucination, Deterministic normalised alert text

### Community 39 - "SQL-Compiled Detection Plan"
Cohesion: 0.22
Nodes (6): GET /health endpoint, FastAPI ingest service, fastapi==0.142.2 / uvicorn==0.54.0, psycopg[binary]==3.3.9, pysigma==1.5.1, Dev tooling (pytest, httpx, ruff, yamllint, jsonschema, scipy)

### Community 40 - "Linux Agent Installer"
Cohesion: 0.36
Nodes (6): install.sh script, agent/ README, Fluent Bit 5.1.3, On-disk buffer (500 MB cap, unlimited retries), Scheduled task: SIEM agent restart on log clear (event 1102), rsyslog on Kali (auth.log)

### Community 41 - "Fluent Bit Agent Design"
Cohesion: 0.29
Nodes (6): ingest_rejects table (migration 0005), POST /v1/events endpoint, Repository scaffold, Week 3 agent, normalisers and inline detection, Sigma rule win_security_log_cleared, W3 checkpoint: one real end-to-end alert

### Community 42 - "Domain Docs and ADRs"
Cohesion: 0.32
Nodes (6): Domain docs (single-context), Domain Docs (agent guide), Single-context repo layout, Decision log (ADRs), ADR 0001 storage choice (planned), docs/ index

### Community 43 - "Lab Build and Ground Truth"
Cohesion: 0.32
Nodes (7): Runnability check before detection, Danielsson & Melin 2026: Extending an open-source SIEM with automated testing, Nordström & Widéen 2025: Transformer-based Sigma rule evasion detection, Development / held-out technique split, Pre-registration of thresholds and analysis, RQ1 feasibility scorecard (F1-F8), Wazuh baseline (default and lightly tuned)

### Community 44 - "YAML Lint Config"
Cohesion: 0.25
Nodes (7): extends, max, rules, document-start, line-length, truthy, check-keys

### Community 45 - "Grilling Skills"
Cohesion: 0.38
Nodes (6): Grill Me Skill, Grill With Docs Skill, Design Tree, Decision Frontier (rounds), Grilling Skill, User-invoked skills

### Community 46 - "NTP Time Server"
Cohesion: 0.29
Nodes (6): name, build, ports, restart, services, ntp

### Community 47 - "Agent Template Tests"
Cohesion: 0.48
Nodes (3): test_buffering_survives_outages(), test_installer_fills_every_placeholder(), test_windows_channels_are_separate_inputs_and_restart_on_clear()

### Community 48 - "Fluent Bit Agent Design"
Cohesion: 0.33
Nodes (5): Bearer token auth (INGEST_TOKEN), approvals table, audit_log table (append-only, siem.actor), rules, playbooks, playbook_steps tables, Human approval of proposed actions

### Community 49 - "Skill Agent Metadata"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 50 - "Skill Agent Metadata"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 51 - "Skill Agent Metadata"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 52 - "Skill Agent Metadata"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 53 - "Skill Agent Metadata"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 54 - "Skill Agent Metadata"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 55 - "Skill Agent Metadata"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 56 - "Skill Agent Metadata"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 57 - "2x2 Triage Conditions"
Cohesion: 0.40
Nodes (6): C1 raw JSON, no playbook, C2 raw JSON + playbook, C3 normalised text, no playbook, C4 normalised text + playbook, 2x2 triage design (C1-C4), Remediation playbooks

### Community 58 - "Fluent Bit Agent Design"
Cohesion: 0.40
Nodes (4): linux.py (auditd and auth.log), NormaliseError, Server-side normalisers (native Sigma field names, no ECS), windows.py (Security and Sysmon event XML)

### Community 59 - "Skill Agent Metadata"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 60 - "Skill Agent Metadata"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 61 - "Skill Agent Metadata"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 62 - "HITL Loop Script"
Cohesion: 0.83
Nodes (3): capture(), hitl-loop.template.sh script, step()

### Community 63 - "Skill Agent Metadata"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 64 - "Skill Agent Metadata"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 65 - "Skill Agent Metadata"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

## Knowledge Gaps
- **96 isolated node(s):** `accessible-siem`, `Kali VM reused as Linux endpoint`, `Versions to pin before prereg-v1`, `VMware Fusion Pro`, `Definition of done` (+91 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 379 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **19 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PostgreSQL storage and SQL-compiled detection` connect `PostgreSQL Storage Design` to `PostgreSQL Schema Migrations`, `Sigma Rule Evaluator`, `Fluent Bit Agent Design`, `PostgreSQL Storage Design`, `Ingest API`, `Fluent Bit Agent Design`?**
  _High betweenness centrality (0.169) - this node is a cross-community bridge._
- **What connects `accessible-siem`, `Kali VM reused as Linux endpoint`, `Versions to pin before prereg-v1` to the rest of the system?**
  _96 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Triage Scoring and H2` be split into smaller, more focused modules?**
  _Cohesion score 0.07878787878787878 - nodes in this community are weakly interconnected._
- **Why does `Project overview` connect `Lab Build and Ground Truth` to `Lab Build and Ground Truth`, `Domain Docs and ADRs`, `Lab Build and Ground Truth`, `Lab Build and Ground Truth`, `Lab Build and Ground Truth`?**
  _High betweenness centrality (0.166) - this node is a cross-community bridge._
- **Should `Sigma Rule Evaluator` be split into smaller, more focused modules?**
  _Cohesion score 0.08013468013468013 - nodes in this community are weakly interconnected._
- **Why does `docs/ index` connect `Domain Docs and ADRs` to `Lab Build and Ground Truth`, `Lab Build and Ground Truth`?**
  _High betweenness centrality (0.159) - this node is a cross-community bridge._
- **Should `Lab Phase Weekly Plan` be split into smaller, more focused modules?**
  _Cohesion score 0.05333333333333334 - nodes in this community are weakly interconnected._