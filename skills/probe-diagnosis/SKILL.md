---
name: probe-diagnosis
description: >-
  Run read-only metric tear analysis across evaluation outputs, audit effective
  launch/config parameter diffs without modifying core code, and scaffold
  20-50 sample dichotomous diagnostic probes. Use when finding research entry
  points from baseline failures or debugging unexpected metric drops.
---

# Dichotomous Probe & Read-Only Regression Diagnosis

Use this skill in two scenarios:
1. **Idea Discovery (Spotting Metric Tears)**: After running a baseline or existing SOTA method, find sub-metrics where performance tears apart (e.g., discriminative metric holds while generative/temporal metric collapses) and design a fast 20–50 sample probe where **both outcomes yield an actionable branch**.
2. **Regression Debugging (Read-Only First)**: When two runs differ unexpectedly, audit script/config/log effective parameters before touching any core implementation code.

## Workflow

### Step 1: Compare Evaluation Artifacts & Configurations (Read-Only)

Run [diff_eval.py](./scripts/diff_eval.py) to flatten nested JSON evaluation metrics, rank deltas, highlight asymmetric "metric tears", and optionally compare config/launch files:

```bash
python3 <skill_dir>/scripts/diff_eval.py <baseline_eval.json> <target_eval.json>
```

If config JSONs or launch scripts/logs exist for the two runs, pass `--config-a <path>` and `--config-b <path>` to surface hidden parameter discrepancies before forming model-level hypotheses.

### Step 2: Formulate a Win-Win Dichotomous Probe (20–50 Samples)

Never jump straight into complex module design or speculative 300-line code edits. Frame a **dichotomous diagnostic experiment** on 20–50 samples:
- **Control State vs. Free State** (e.g., Teacher-Forcing single-step distribution KL vs. multi-step autoregressive/denoising drift; ground-truth mask vs. predicted mask; intermediate layer representations).
- Explicitly define **both branches** upfront:
  - **If Outcome A** -> Confirms hypothesis X; next step is targeted mechanism $M_1$.
  - **If Outcome B** -> Refutes prior assumption; reveals hidden role of component Y; next step is $M_2$.

### Step 3: Scaffold Isolated Probe Script

Generate a standalone probe script under `<topic_dir>/scripts/probes/` (never inside core model files):

```bash
python3 <skill_dir>/scripts/diff_eval.py <baseline_eval.json> <target_eval.json> \
  --scaffold-probe <topic_dir>/scripts/probes/probe_01_mechanism.py
```

Customize the probe's forward-hook / intermediate tensor inspection logic, run it on 20–50 samples, and record the observed branch in `<topic_dir>/docs/tasks/<task>.md`.
