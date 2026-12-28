# w10-triage-one (W10 checkpoint, first real triage; not a thesis result)

- Date: 2026-12-25 01:27 local (2026-12-24T23:27Z). Commit: 786dd8b (main after PR #31).
- Command: `python -m triage.run 16 eval/results/w10-triage-one --runs 2` on the Mac.
- Alert 16: T1685.005, Windows Security log cleared, from the W9 pilot `w9-pilot-proto-2`. Stays out
  of the W11 alert set.
- Model `qwen3:8b`, digest `500a1f06...` (same as research design section 7), Ollama 0.40.22 native,
  listening on 127.0.0.1:11434 only. Temperature 0, seed 20261014, context 8192, thinking off.
- Prompt `triage_v1.txt`, SHA-256 `5556f164...` (matches the committed file).

Result: 8 of 8 outputs are valid JSON in the required shape, none cut off, each with model digest,
prompt hash, seed, condition, run and commit. 5.2-6.7 s per output, 11.8 s for the first.

- **Checks.** C2 and C4 passed. C1 and C3 failed at run time because the model numbered its own steps
  "1, 2, 3"; `validation_errors` in the file shows that. With the D23 rule all 8 pass.
- **Repeatability.** Run 2 equals run 1 word for word in C1, C2 and C4. In C3 the wording of two of
  the three steps changed, with the same input, seed and temperature 0. Fixed settings therefore do
  not guarantee identical output; runs 2 and 3 of the experiment measure how often this happens.
- One alert says nothing about H1 or H2. The explanations have not been rated.
