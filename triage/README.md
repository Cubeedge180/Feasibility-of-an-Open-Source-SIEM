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
  seed, condition, run, git commit, the exact input text with its SHA-256, and latency.
  `run_info()` refuses a tree with uncommitted changes unless `allow_dirty=True` (pilot only).
  The caller passes the `httpx.Client`; give it a long timeout (for example
  `httpx.Client(base_url=..., timeout=300)`), since httpx's 5 s default times out on a 7-8B model.
- `prompts/`: versioned prompts (to come).

The model only proposes. A proposed action goes to the approval queue in
`response/` and runs only after a person approves it.

The experiment design is in [docs/thesis/research-design.md](../docs/thesis/research-design.md).
