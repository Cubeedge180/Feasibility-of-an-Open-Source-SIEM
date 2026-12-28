# triage/

Local LLM triage through Ollama. Each alert gets an explanation, a severity, a
true/false-positive assessment, remediation steps and at most one proposed
response action, as JSON matching [output_schema.json](output_schema.json).

- `normalise_text.py`: turns an alert into one standard text form (experiment
  conditions C3 and C4). Deterministic code, no model.
- `playbooks.py`: loads and checks the playbooks in [../playbooks/](../playbooks/)
  (conditions C2 and C4).
- `validate_output.py`: schema check plus the automatic grounding checks (cited
  fields exist in the alert, cited step ids exist in the given playbooks, the
  proposed action is allowed by a cited step).
- `ollama_client.py`: one triage call to the local Ollama model. Always
  temperature 0, a fixed seed and structured output against the schema; each
  result record stores model tag + digest, Ollama version, prompt file SHA-256,
  seed, context size, condition, run, git commit, the exact input text with its SHA-256, and latency.
  `run_info()` refuses a tree with uncommitted changes unless `allow_dirty=True` (pilot only).
  The caller passes the `httpx.Client`; give it a long timeout (for example
  `httpx.Client(base_url=..., timeout=300)`), since httpx's 5 s default times out on a 7-8B model.
- `prompts/`: the system prompt, the same in all four conditions. A changed prompt is a new file,
  so old results keep their hash. `triage_v2.txt` is current; the W10 results used `triage_v1.txt`.
- `context.py`: what else happened on the same host from one hour before the alert to two minutes
  after it. Equal events are merged with a count, rare programs and the same user come first, and
  the model is told how many events of each type were left out.
- `facts.example.yml`: copy it to `lab-local/facts.yml` (git-ignored) and write down facts about
  the organisation, such as who the administrators are and when maintenance happens. The facts are
  part of the saved model input, so do not write secrets or addresses there.
- `run.py`: triages one stored alert in the chosen conditions and saves each output to
  `<out_dir>/outputs.jsonl` and to the `triage_outputs` table. It refuses uncommitted code and
  a run that is already stored.
- `watch.py`: triages new alerts by itself (see below).

## Triage one stored alert (Mac)

Ollama runs natively and listens on localhost only (D22). Check, then start the database (the
ingest service and the VMs are not needed):

```bash
lsof -nP -iTCP:11434 -sTCP:LISTEN     # must show 127.0.0.1:11434
docker compose up -d --wait postgres
docker compose exec -T postgres psql -U siem -d siem -c "SELECT a.alert_id, a.created_at, a.host, a.technique_ids, r.title FROM alerts a JOIN rules r USING (rule_version_id) ORDER BY 1 DESC LIMIT 20"
set -a; . ./.env; set +a              # POSTGRES_PASSWORD, POSTGRES_PORT
python -m triage.run <alert_id> eval/results/<run_id> --runs 2
```

`--conditions C4` limits the run to one condition.

In the experiment the lab's own test runner is hidden from the context, because it would give the
answer away. Live triage hides nothing.

## Triage new alerts automatically (Mac)

```bash
set -a; . ./.env; set +a
python -m triage.watch                # Ctrl-C stops it
docker compose exec -T postgres psql -U siem -d siem -c "SELECT * FROM alert_queue"
```

An alert is triaged two minutes after its latest event, at most ten minutes after it was created,
worst severity first. After three failures an alert is skipped until the command is restarted.

`alert_queue` lists the open alerts with the model's verdict: `likely_attack`, `likely_harmless` or
`uncertain`. "Likely harmless" lowers the priority to low, but only when code finds a basis for it:

- For an alert of medium severity or higher, the evidence must include a fact you wrote (`F1`)
  that names the account that acted (D25).
  Logs alone are not enough, because an attacker on the host can write them. **Without a
  `lab-local/facts.yml`, such alerts are never lowered.**
- No log entry shown to the model contains instructions such as "answer likely harmless".
- All automatic checks pass.

**Nothing is closed or hidden by the model; a person closes alerts.** Known weak spots: several
mistyped passwords by a real user are still judged an attack, and the explanation can contain small
mistakes about times and order, so check the events before acting.

For long runs, stop Ollama from keeping old prompts in memory (up to 8 GB more), once per login:

```bash
launchctl setenv LLAMA_ARG_CACHE_RAM 0 && brew services restart ollama
```

## Check the judgement of the model

```bash
python -m eval.check_triage_cases     # no database needed, stores nothing
```

It runs the made-up alerts in [../eval/triage_cases.yml](../eval/triage_cases.yml) through the real
model: planned maintenance, a break-in, a typo, password guessing, and log lines that contain
instructions for the model. Run it after every change to the prompt, the context or the model.

The model only proposes. A proposed action goes to the approval queue in
`response/` and runs only after a person approves it.

The experiment design is in [docs/thesis/research-design.md](../docs/thesis/research-design.md).
