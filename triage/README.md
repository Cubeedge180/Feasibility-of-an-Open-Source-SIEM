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
- `prompts/triage_v1.txt`: the system prompt, the same in all four conditions. A changed prompt
  is a new file, so old results keep their hash.
- `run.py`: triages one stored alert in the chosen conditions and saves each output to
  `<out_dir>/outputs.jsonl` and to the `triage_outputs` table. It refuses uncommitted code and
  a run that is already stored.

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

The model only proposes. A proposed action goes to the approval queue in
`response/` and runs only after a person approves it.

The experiment design is in [docs/thesis/research-design.md](../docs/thesis/research-design.md).
