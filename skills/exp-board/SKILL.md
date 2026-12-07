---
name: exp-board
description: >-
  Generate or serve a zero-intrusion, read-only HTML status dashboard across
  experiment evaluation JSONs, runtime logs, and sharded agent task markdowns
  (docs/tasks/*.md). Use when tracking multi-model, multi-hyperparameter, or
  multi-benchmark runs without switching across terminals.
---

# Zero-Intrusion Experiment & Agent Status Dashboard

Human working memory should be spent on research insights, not tracking which `Model x Hyperparameter x Benchmark` combination finished, crashed, or awaits a decision across multiple terminals.

Design invariants:
- **Zero Intrusion**: Never require modifying training/inference code to log to a custom server.
- **No Heavy Blobs**: Store only lightweight metadata JSON + single-file HTML; keep code in the repo, environment in Docker, and state decoupled.

## Usage

### 1. Build Static Snapshot + Self-Contained HTML Board

```bash
python3 <skill_dir>/scripts/build_board.py <topic_or_workspace_dir>
```

By default this scans `<dir>/results/**/*.json`, `<dir>/docs/tasks/*.md`, and `<dir>/**/*.log` (skipping `.git`, `archive`, `benchmarks`, `papers`), writing:
- `<dir>/artifacts/exp_board_state.json` — Portable decoupled state snapshot.
- `<dir>/artifacts/exp_board.html` — Interactive filterable HTML dashboard (open directly in any browser).

### 2. Optional Live Auto-Refresh Local Server

If the user wants a live HTTP view on a local or SSH-forwarded port:

```bash
python3 <skill_dir>/scripts/build_board.py <topic_or_workspace_dir> --serve 8765
```
