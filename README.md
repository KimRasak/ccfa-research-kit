# CCF-A Research Kit (`ccfa-research-kit`)

An out-of-the-box Antigravity plugin distilling high-leverage single-researcher + multi-agent execution practices into **one single-toggle bundle**: silent safety guardrails (`rules/AGENTS.md`) + three dependency-free, script-backed atomic skills (`skills/`).

## Design Principles

1. **Information Gain Over Armchair Speculation**: Replace hours of guessing with 20–50 sample dichotomous diagnostic probes targeting baseline **metric tears** (where one capability holds while another collapses).
2. **Software Boundaries as Context Engineering**: Clean module directories (`scripts/probes/`, `results/`, `docs/tasks/*.md`, `docs/shared.md`) bound each agent's blast radius far better than 20,000-line monolithic memory files.
3. **Read-Only Diagnosis Before Code Edits**: Never let an agent rewrite 300 lines of core implementation on an unverified hunch when debugging a metric drop—inspect launch configs and effective log parameters first.
4. **Zero-Intrusion State Externalization**: Offload experiment matrix tracking (`Model x Config x Benchmark` + pending decisions) to a decoupled, zero-dependency read-only HTML dashboard to protect human deep-work flow.

---

## Bundle Layout

```text
ccfa-research-kit/
├── plugin.json
├── assets/logo.svg
├── rules/
│   └── AGENTS.md                 # Always-on guardrails when plugin is enabled
└── skills/
    ├── probe-diagnosis/          # /probe-diagnosis + scripts/diff_eval.py
    ├── topic-scaffold/           # /topic-scaffold  + scripts/init_topic.py
    └── exp-board/                # /exp-board       + scripts/build_board.py
```

---

## Installation

### Option A: Workspace-Only (Recommended for Research Repos)

Clone into `.agents/plugins/ccfa-research-kit` inside your research repository so it activates **only** in that workspace:

```bash
mkdir -p .agents/plugins
git clone git@github.com:KimRasak/ccfa-research-kit.git .agents/plugins/ccfa-research-kit
```

### Option B: Global (All Workspaces)

```bash
mkdir -p ~/.gemini/config/plugins
git clone git@github.com:KimRasak/ccfa-research-kit.git ~/.gemini/config/plugins/ccfa-research-kit
```

Once placed in either path, Antigravity discovers it automatically on the next turn (no restart needed), and you can toggle it live anytime in the **Customizations** panel.

---

## What Runs Automatically vs. On-Demand

- **Always-On (`rules/AGENTS.md`)**:
  - Enforces **read-only config/log verification** before any code edits when debugging regressions;
  - Protects checkpoints (`.pt`, `.pth`, `.ckpt`, `.safetensors`) and `results/` from accidental cleanup deletion;
  - Enforces `scripts/probes/` isolation and `docs/tasks/<task>.md` + `docs/shared.md` memory sharding.
- **On-Demand Skills (invoke naturally or via `/` slash menu)**:
  - **`/probe-diagnosis`** (`scripts/diff_eval.py`): Flattens & compares two evaluation JSONs, flags asymmetric metric tears, audits config/launch script diffs, and scaffolds isolated 30-sample dichotomous probes.
  - **`/topic-scaffold`** (`scripts/init_topic.py`): Scaffolds a clean topic directory with a 1-page pitch card (`1 Pain Point + 1 Observation + 1 Natural Method` + early Framework figure closure checklist) and sharded agent memory files.
  - **`/exp-board`** (`scripts/build_board.py`): Scans `results/**/*.json`, `docs/tasks/*.md`, and `*.log` to generate a self-contained filterable `exp_board.html` (or live local server via `--serve <port>`).
