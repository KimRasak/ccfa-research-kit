---
name: topic-scaffold
description: >-
  Initialize a physically isolated research topic directory with clear module
  boundaries, sharded task memory (docs/tasks/ and docs/shared.md), probe
  directory, and an early Framework-sketch pitch card. Use when starting a new
  paper or research project (e.g., p2_<topic>, p3_<topic>).
---

# Isolated Research Topic Scaffolder

Good software boundaries compress context and prevent multi-agent collisions before a single prompt is written. Use this skill whenever starting a new paper topic or spinning off an independent sub-project.

## Steps

1. Run [init_topic.py](./scripts/init_topic.py) to create the standard directory layout without overwriting existing work:

   ```bash
   python3 <skill_dir>/scripts/init_topic.py <topic_dir> \
     --title "<Working Title>" \
     --venue "<Target Venue / Deadline>"
   ```

2. Verify the generated layout:
   - `README.md` — 1-page pitch card (`1 Pain Point + 1 Core Observation + 1 Natural Method` + early Framework figure closure check).
   - `docs/shared.md` — Cross-task global invariants (locked baseline scores, dataset paths, directory ownership rules).
   - `docs/tasks/01_initial_probe.md` — First scoped task card for running baseline & dichotomous probes.
   - `scripts/probes/` — Isolated read-only diagnostic scripts (separate from core implementation).
   - `results/` & `artifacts/` — Evaluation JSONs and visual QC sheets.
   - `paper_master/figures/` & `submissions/` — Permanent master manuscript + venue-specific forks.

3. Remind the user of the **Framework-First Rule**: once the initial probe yields a solid observation, sketch the single-figure Framework on paper (after reviewing ~10 strong figures in the area) before building complex modules—any arrow that cannot be drawn cleanly marks an unresolved logic gap.
