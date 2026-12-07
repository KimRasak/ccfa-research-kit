#!/usr/bin/env python3
"""Zero-intrusion read-only experiment matrix & agent task dashboard builder."""

from __future__ import annotations

import argparse
import html
import http.server
import json
import math
import os
import re
import socketserver
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "__pycache__", "node_modules", "benchmarks", "papers", "archive", ".venv", "venv"}
ERROR_PAT = re.compile(r"(Traceback \(most recent call last\)|RuntimeError:|CUDA out of memory|AssertionError:|ERROR:)", re.I)


def extract_top_metrics(obj: Any, prefix: str = "", limit: int = 6) -> dict[str, float]:
    found: dict[str, float] = {}

    def _walk(node: Any, pfx: str) -> None:
        if len(found) >= limit:
            return
        if isinstance(node, bool) or node is None:
            return
        if isinstance(node, (int, float)) and math.isfinite(float(node)):
            if pfx:
                found[pfx] = round(float(node), 4)
            return
        if isinstance(node, dict):
            for k, v in node.items():
                if str(k).lower() in {"timestamp", "seed", "epoch", "port", "pid"}:
                    continue
                _walk(v, f"{pfx}.{k}" if pfx else str(k))

    _walk(obj, prefix)
    return found


def scan_eval_jsons(root: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        pdir = Path(dirpath)
        in_results = "results" in pdir.parts
        for fn in filenames:
            if not fn.endswith(".json"):
                continue
            if not (in_results or fn.startswith("eval_") or fn.startswith("metrics_")):
                continue
            if fn == "exp_board_state.json":
                continue
            fpath = pdir / fn
            try:
                if fpath.stat().st_size > 5 * 1024 * 1024:
                    continue
                data = json.loads(fpath.read_text(encoding="utf-8", errors="replace"))
            except Exception as exc:
                records.append({
                    "name": fn,
                    "rel_path": str(fpath.relative_to(root)),
                    "status": "corrupt_json",
                    "updated": fmt_mtime(fpath),
                    "metrics": {},
                    "note": str(exc),
                })
                continue
            metrics = extract_top_metrics(data)
            status = str(data.get("status", "completed")) if isinstance(data, dict) else "completed"
            config_ref = str(data.get("config", data.get("script", ""))) if isinstance(data, dict) else ""
            records.append({
                "name": fpath.stem,
                "rel_path": str(fpath.relative_to(root)),
                "status": status,
                "updated": fmt_mtime(fpath),
                "metrics": metrics,
                "note": config_ref,
            })
    records.sort(key=lambda r: r["updated"], reverse=True)
    return records


def scan_logs(root: Path) -> list[dict[str, Any]]:
    logs: list[dict[str, Any]] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for fn in filenames:
            if not fn.endswith(".log"):
                continue
            fpath = Path(dirpath) / fn
            try:
                size = fpath.stat().st_size
                with fpath.open("rb") as fh:
                    if size > 16384:
                        fh.seek(-16384, os.SEEK_END)
                    tail = fh.read().decode("utf-8", errors="replace")
            except OSError:
                continue
            err_match = ERROR_PAT.search(tail)
            last_lines = [ln.strip() for ln in tail.splitlines() if ln.strip()]
            snippet = last_lines[-1][:160] if last_lines else ""
            logs.append({
                "rel_path": str(fpath.relative_to(root)),
                "status": "failed" if err_match else "ok_or_running",
                "updated": fmt_mtime(fpath),
                "tail": snippet,
            })
    logs.sort(key=lambda r: r["updated"], reverse=True)
    return logs[:50]


def scan_tasks(root: Path) -> list[dict[str, Any]]:
    tasks: list[dict[str, Any]] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        pdir = Path(dirpath)
        if pdir.name != "tasks":
            continue
        for fn in sorted(filenames):
            if not fn.endswith(".md"):
                continue
            fpath = pdir / fn
            text = fpath.read_text(encoding="utf-8", errors="replace")
            title = fn
            status = "unknown"
            owner = "-"
            decisions: list[str] = []
            in_decisions = False
            for line in text.splitlines():
                s = line.strip()
                if s.startswith("# ") and title == fn:
                    title = s[2:].strip()
                elif s.lower().startswith("- **status**:"):
                    status = s.split(":", 1)[1].strip().strip("` ")
                elif s.lower().startswith("- **owner**:"):
                    owner = s.split(":", 1)[1].strip().strip("` ")
                elif s.lower().startswith("## pending decisions"):
                    in_decisions = True
                elif s.startswith("## ") and in_decisions:
                    in_decisions = False
                elif in_decisions and s.startswith("- ") and s.lower() not in {"- none", "- 无"}:
                    decisions.append(s[2:].strip())
            tasks.append({
                "title": title,
                "rel_path": str(fpath.relative_to(root)),
                "status": status,
                "owner": owner,
                "updated": fmt_mtime(fpath),
                "decisions": decisions,
            })
    tasks.sort(key=lambda r: r["updated"], reverse=True)
    return tasks


def fmt_mtime(path: Path) -> str:
    ts = path.stat().st_mtime
    return datetime.fromtimestamp(ts, tz=timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")


def render_html(state: dict[str, Any]) -> str:
    eval_rows = []
    for r in state["evaluations"]:
        badge_cls = "ok" if r["status"] in {"completed", "done", "success"} else "warn"
        m_pills = " ".join(
            f"<span class='pill'><b>{html.escape(k)}</b>: {v}</span>" for k, v in r["metrics"].items()
        ) or "<span class='muted'>no scalar metrics</span>"
        eval_rows.append(
            f"<tr data-status='{html.escape(r['status'])}'>"
            f"<td><code>{html.escape(r['name'])}</code><div class='sub'>{html.escape(r['rel_path'])}</div></td>"
            f"<td><span class='badge {badge_cls}'>{html.escape(r['status'])}</span></td>"
            f"<td>{m_pills}</td>"
            f"<td class='sub'>{html.escape(r['note'] or '-')}</td>"
            f"<td class='sub'>{html.escape(r['updated'])}</td>"
            f"</tr>"
        )

    task_rows = []
    for t in state["tasks"]:
        dec_html = (
            "<ul class='dec'>" + "".join(f"<li>{html.escape(d)}</li>" for d in t["decisions"]) + "</ul>"
            if t["decisions"]
            else "<span class='muted'>None</span>"
        )
        b_cls = "ok" if t["status"] == "done" else ("run" if t["status"] == "in_progress" else "warn")
        task_rows.append(
            f"<tr>"
            f"<td><b>{html.escape(t['title'])}</b><div class='sub'>{html.escape(t['rel_path'])}</div></td>"
            f"<td><code>{html.escape(t['owner'])}</code></td>"
            f"<td><span class='badge {b_cls}'>{html.escape(t['status'])}</span></td>"
            f"<td>{dec_html}</td>"
            f"<td class='sub'>{html.escape(t['updated'])}</td>"
            f"</tr>"
        )

    log_rows = []
    for lg in state["logs"]:
        b_cls = "err" if lg["status"] == "failed" else "run"
        log_rows.append(
            f"<tr>"
            f"<td><code>{html.escape(lg['rel_path'])}</code></td>"
            f"<td><span class='badge {b_cls}'>{html.escape(lg['status'])}</span></td>"
            f"<td class='sub'><code>{html.escape(lg['tail'])}</code></td>"
            f"<td class='sub'>{html.escape(lg['updated'])}</td>"
            f"</tr>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Experiment & Agent Board — {html.escape(state['workspace'])}</title>
<style>
  :root {{ --bg:#0f172a; --card:#1e293b; --fg:#f8fafc; --muted:#94a3b8; --border:#334155; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background:var(--bg); color:var(--fg); margin:0; padding:24px 32px; }}
  h1 {{ font-size:20px; margin:0 0 4px; }}
  h2 {{ font-size:15px; margin:24px 0 10px; color:#38bdf8; letter-spacing:0.3px; }}
  .meta {{ color:var(--muted); font-size:13px; margin-bottom:18px; }}
  .cards {{ display:flex; gap:14px; flex-wrap:wrap; margin-bottom:16px; }}
  .stat {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:12px 18px; min-width:140px; }}
  .stat .num {{ font-size:22px; font-weight:700; }}
  .stat .lbl {{ font-size:12px; color:var(--muted); }}
  input[type=search] {{ background:var(--card); color:var(--fg); border:1px solid var(--border); border-radius:8px; padding:7px 12px; width:300px; margin-bottom:10px; }}
  table {{ width:100%; border-collapse:collapse; background:var(--card); border-radius:10px; overflow:hidden; border:1px solid var(--border); }}
  th, td {{ text-align:left; padding:10px 12px; border-bottom:1px solid var(--border); vertical-align:top; font-size:13px; }}
  th {{ background:#0b1220; color:var(--muted); font-weight:600; }}
  .sub {{ font-size:11px; color:var(--muted); margin-top:3px; }}
  .muted {{ color:var(--muted); font-size:12px; }}
  .pill {{ display:inline-block; background:#0b1220; border:1px solid var(--border); border-radius:6px; padding:2px 7px; margin:2px 4px 2px 0; font-size:12px; }}
  .badge {{ display:inline-block; border-radius:999px; padding:2px 9px; font-size:11px; font-weight:600; }}
  .badge.ok {{ background:#064e3b; color:#6ee7b7; }}
  .badge.run {{ background:#1e3a8a; color:#93c5fd; }}
  .badge.warn {{ background:#78350f; color:#fcd34d; }}
  .badge.err {{ background:#7f1d1d; color:#fca5a5; }}
  .dec {{ margin:0; padding-left:16px; color:#fcd34d; }}
</style>
</head>
<body>
  <h1>Experiment & Agent Status Board</h1>
  <div class="meta">Workspace: <code>{html.escape(state['workspace'])}</code> · Generated: {html.escape(state['generated_at'])}</div>
  <div class="cards">
    <div class="stat"><div class="num">{len(state['evaluations'])}</div><div class="lbl">Evaluation JSONs</div></div>
    <div class="stat"><div class="num">{len(state['tasks'])}</div><div class="lbl">Sharded Agent Tasks</div></div>
    <div class="stat"><div class="num">{sum(len(t['decisions']) for t in state['tasks'])}</div><div class="lbl">Pending Decisions</div></div>
    <div class="stat"><div class="num">{sum(1 for l in state['logs'] if l['status'] == 'failed')}</div><div class="lbl">Logs w/ Errors</div></div>
  </div>

  <h2>Agent Tasks & Pending Human Decisions (docs/tasks/*.md)</h2>
  <table>
    <thead><tr><th>Task</th><th>Owner</th><th>Status</th><th>Pending Decisions</th><th>Updated</th></tr></thead>
    <tbody>{''.join(task_rows) or '<tr><td colspan="5" class="muted">No docs/tasks/*.md files found yet.</td></tr>'}</tbody>
  </table>

  <h2>Evaluation Matrix (results/**/*.json)</h2>
  <input type="search" id="q" placeholder="Filter runs or metrics..." oninput="filterRows(this.value)"/>
  <table id="evalTable">
    <thead><tr><th>Run</th><th>Status</th><th>Key Metrics</th><th>Config / Note</th><th>Updated</th></tr></thead>
    <tbody>{''.join(eval_rows) or '<tr><td colspan="5" class="muted">No evaluation JSON files found yet.</td></tr>'}</tbody>
  </table>

  <h2>Recent Logs (*.log)</h2>
  <table>
    <thead><tr><th>Log Path</th><th>Health</th><th>Last Line</th><th>Updated</th></tr></thead>
    <tbody>{''.join(log_rows) or '<tr><td colspan="4" class="muted">No .log files found.</td></tr>'}</tbody>
  </table>

  <script>
    function filterRows(q) {{
      const needle = q.toLowerCase();
      for (const tr of document.querySelectorAll('#evalTable tbody tr')) {{
        tr.style.display = tr.innerText.toLowerCase().includes(needle) ? '' : 'none';
      }}
    }}
  </script>
</body>
</html>
"""


def build(root: Path, out_dir: Path) -> tuple[Path, Path]:
    state = {
        "workspace": str(root.resolve()),
        "generated_at": datetime.now(tz=timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S %Z"),
        "tasks": scan_tasks(root),
        "evaluations": scan_eval_jsons(root),
        "logs": scan_logs(root),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "exp_board_state.json"
    html_path = out_dir / "exp_board.html"
    json_path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    html_path.write_text(render_html(state), encoding="utf-8")
    return json_path, html_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build or serve zero-intrusion experiment status dashboard.")
    parser.add_argument("target_dir", nargs="?", default=".", type=Path, help="Topic or workspace root directory")
    parser.add_argument("--out-dir", type=Path, help="Output directory (defaults to <target_dir>/artifacts)")
    parser.add_argument("--serve", type=int, metavar="PORT", help="Optional port to serve live refreshed board")
    args = parser.parse_args()

    root = args.target_dir.resolve()
    out_dir = (args.out_dir or (root / "artifacts")).resolve()
    json_path, html_path = build(root, out_dir)
    print(f"State snapshot : {json_path}")
    print(f"HTML dashboard : {html_path}")

    if args.serve:
        class BoardHandler(http.server.SimpleHTTPRequestHandler):
            def do_GET(self) -> None:
                if self.path in {"/", "/index.html", "/exp_board.html"}:
                    _, hp = build(root, out_dir)
                    body = hp.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    super().do_GET()

        with socketserver.TCPServer(("127.0.0.1", args.serve), BoardHandler) as httpd:
            print(f"Serving live experiment board at http://127.0.0.1:{args.serve} (Ctrl+C to stop)")
            httpd.serve_forever()


if __name__ == "__main__":
    main()
