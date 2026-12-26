# Tri-Agent Orchestrator Rules

When this plugin is active and the user invokes the orchestrator workflow:

1. **Worker-Pool Limit**: Never launch more than `max_workers` (default: `3`) concurrent subagents at the same time. Respect the value configured in `.orchestrator/config.json` if present.
2. **Isolated Git Worktrees**: Never let multiple write-capable agents edit the same working tree simultaneously. Every implementation task MUST run inside its own Git worktree created under `.orchestrator/worktrees/<task_id>-<agent>`.
3. **Shared State & Logging**: Track task states (`pending`, `in_progress`, `review`, `needs_rework`, `blocked`, `done`) in `.orchestrator/state.json` and append important decisions/questions to `.orchestrator/events.jsonl`.
4. **Permission & Approval Boundaries**:
   - **Terminal**: Do not run destructive shell commands without explicit user approval.
   - **Network**: Do not perform external package downloads or API mutations without explicit approval when `require_network_approval` is `true`.
   - **Git Push**: Never run `git push`, `git push --force`, or delete remote branches without explicit user approval (`require_git_push_approval` is always `true` by default).
5. **Rework Loop**: If Agent 3 (`reviewer`) reports `NEEDS_REWORK`, send the concrete findings back to Agent 2 (`implementer`) in the same worktree and re-run review after fixes.
6. **No App Patching**: Operate strictly through documented Antigravity plugin features, subagent delegation, and local workspace tools.
