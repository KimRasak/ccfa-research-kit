#!/usr/bin/env python3
"""Read-only evaluation metric tear analyzer, config auditor, and probe scaffolder."""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any


def flatten_numbers(obj: Any, prefix: str = "") -> dict[str, float]:
    out: dict[str, float] = {}
    if isinstance(obj, bool) or obj is None:
        return out
    if isinstance(obj, (int, float)) and not math.isnan(float(obj)) and not math.isinf(float(obj)):
        if prefix:
            out[prefix] = float(obj)
        return out
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            out.update(flatten_numbers(v, key))
    elif isinstance(obj, list) and len(obj) <= 32:
        for idx, v in enumerate(obj):
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                key = f"{prefix}[{idx}]" if prefix else f"[{idx}]"
                out[key] = float(v)
    return out


def parse_kv_text(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() == ".json":
        try:
            data = json.loads(text)
            return {k: json.dumps(v, ensure_ascii=False) for k, v in flatten_any(data).items()}
        except json.JSONDecodeError:
            pass
    kvs: dict[str, str] = {}
    flag_pat = re.compile(r"(--[a-zA-Z0-9_-]+)(?:=|\s+)([^\s\\]+)")
    assign_pat = re.compile(r"^\s*([a-zA-Z_][a-zA-Z0-9_.-]*)\s*[:=]\s*(.+?)\s*$")
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        for m in flag_pat.finditer(stripped):
            kvs[m.group(1)] = m.group(2).strip("'\"")
        m2 = assign_pat.match(stripped)
        if m2 and not stripped.startswith("--"):
            kvs[m2.group(1)] = m2.group(2).strip("'\"")
    return kvs


def flatten_any(obj: Any, prefix: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            out.update(flatten_any(v, key))
    else:
        out[prefix or "root"] = obj
    return out


def scaffold_probe(probe_path: Path, top_tear_metric: str, base_file: Path, target_file: Path) -> None:
    probe_path.parent.mkdir(parents=True, exist_ok=True)
    if probe_path.exists():
        raise FileExistsError(f"Refusing to overwrite existing probe script: {probe_path}")
    template = f'''#!/usr/bin/env python3
"""Read-only dichotomous diagnostic probe (20-50 samples).

Context:
- Baseline eval : {base_file}
- Variant eval  : {target_file}
- Primary tear  : {top_tear_metric}

Dichotomous Design (Win-Win Branching):
- Condition 1 (Controlled / Single-Step / Oracle Prefix): Measure immediate distribution shift.
- Condition 2 (Free Rollout / Multi-Step): Measure error accumulation trajectory across steps.
- Branch A: Condition 1 shift is small, Condition 2 diverges -> target rollout drift calibration.
- Branch B: Condition 1 shift is already large at step 0 -> inspect what the modified component alters directly.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Run 20-50 sample read-only diagnostic probe.")
    parser.add_argument("--num-samples", type=int, default=32, help="Number of diagnostic samples (20-50).")
    parser.add_argument("--output", type=Path, default=Path("results/probe_summary.json"))
    args = parser.parse_args()

    # TODO: Load 20-50 fixed samples and compare baseline vs. variant intermediate states (read-only).
    report = {{
        "num_samples": args.num_samples,
        "target_tear_metric": {top_tear_metric!r},
        "controlled_step_divergence": None,
        "rollout_trajectory_divergence": None,
        "activated_branch": "TBD (A or B)",
    }}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
    print(f"Wrote probe template report to {{args.output}}")


if __name__ == "__main__":
    main()
'''
    probe_path.write_text(template, encoding="utf-8")
    probe_path.chmod(0o755)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare two evaluation JSON files and audit config diffs.")
    parser.add_argument("baseline", type=Path, help="Path to baseline evaluation JSON")
    parser.add_argument("target", type=Path, help="Path to target/variant evaluation JSON")
    parser.add_argument("--config-a", type=Path, help="Optional launch script, config, or log for baseline")
    parser.add_argument("--config-b", type=Path, help="Optional launch script, config, or log for target")
    parser.add_argument("--scaffold-probe", type=Path, help="Optional path to generate a standalone probe script")
    args = parser.parse_args()

    base_data = json.loads(args.baseline.read_text(encoding="utf-8"))
    targ_data = json.loads(args.target.read_text(encoding="utf-8"))

    m_base = flatten_numbers(base_data)
    m_targ = flatten_numbers(targ_data)
    shared_keys = sorted(set(m_base.keys()) & set(m_targ.keys()))

    rows = []
    for k in shared_keys:
        b = m_base[k]
        t = m_targ[k]
        diff = t - b
        rel = (diff / abs(b) * 100.0) if abs(b) > 1e-9 else (0.0 if abs(diff) <= 1e-9 else float("inf"))
        rows.append((k, b, t, diff, rel))

    rows.sort(key=lambda r: abs(r[4]) if math.isfinite(r[4]) else abs(r[3]) * 1e6, reverse=True)

    print(f"## Metric Comparison: `{args.baseline.name}` -> `{args.target.name}`\n")
    if not rows:
        print("No shared numeric metrics found.")
    else:
        print("| Metric | Baseline | Target | Abs Diff | Rel Diff (%) |")
        print("| :--- | ---: | ---: | ---: | ---: |")
        for k, b, t, diff, rel in rows:
            rel_str = f"{rel:+.2f}%" if math.isfinite(rel) else "inf"
            print(f"| `{k}` | {b:.4f} | {t:.4f} | {diff:+.4f} | {rel_str} |")

        finite_rels = [abs(r[4]) for r in rows if math.isfinite(r[4])]
        if len(finite_rels) >= 2:
            median_rel = sorted(finite_rels)[len(finite_rels) // 2]
            tears = [r for r in rows if math.isfinite(r[4]) and abs(r[4]) >= max(15.0, median_rel * 2.5)]
            if tears:
                print("\n### Detected Metric Tears (High-Priority Probe Candidates)")
                for k, b, t, diff, rel in tears[:5]:
                    print(f"- **`{k}`**: `{b:.4f} -> {t:.4f}` (`{rel:+.2f}%`, median shift across metrics is `{median_rel:.2f}%`)")

    if args.config_a and args.config_b:
        kva = parse_kv_text(args.config_a)
        kvb = parse_kv_text(args.config_b)
        all_cfg = sorted(set(kva.keys()) | set(kvb.keys()))
        diffs = [(k, kva.get(k, "<unset>"), kvb.get(k, "<unset>")) for k in all_cfg if kva.get(k) != kvb.get(k)]
        print(f"\n## Config / Launch Parameter Audit (`{args.config_a.name}` vs `{args.config_b.name}`)\n")
        if not diffs:
            print("No parameter differences detected between provided config/script files.")
        else:
            print("| Parameter | Baseline | Target |")
            print("| :--- | :--- | :--- |")
            for k, va, vb in diffs:
                print(f"| `{k}` | `{va}` | `{vb}` |")

    if args.scaffold_probe:
        top_metric = rows[0][0] if rows else "unknown_metric"
        scaffold_probe(args.scaffold_probe, top_metric, args.baseline, args.target)
        print(f"\nScaffolded isolated probe script at `{args.scaffold_probe}`.")


if __name__ == "__main__":
    main()
