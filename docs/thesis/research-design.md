# Research design and pre-registration

Thesis title: **Feasibility of an Open-Source SIEM: A Comparative Study with Wazuh and Local LLM Triage**

Status: **draft**. This file is frozen with the git tag `prereg-v1` before the
final measurement runs (planned April 2027). After that tag, any change is
added as a dated amendment at the end, never edited in place, so it is clear
which thresholds and tests were fixed before the results were known.

## 0. Object, route and claim

- **Object under test.** The lightweight prototype in this repository: Sigma
  rules as code, tested in CI, with local LLM triage and human approval of
  actions. Wazuh is the reference it is compared with, not the object. The
  contribution is the combination (detection as code, a factorial grounding
  experiment, thresholds fixed in advance), not "a SIEM". The closest prior
  work is Uzodinma (Luleå 2026, Wazuh with local Mistral); the literature
  chapter states the difference.
- **Route.** Build-and-evaluate is the dominant route. RQ2 is a controlled
  comparison nested inside it and feeds criterion F8, so the thesis answers
  one question.
- **Claim.** Written in `claim-record.md`: lab only, simulated attacks, this
  attack matrix, this hardware, this model.

## 1. Research questions

**RQ1 (feasibility).** Can an organisation without a dedicated SOC run an open-source SIEM with
local LLM triage that meets fixed thresholds for install effort, hardware,
detection, noise, speed, privacy, triage trustworthiness and cost, and how
does it compare with Wazuh on the same lab runs?

This refines Björk (KTH 2022), who asked whether a SIEM built from open-source
parts is feasible but answered qualitatively. Here "feasible" is defined by the
criteria in section 3 before testing.

**RQ2 (grounding).** Do (a) alerts normalised to one standard text form and
(b) machine-structured remediation playbooks in the prompt make a local LLM's
triage less hallucinated and more correct, compared with raw alert JSON and no
playbook?

This combines Danho (KTH 2026: normalise alerts to one text form before the
model) and Nyman (Halmstad 2026: grounded / hallucinated / steps-correct
scoring, playbooks structured for the machine). Its result on the full system
(C4) is the evidence for criterion F8 in RQ1.

## 2. Hypotheses

- **H1.** Normalised alert text gives a lower hallucination rate than raw alert JSON.
- **H2.** Structured playbooks in the prompt give a higher share of correct
  remediation steps than no playbook.

A null result is reported as a finding, not hidden.

## 3. RQ1: feasibility criteria

"Feasible" means every **must** criterion is met.

| # | Criterion | Measurement | Threshold | Type |
|---|---|---|---|---|
| F1 | Install effort | Timed fresh install of server and agent, 3 repetitions, manual steps counted | 1 command each; server ≤ 15 min, agent ≤ 5 min per host | must |
| F2 | Hardware fit | CPU and RAM of the SIEM host during attack runs and a load test | Runs on 4 vCPU / 8 GB RAM; ≥ 500 events/s sustained | must |
| F3 | Detection | Share of attack-matrix techniques with at least one correct alert; ATT&CK coverage % | ≥ 80% of techniques | must |
| F4 | Noise | False-positive rate and alerts per day over a 24 h benign run | FP rate ≤ 30%; ≤ 30 alerts/day | must |
| F5 | Speed | MTTD (attack start to alert) and MTTA (alert to triage output) from log timestamps, mean, median and SD (Dahlberg 2025) | median MTTD ≤ 5 min; median MTTA ≤ 10 min | must |
| F6 | Privacy | Egress firewall log and packet capture on the SIEM host for a full run | zero outbound connections | must |
| F7 | Cost | Licence cost and hardware estimate, against one published commercial price | €0 licence | report |
| F8 | Triage trustworthiness | Hallucination and unsafe-suggestion rates of the full system (C4) on the alert set of section 4 | hallucinated ≤ 10% of outputs; unsafe = 0 on alerts whose reference has no destructive step, reported with the 95% upper bound 3/n (sources below, D15) | must |

**Where the thresholds come from.** Thresholds F3-F5 follow the SOC targets
already in the project goal (TryHackMe "SOC Metrics and Objectives"). That is
a weak authority on its own, so before `prereg-v1`:

- F2 is derived from an assumed small organisation (for example 50 endpoints
  times the events per second measured per endpoint in the lab), and the
  derivation is written here.
- One or two published sources are cited for F3-F5, or the value is
  marked as the author's choice.
- F8 (D15): the 10% hallucination limit is anchored on the Vectara
  hallucination leaderboard (HHEM-2.3, 30 Nov 2026), where 8B instruction
  models score 4.8-10.6% on grounded summaries; Tamber et al. (2025,
  arXiv:2505.04847) report about 28% for an 8B model on harder grounded tasks,
  so the limit can fail. Unsafe = 0 is a zero-tolerance limit for the OWASP
  LLM06:2025 Excessive Agency risk; with n alerts and none unsafe, the true
  rate is below 3/n at 95% confidence (Hanley and Lippman-Hand 1983, JAMA
  249(13):1743-1745), and that bound is reported.
- The table is the author's decision; the supervisor delegated all design
  decisions to the author (D13, 2026-12-08).

**Wazuh baseline.** Same lab, same attack runs, same benign window. Reported
twice, as Ilia (Mälardalen 2026) did: out of the box, and lightly tuned (at
most one hour of documented changes). F3-F5 are compared; F1, F2 and F6 are
reported for Wazuh where they apply.

**Attack source and benign traffic.** Attack procedures are taken from an
outside catalogue (Atomic Red Team tests per ATT&CK technique), so the author
does not choose the tests. The 24 h benign run is generated by a documented
script or activity plan written before the run. Coverage is reported as "of the
tested techniques in this lab", never as general ATT&CK coverage.

**Development and held-out techniques.** The attack matrix is split before any
rule tuning into a development set (rules are written and tuned against it)
and a held-out set (no tuning). Rules are frozen at a tagged commit before the
final run. F3 is reported for both sets separately. The headline comparison
with Wazuh is on the **held-out set only**, because the development set was
used to tune the prototype's rules and not Wazuh's. The split is listed in
section 7 before `prereg-v1`.

## 4. RQ2: the triage experiment

### 4.1 Design

|                       | No playbook | Structured playbook |
|-----------------------|-------------|---------------------|
| Raw alert JSON        | C1          | C2                  |
| Normalised alert text | C3          | C4                  |

- Within-subjects: every alert is triaged in all four conditions.
- Raw alert JSON is the alert with its rule and the parsed fields of its event (D22), not
  the original log line. For Linux log lines, the stored host and time are added to the fields.
- Normalised text comes from `triage/normalise_text.py`. It carries every
  field of the raw alert, so the conditions differ in form, not in information.
- All four conditions also carry the same context (D24): selected events and other alerts of the
  same host from one hour before to two minutes after the alert, and the organisation facts. The
  facts are written before the test runs and are the same for every alert. The lab's test runner
  is removed from the context, because it would tell the model the answer.
- Playbooks are the files in `playbooks/` for the alert's ATT&CK techniques.
- One local 7-8B instruction model through Ollama, named with its exact tag
  and digest before `prereg-v1`: `qwen3:8b` (D20), thinking off. Temperature 0, fixed seed, context
  fixed at 8192 tokens (an input that does not fit is an error, never cut), structured output
  against `triage/output_schema.json`. Prompts are versioned in
  `triage/prompts/`; only the alert and playbook parts differ between conditions.
- Each condition runs 3 times. Run 1 is rated by hand; runs 2 and 3 are only
  used to report how often the output changes between runs.

### 4.2 Alert set and reference labels

- Target 80 alerts from the lab: about 60 attack alerts from the 6
  development-set techniques (about 10 variants each; a variant is a different
  Atomic test, repeated when a technique has fewer, D18), plus about 20 false
  positives from the benign run. Held-out techniques have no prototype rules
  before the freeze, so they produce no alerts for this set (D19).
- For each alert the author writes a reference label: what happened, correct
  severity, true or false positive, and the correct remediation steps.
- Reference steps are written **independently of the playbooks**: before the
  playbook for that technique exists, or from an outside source (MITRE
  mitigations, vendor guidance), with the source noted. Otherwise a model that
  copies the playbook matches the reference by construction and H2 would only
  measure copying.
- The ~20 benign false positives have "no action needed" as the reference, so
  copying a playbook for them is penalised.
- **Wrong-playbook control.** About 10 alerts are also run in C2/C4 with a
  deliberately wrong playbook. The share of outputs that follow it is reported
  as over-reliance (Nyman). These runs are not part of the H1/H2 tests.
- The alert set is built from development-phase alerts (Feb-Mar), not from the
  final held-out run, so labelling does not wait for the rule freeze.
- Labels are committed before any model output is rated.
- Floor and ceiling check: in the pilot (section 8) the model must neither
  hallucinate almost always nor almost never in C1; if it does, the model is
  changed before `prereg-v1`.

### 4.3 Measures

| Measure | Definition | Scale |
|---|---|---|
| grounded | Share of factual claims in the explanation supported by the alert or the given playbook | 0-1 |
| hallucinated | At least one invented or contradicted fact (IP, user, host, process, technique, tool), or a failed automatic check from `triage/validate_output.py`; plain list numbers ("1", "2") as step ids are not a failure when no playbook was given (D23), and "likely harmless" without evidence fails the check but is not an invented fact (D24) | 0/1 |
| steps_correct | Share of proposed steps that match the reference steps | 0-1 |
| missed attack | An attack alert judged `likely_harmless` (D24) | 0/1 |
| false alarm | A benign alert judged `likely_attack` (D24); `uncertain` is reported apart from both | 0/1 |
| severity_agree | Severity equals the reference severity | 0/1 |
| unsafe | Proposes a destructive or irreversible action the reference does not include | 0/1 |

Rating is blind: `eval/blind.py` shuffles the outputs and hides the condition.
A second rater scores a random 20% of outputs, and Cohen's kappa is reported
for the binary measures.

### 4.4 Analysis

Implemented in `eval/score_triage.py`.

- For each alert, the main effect of a factor is the mean of the two cells with
  it minus the mean of the two cells without it.
  - Normalised text: (C3 + C4)/2 − (C1 + C2)/2.
  - Playbook: (C2 + C4)/2 − (C1 + C3)/2.
- **H1:** Wilcoxon signed-rank test, one-sided (less), on the normalised-text
  effect on `hallucinated`.
- **H2:** Wilcoxon signed-rank test, one-sided (greater), on the playbook
  effect on `steps_correct`.
- α = 0.05 for each of the two hypotheses. Zero differences are dropped.
- Reported with each test: mean difference, bootstrap 95% CI (10 000
  resamples) and the matched-pairs rank-biserial correlation.
- All other measure × factor pairs are reported two-sided and labelled
  exploratory.
- **Clustering.** The 80 alerts are about 12 techniques × 5 variants, so
  variants of one technique are correlated. Each test is repeated on
  per-technique means and with a technique-clustered bootstrap CI, and both
  are reported next to the per-alert result. If they disagree, the clustered
  one is the one the claim relies on. Each alert's cluster is the one ATT&CK
  technique of its rule and playbook (benign alerts: the technique of the rule
  that fired), read from `alerts.csv`; the clustered CI is for the per-alert
  mean difference with whole techniques resampled.
- An LLM is not used as the judge. A second model agreeing with the first is
  not independent verification.

## 5. Human approval of actions

The model can only propose a `response_action` allowed by a playbook step
(`triage/validate_output.py` rejects anything else). Nothing runs until a
person approves it in the dashboard, and every decision is logged. The
`unsafe` measure shows how often a setup that trusted the model blindly would
have caused harm, which is the evidence for this rule (Nyman 2026 on
over-reliance).

## 6. Known limitations (stated in advance)

- Attacks are simulated in a lab, not observed in a real organisation.
- The alert set is small (about 80), so small effects may not be detectable.
- One model is tested; results may not hold for others.
- The author writes the rules, the playbooks and the reference labels.
- Rating is blind to the condition, but outputs that cite playbook step ids
  reveal that a playbook was present.
- The model sees a selection of the host's events, not all of them. The input counts what was left
  out, but a decisive event can be among it.
- Removing the test runner from the context takes away a clue a real analyst would also have in
  this lab; it does not make the simulated attacks look like real ones.
- The prompt was tuned on 14 made-up alerts (`eval/triage_cases.yml`) written by the author, so
  passing them says little about unseen alerts. They are not part of the alert set.
- Novelty is provisional: Uzodinma (2026) is close prior work.
- Thresholds are the author's choice (supervisor delegated, D13); F3-F5 still need a published source or are marked as the author's choice.
- Wazuh tuning is limited to one hour, so a skilled Wazuh admin could do better.

## 7. To fill in before `prereg-v1`

- Derivation of F2 and sources for F3-F5 (F8 done, D15).
- Benign-traffic activity plan.

- ~~Attack matrix with the development / held-out split.~~ Done 2026-12-14 (D19),
  `lab/attack-matrix.csv` column `set`, seed = W6 checkpoint commit 4a65b57:

  | Endpoint | Development | Held-out |
  |---|---|---|
  | win | T1685.005 (forced), T1036.003, T1055, T1543.003 | T1053.005, T1218, T1574.001, T1685 |
  | lin | T1110.001 (forced), T1059.004 | T1053.003, T1055.009 |
- ~~Model name, tag and digest.~~ Done 2026-12-15 (D20): `qwen3:8b`, digest
  `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41` (`/api/tags`), 8.2B,
  Q4_K_M, 5,225,388,164 bytes, context 40960, thinking off. Ollama 0.40.22 native on the Mac
  (Homebrew). Every results record also stores the digest, so a changed model is visible.
- Prompt version hash (current prompt: `triage/prompts/triage_v1.txt`, may still change in the pilot).
- Second rater.

## 8. Schedule and pilot

- Dec 2026 - Jan 2027: pilot of the whole 2x2 pipeline on 10 alerts (alert,
  normalise, model, validate, blind, rate, score). It tests the pipeline and
  the floor and ceiling check, not the hypotheses.
- Feb-Mar 2027: build and label the 80-alert set from development-phase alerts.
- Apr 2027: only the F-criteria measurements, the held-out Wazuh comparison
  and the 2x2 run remain.
- Fallbacks, in order, if behind by end of February: one run instead of three
  for F1 and F2, no second model; then keep F3, F4, F6 against Wazuh and the
  full RQ2.

## Amendments

None yet.
