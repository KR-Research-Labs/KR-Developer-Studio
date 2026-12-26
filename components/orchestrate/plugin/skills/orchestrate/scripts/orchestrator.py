#!/usr/bin/env python3
"""
Tri-Agent Orchestrator — Local State Store, Git Worktree Manager & Dashboard UI.
Zero external dependencies (Python stdlib only). Works on Windows 11, Linux & macOS.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


DEFAULT_CONFIG: dict[str, Any] = {
    "max_workers": 3,
    "worker_roles": ["planner", "implementer", "reviewer"],
    "permissions": {
        "require_terminal_approval": True,
        "require_network_approval": True,
        "require_git_push_approval": True,
    },
    "dashboard_port": 47890,
}

VALID_STATUSES = {
    "pending",
    "in_progress",
    "review",
    "needs_rework",
    "blocked",
    "done",
}

VALID_SCOPES = {"terminal", "network", "git-push"}


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def orch_dir(repo: Path) -> Path:
    return repo / ".orchestrator"


def config_path(repo: Path) -> Path:
    return orch_dir(repo) / "config.json"


def state_path(repo: Path) -> Path:
    return orch_dir(repo) / "state.json"


def events_path(repo: Path) -> Path:
    return orch_dir(repo) / "events.jsonl"


def worktrees_dir(repo: Path) -> Path:
    return orch_dir(repo) / "worktrees"


def atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def read_json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def append_event(repo: Path, actor: str, kind: str, message: str, task_id: str | None = None) -> None:
    ev_file = events_path(repo)
    ev_file.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": utc_now(),
        "actor": actor,
        "kind": kind,
        "task_id": task_id,
        "message": message,
    }
    with ev_file.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_events(repo: Path, limit: int = 80) -> list[dict[str, Any]]:
    ev_file = events_path(repo)
    if not ev_file.is_file():
        return []
    lines = ev_file.read_text(encoding="utf-8", errors="replace").splitlines()
    out: list[dict[str, Any]] = []
    for line in lines[-limit:]:
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def ensure_initialized(repo: Path, max_workers: int | None = None) -> dict[str, Any]:
    odir = orch_dir(repo)
    odir.mkdir(parents=True, exist_ok=True)
    worktrees_dir(repo).mkdir(parents=True, exist_ok=True)

    cfg = read_json(config_path(repo), dict(DEFAULT_CONFIG))
    if max_workers is not None:
        cfg["max_workers"] = max(1, min(12, int(max_workers)))
    atomic_write_json(config_path(repo), cfg)

    if not state_path(repo).is_file():
        state = {
            "version": 1,
            "repo": str(repo),
            "updated_at": utc_now(),
            "tasks": {},
            "questions": [],
        }
        atomic_write_json(state_path(repo), state)
        append_event(repo, "orchestrator", "init", f"Initialized with max_workers={cfg['max_workers']}")
    return cfg


def load_state(repo: Path) -> dict[str, Any]:
    return read_json(
        state_path(repo),
        {"version": 1, "repo": str(repo), "updated_at": utc_now(), "tasks": {}, "questions": []},
    )


def save_state(repo: Path, state: dict[str, Any]) -> None:
    state["updated_at"] = utc_now()
    atomic_write_json(state_path(repo), state)


def active_worker_count(state: dict[str, Any]) -> int:
    return sum(
        1
        for t in state.get("tasks", {}).values()
        if t.get("status") in {"in_progress", "review"}
    )


def cmd_init(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    cfg = ensure_initialized(repo, args.max_workers)
    print(f"Initialized Tri-Agent Orchestrator in: {orch_dir(repo)}")
    print(f"  max_workers: {cfg['max_workers']}")
    print(f"  permissions: {cfg['permissions']}")
    return 0


def cmd_task_add(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    ensure_initialized(repo)
    state = load_state(repo)
    if args.task_id in state["tasks"]:
        print(f"Task '{args.task_id}' already exists.", file=sys.stderr)
        return 1
    state["tasks"][args.task_id] = {
        "id": args.task_id,
        "title": args.title,
        "agent": args.agent,
        "status": "pending",
        "worktree": None,
        "branch": None,
        "approvals": [],
        "notes": "",
        "created_at": utc_now(),
        "updated_at": utc_now(),
    }
    save_state(repo, state)
    append_event(repo, "orchestrator", "task_add", args.title, args.task_id)
    print(f"Added task '{args.task_id}' ({args.agent}): {args.title}")
    return 0


def cmd_task_update(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    cfg = ensure_initialized(repo)
    state = load_state(repo)
    if args.task_id not in state["tasks"]:
        print(f"Task '{args.task_id}' not found.", file=sys.stderr)
        return 1
    if args.status not in VALID_STATUSES:
        print(f"Invalid status '{args.status}'. Choose from: {sorted(VALID_STATUSES)}", file=sys.stderr)
        return 1

    task = state["tasks"][args.task_id]
    was_active = task.get("status") in {"in_progress", "review"}
    will_be_active = args.status in {"in_progress", "review"}
    if not was_active and will_be_active:
        current_active = active_worker_count(state)
        if current_active >= int(cfg.get("max_workers", 3)):
            print(
                f"Worker pool full ({current_active}/{cfg.get('max_workers', 3)}). "
                "Finish or block an active task before starting another.",
                file=sys.stderr,
            )
            return 2

    task["status"] = args.status
    if args.agent:
        task["agent"] = args.agent
    if args.note is not None:
        task["notes"] = args.note
    task["updated_at"] = utc_now()
    save_state(repo, state)
    append_event(repo, task["agent"], "status", f"{args.status}" + (f": {args.note}" if args.note else ""), args.task_id)
    print(f"Updated '{args.task_id}' -> {args.status}")
    return 0


def cmd_approve(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    ensure_initialized(repo)
    if args.scope not in VALID_SCOPES:
        print(f"Invalid scope '{args.scope}'. Choose from: {sorted(VALID_SCOPES)}", file=sys.stderr)
        return 1
    state = load_state(repo)
    if args.task_id not in state["tasks"]:
        print(f"Task '{args.task_id}' not found.", file=sys.stderr)
        return 1
    approvals = state["tasks"][args.task_id].setdefault("approvals", [])
    if args.scope not in approvals:
        approvals.append(args.scope)
    state["tasks"][args.task_id]["updated_at"] = utc_now()
    save_state(repo, state)
    append_event(repo, "user", "approval", f"Approved scope: {args.scope}", args.task_id)
    print(f"Approved '{args.scope}' for task '{args.task_id}'.")
    return 0


def cmd_ask(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    ensure_initialized(repo)
    state = load_state(repo)
    qid = f"q{len(state.get('questions', [])) + 1}"
    state.setdefault("questions", []).append({
        "id": qid,
        "task_id": args.task_id,
        "agent": args.agent,
        "question": args.question,
        "resolved": False,
        "ts": utc_now(),
    })
    save_state(repo, state)
    append_event(repo, args.agent, "question", args.question, args.task_id)
    print(f"Logged question {qid}: {args.question}")
    return 0


def cmd_log(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    ensure_initialized(repo)
    append_event(repo, args.agent, "log", args.message, args.task_id)
    print("Event logged.")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    cfg = read_json(config_path(repo), DEFAULT_CONFIG)
    state = load_state(repo)
    active = active_worker_count(state)
    max_w = int(cfg.get("max_workers", 3))
    print(f"Tri-Agent Orchestrator Status ({repo})")
    print(f"  Worker Pool: {active} / {max_w} active")
    print(f"  Tasks:       {len(state.get('tasks', {}))}")
    for tid, t in state.get("tasks", {}).items():
        wt = f" [wt: {t['branch']}]" if t.get("branch") else ""
        ap = f" [approved: {','.join(t['approvals'])}]" if t.get("approvals") else ""
        print(f"    - {tid:<16} {t['status']:<13} ({t['agent']}){wt}{ap}  {t['title']}")
    open_q = [q for q in state.get("questions", []) if not q.get("resolved")]
    if open_q:
        print(f"  Open Questions ({len(open_q)}):")
        for q in open_q:
            print(f"    ? [{q['id']}] ({q['agent']}) {q['question']}")
    return 0


def run_git(repo: Path, git_args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *git_args],
        cwd=repo,
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )


def cmd_worktree_create(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    ensure_initialized(repo)
    wt_name = f"{args.task_id}-{args.agent}"
    wt_path = worktrees_dir(repo) / wt_name
    branch = f"orch/{wt_name}"
    if wt_path.exists():
        print(f"Worktree already exists: {wt_path}")
        return 0

    proc = run_git(repo, ["worktree", "add", "-b", branch, str(wt_path)])
    if proc.returncode != 0:
        print(f"git worktree add failed:\n{proc.stderr or proc.stdout}", file=sys.stderr)
        return proc.returncode

    state = load_state(repo)
    if args.task_id in state["tasks"]:
        state["tasks"][args.task_id]["worktree"] = str(wt_path)
        state["tasks"][args.task_id]["branch"] = branch
        state["tasks"][args.task_id]["updated_at"] = utc_now()
        save_state(repo, state)
    append_event(repo, args.agent, "worktree_create", f"{wt_path} ({branch})", args.task_id)
    print(f"Created isolated worktree: {wt_path} (branch: {branch})")
    return 0


def cmd_worktree_list(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    proc = run_git(repo, ["worktree", "list"])
    print(proc.stdout or proc.stderr, end="")
    return proc.returncode


def cmd_worktree_remove(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    wt_name = f"{args.task_id}-{args.agent}"
    wt_path = worktrees_dir(repo) / wt_name
    proc = run_git(repo, ["worktree", "remove", str(wt_path)])
    if proc.returncode != 0:
        print(f"git worktree remove failed:\n{proc.stderr or proc.stdout}", file=sys.stderr)
        return proc.returncode
    append_event(repo, args.agent, "worktree_remove", str(wt_path), args.task_id)
    print(f"Removed worktree: {wt_path}")
    return 0


DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tri-Agent Orchestrator</title>
<style>
:root{--bg:#0d1016;--card:#151922;--border:#262c3a;--text:#eef1f6;--muted:#8e98aa;--accent:#4c8df6;--ok:#3fb950;--warn:#d29922;--err:#f85149}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Segoe UI Variable","Segoe UI",system-ui,sans-serif;background:var(--bg);color:var(--text);padding:24px;max-width:1180px;margin:0 auto}
header{display:flex;justify-content:space-between;align-items:center;margin-bottom:20px;gap:12px;flex-wrap:wrap}
h1{font-size:22px;font-weight:600}
.sub{color:var(--muted);font-size:13px;margin-top:2px}
.pill{background:var(--card);border:1px solid var(--border);padding:8px 14px;border-radius:999px;font-size:13px;font-weight:600}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px;margin-bottom:18px}
.card{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:16px}
.card h2{font-size:14px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em;margin-bottom:12px}
.task{border:1px solid var(--border);border-radius:10px;padding:12px;margin-bottom:10px;background:#10141c}
.task:last-child{margin-bottom:0}
.task-top{display:flex;justify-content:space-between;gap:8px;font-weight:600;font-size:14px}
.badge{font-size:11px;padding:2px 8px;border-radius:999px;text-transform:uppercase;font-weight:700}
.st-pending{background:#2b3242;color:#cdd6e5}
.st-in_progress{background:#183a68;color:#7cb3ff}
.st-review{background:#3d2f0e;color:#f5c344}
.st-needs_rework{background:#4d1d20;color:#ff8484}
.st-blocked{background:#4d1d20;color:#ff8484}
.st-done{background:#143d25;color:#66d97e}
.meta{color:var(--muted);font-size:12px;margin-top:6px}
.log{font-family:Consolas,ui-monospace,monospace;font-size:12px;line-height:1.5;max-height:280px;overflow-y:auto}
.log-row{padding:4px 0;border-bottom:1px solid rgba(255,255,255,.04)}
.q{border-left:3px solid var(--warn);padding:8px 12px;margin-bottom:8px;background:rgba(210,153,34,.08);border-radius:6px;font-size:13px}
</style>
</head>
<body>
<header>
  <div>
    <h1>Tri-Agent Orchestrator</h1>
    <div class="sub" id="repoPath">Lade Repository ...</div>
  </div>
  <div class="pill" id="poolPill">Worker Pool: 0 / 3</div>
</header>

<div class="grid">
  <div class="card">
    <h2>Aufgaben &amp; Git-Worktrees</h2>
    <div id="tasks"></div>
  </div>
  <div class="card">
    <h2>Rechte &amp; Freigabegrenzen</h2>
    <div id="perms"></div>
    <h2 style="margin-top:16px">Offene Rückfragen</h2>
    <div id="questions"></div>
  </div>
</div>

<div class="card">
  <h2>Live-Logs (events.jsonl)</h2>
  <div class="log" id="logs"></div>
</div>

<script>
async function refresh(){
  try{
    const res = await fetch('/api/state');
    const data = await res.json();
    document.getElementById('repoPath').textContent = data.state.repo || '';
    const active = Object.values(data.state.tasks || {}).filter(t => t.status === 'in_progress' || t.status === 'review').length;
    document.getElementById('poolPill').textContent = `Worker Pool: ${active} / ${data.config.max_workers}`;

    const tasks = Object.values(data.state.tasks || {});
    document.getElementById('tasks').innerHTML = tasks.length
      ? tasks.map(t => `<div class="task">
          <div class="task-top"><span>${t.id}: ${t.title}</span><span class="badge st-${t.status}">${t.status}</span></div>
          <div class="meta">Agent: <b>${t.agent}</b>${t.branch ? ` · Branch: <code>${t.branch}</code>` : ''}${t.approvals && t.approvals.length ? ` · Freigaben: ${t.approvals.join(', ')}` : ''}</div>
          ${t.notes ? `<div class="meta">${t.notes}</div>` : ''}
        </div>`).join('')
      : '<div class="meta">Noch keine Aufgaben angelegt.</div>';

    const p = data.config.permissions || {};
    document.getElementById('perms').innerHTML =
      `<div class="meta">Terminal-Freigabe: <b>${p.require_terminal_approval ? 'Erforderlich' : 'Automatisch'}</b></div>` +
      `<div class="meta">Netzwerk-Freigabe: <b>${p.require_network_approval ? 'Erforderlich' : 'Automatisch'}</b></div>` +
      `<div class="meta">Git-Push-Freigabe: <b>${p.require_git_push_approval ? 'Erforderlich' : 'Automatisch'}</b></div>`;

    const qs = (data.state.questions || []).filter(q => !q.resolved);
    document.getElementById('questions').innerHTML = qs.length
      ? qs.map(q => `<div class="q"><b>${q.agent}</b> (${q.task_id || '-'}): ${q.question}</div>`).join('')
      : '<div class="meta">Keine offenen Rückfragen.</div>';

    document.getElementById('logs').innerHTML = (data.events || []).slice().reverse()
      .map(e => `<div class="log-row">[${e.ts}] <b>${e.actor}</b> (${e.kind}): ${e.message}</div>`).join('')
      || '<div class="meta">Keine Events vorhanden.</div>';
  }catch(err){}
}
refresh();
setInterval(refresh, 2000);
</script>
</body>
</html>
"""


def cmd_serve(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    cfg = ensure_initialized(repo)
    port = int(args.port or cfg.get("dashboard_port", 47890))

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *msg_args: Any) -> None:
            return

        def _send(self, code: int, ctype: str, body: str) -> None:
            data = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            path = urlparse(self.path).path
            if path == "/api/state":
                payload = {
                    "config": read_json(config_path(repo), DEFAULT_CONFIG),
                    "state": load_state(repo),
                    "events": read_events(repo, limit=100),
                }
                self._send(200, "application/json; charset=utf-8", json.dumps(payload, ensure_ascii=False))
            elif path in {"/", "/index.html"}:
                self._send(200, "text/html; charset=utf-8", DASHBOARD_HTML)
            else:
                self._send(404, "text/plain; charset=utf-8", "Not found")

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Tri-Agent Orchestrator Dashboard: http://127.0.0.1:{port}/ (repo: {repo})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDashboard stopped.")
    finally:
        server.server_close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Tri-Agent Orchestrator Helper")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("init", help="Initialize .orchestrator/ state store")
    sp.add_argument("--repo", default=".")
    sp.add_argument("--max-workers", type=int, default=3)
    sp.set_defaults(func=cmd_init)

    sp = sub.add_parser("task-add", help="Add a task to the shared state store")
    sp.add_argument("task_id")
    sp.add_argument("title")
    sp.add_argument("--agent", default="planner", choices=["planner", "implementer", "reviewer"])
    sp.add_argument("--repo", default=".")
    sp.set_defaults(func=cmd_task_add)

    sp = sub.add_parser("task-update", help="Update task status (enforces max_workers)")
    sp.add_argument("task_id")
    sp.add_argument("status")
    sp.add_argument("--agent", choices=["planner", "implementer", "reviewer"])
    sp.add_argument("--note")
    sp.add_argument("--repo", default=".")
    sp.set_defaults(func=cmd_task_update)

    sp = sub.add_parser("approve", help="Record explicit approval for a scope")
    sp.add_argument("task_id")
    sp.add_argument("scope", choices=sorted(VALID_SCOPES))
    sp.add_argument("--repo", default=".")
    sp.set_defaults(func=cmd_approve)

    sp = sub.add_parser("ask", help="Log an open question for the user")
    sp.add_argument("question")
    sp.add_argument("--agent", default="orchestrator")
    sp.add_argument("--task-id")
    sp.add_argument("--repo", default=".")
    sp.set_defaults(func=cmd_ask)

    sp = sub.add_parser("log", help="Append an event log entry")
    sp.add_argument("agent")
    sp.add_argument("message")
    sp.add_argument("--task-id")
    sp.add_argument("--repo", default=".")
    sp.set_defaults(func=cmd_log)

    sp = sub.add_parser("status", help="Show worker pool and task status")
    sp.add_argument("--repo", default=".")
    sp.set_defaults(func=cmd_status)

    sp = sub.add_parser("worktree-create", help="Create an isolated Git worktree for a worker")
    sp.add_argument("task_id")
    sp.add_argument("agent")
    sp.add_argument("--repo", default=".")
    sp.set_defaults(func=cmd_worktree_create)

    sp = sub.add_parser("worktree-list", help="List Git worktrees")
    sp.add_argument("--repo", default=".")
    sp.set_defaults(func=cmd_worktree_list)

    sp = sub.add_parser("worktree-remove", help="Remove an isolated Git worktree")
    sp.add_argument("task_id")
    sp.add_argument("agent")
    sp.add_argument("--repo", default=".")
    sp.set_defaults(func=cmd_worktree_remove)

    sp = sub.add_parser("serve", help="Run the local web dashboard on 127.0.0.1")
    sp.add_argument("--repo", default=".")
    sp.add_argument("--port", type=int, default=47890)
    sp.set_defaults(func=cmd_serve)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
