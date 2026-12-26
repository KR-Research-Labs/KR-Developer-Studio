---
name: orchestrate
description: Orchestrates a fixed worker pool (default max 3 parallel subagents: planner, implementer, reviewer) with isolated Git worktrees, a shared task/state store, approval gates for terminal/network/git-push, and a local progress dashboard. Use when the user asks to run the Tri-Agent Orchestrator, coordinate parallel subagents in isolated worktrees, manage worker pool status, or launch the local orchestrator dashboard.
---

# Tri-Agent Orchestrator Skill

Use this skill to coordinate up to `max_workers` (default: **3**) parallel subagents cleanly without patching the Antigravity desktop app.

## Helper CLI Path

```powershell
python "%USERPROFILE%\.gemini\config\plugins\tri-agent-orchestrator\skills\orchestrate\scripts\orchestrator.py" <command> ...
```

## Standard Workflow

1. **Initialize the shared state store** (once per repository):
   ```powershell
   python "...\orchestrator.py" init --repo "<workspace>" --max-workers 3
   ```
   Creates `.orchestrator/config.json`, `.orchestrator/state.json`, `.orchestrator/events.jsonl`, and `.orchestrator/worktrees/`.

2. **Add & track tasks**:
   ```powershell
   python "...\orchestrator.py" task-add "<task-id>" "<short title>" --repo "<workspace>"
   python "...\orchestrator.py" status --repo "<workspace>"
   ```

3. **Dispatch workers (respecting `max_workers = 3`)** using `invoke_subagent`:
   - **Agent 1 (`planner`)** — Read-only analysis & file-level plan (no worktree needed).
   - **Agent 2 (`implementer`)** — Create an isolated Git worktree FIRST:
     ```powershell
     python "...\orchestrator.py" worktree-create "<task-id>" implementer --repo "<workspace>"
     ```
     Pass the exact worktree path to `invoke_subagent` so Agent 2 edits ONLY inside that isolated worktree.
   - **Agent 3 (`reviewer`)** — Inspect Agent 2's worktree (`git diff`, tests, security checklist) and return `VERDICT: PASS`, `NEEDS_REWORK`, or `BLOCKED`.

4. **Rework loop**:
   - If Agent 3 returns `NEEDS_REWORK`, update task status to `needs_rework`, send the numbered findings back to Agent 2 via `send_message` (reusing the same worktree), and re-run Agent 3 after fixes.
   - Never run more than `max_workers` subagents concurrently.

5. **Permission & approval gates**:
   - Before any destructive terminal command, external network action, or `git push`, ask the user explicitly and record approval only after they confirm:
     ```powershell
     python "...\orchestrator.py" approve "<task-id>" git-push --repo "<workspace>"
     ```

6. **Optional Local Progress Dashboard**:
   Start the zero-dependency local dashboard (default `http://127.0.0.1:47890/`):
   ```powershell
   python "...\orchestrator.py" serve --repo "<workspace>" --port 47890
   ```
   Shows worker pool slots (e.g. `2 / 3`), task board, approvals, live logs, and open questions.

7. **Clean up finished worktrees** (only after merging or user confirmation):
   ```powershell
   python "...\orchestrator.py" worktree-remove "<task-id>" implementer --repo "<workspace>"
   ```
