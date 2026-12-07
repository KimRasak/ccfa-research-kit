#!/usr/bin/env python3
"""Initialize a physically isolated research topic workspace with sharded memory."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path


def write_if_missing(path: Path, content: str, force: bool = False) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not force:
        return f"SKIP (exists): {path}"
    path.write_text(content, encoding="utf-8")
    return f"CREATE: {path}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Scaffold an isolated research topic directory.")
    parser.add_argument("topic_dir", type=Path, help="Target directory for the new topic (e.g. p3_lineart)")
    parser.add_argument("--title", default="Untitled Research Topic", help="Short working title")
    parser.add_argument("--venue", default="TBD", help="Target conference/journal and deadline")
    parser.add_argument("--force", action="store_true", help="Overwrite existing markdown templates")
    args = parser.parse_args()

    root: Path = args.topic_dir
    today = date.today().isoformat()

    for sub in [
        "docs/tasks",
        "scripts/probes",
        "results",
        "artifacts",
        "paper_master/figures",
        "submissions",
    ]:
        (root / sub).mkdir(parents=True, exist_ok=True)

    readme_md = f"""# {args.title}

- **Created**: {today}
- **Target Venue / Deadline**: {args.venue}

## 1-Page Pitch Card (Reject Module Stacking)

1. **Pain Point (Specific Failure Boundary)**:
   - Which concrete sub-task or metric collapses in strong existing baselines?
2. **Core Observation (Backed by 20-50 Sample Probe)**:
   - What counter-intuitive phenomenon explains that collapse?
3. **Natural Method (Direct Consequence of Observation)**:
   - What minimal, inevitable mechanism resolves it without arbitrary A+B+C modules?

## Early Framework Figure Closure Check

- [ ] Reviewed ~10 strong top-venue framework figures for layout inspiration and stopped browsing.
- [ ] Hand-sketched the entire story (`Motivation -> Observation -> Method`) in **one single figure**.
- [ ] Every arrow in the sketch represents a necessary causal link (no decorative modules).

## Directory Ownership Boundaries

- `scripts/probes/` — Read-only diagnostic probes (20-50 samples); never mutate core model weights/code.
- `scripts/` — Reproducible inference, training, and official benchmark runners.
- `results/` — Raw `eval_*.json` outputs (protected; never delete during cleanup).
- `artifacts/` — Visual QC sheets and intermediate distribution plots.
- `docs/shared.md` — Global invariants shared across agents/tasks.
- `docs/tasks/*.md` — Per-task working memory (one markdown per active task).
- `paper_master/` & `submissions/` — Permanent master LaTeX vs. venue-specific forks.
"""

    shared_md = f"""# Shared Topic Invariants ({args.title})

> Keep ONLY cross-task facts here so every agent's context stays clean and bounded.

## Environment & Data Paths
- **Container / Env**: `TBD`
- **Dataset / Benchmark Root**: `TBD`

## Locked Baseline Reference Numbers
| Method | Config / Notes | Primary Metric | Secondary Metric | Eval JSON Path |
| :--- | :--- | ---: | ---: | :--- |
| Baseline | Official default | TBD | TBD | `results/eval_baseline.json` |

## Agent Scope Rules
- **Inference / Model Agent**: Owns forward pass & `scripts/` launch configs; verify tensor shapes/padding first.
- **Evaluation Agent**: Owns `results/` & judge robustness; verify metric script fidelity before claiming regressions.
"""

    probe_task_md = f"""# Task 01: Baseline Reproduction & Dichotomous Probe

- **Status**: `in_progress`
- **Owner**: `probe-agent`
- **Updated**: {today}

## Objective
Reproduce the cleanest strong baseline on official evaluation, locate the sharpest sub-metric tear, and run a 30-sample dichotomous probe.

## Hypothesis & Win-Win Branches
- **Observed Tear**: `TBD`
- **Probe Condition 1 (Controlled)**: `TBD`
- **Probe Condition 2 (Free Rollout)**: `TBD`
- **Branch A**: `TBD`
- **Branch B**: `TBD`

## Pending Decisions
- None
"""

    logs = [
        write_if_missing(root / "README.md", readme_md, args.force),
        write_if_missing(root / "docs/shared.md", shared_md, args.force),
        write_if_missing(root / "docs/tasks/01_initial_probe.md", probe_task_md, args.force),
    ]
    for line in logs:
        print(line)
    print(f"Topic scaffold ready at: {root.resolve()}")


if __name__ == "__main__":
    main()
