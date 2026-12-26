# Antigravity Integration — KR Developer Studio v1.0.0

KR Developer Studio installs strictly as standard **workspace-local Antigravity plugins** under `<install-dir>\.agents\plugins\`, without patching the Antigravity desktop application or writing plugin state into a user profile on `C:`.

## Installed Plugin Directories
- `kr-compile` — provides `/kr-compile`, `rules/AGENTS.md`, and `kr_tool.py`
- `tri-agent-orchestrator` — provides `/orchestrate`, `agents/{planner,implementer,reviewer}.md`, `rules/AGENTS.md`, and `orchestrator.py`
- `kr-blender-studio` — provides `/kr-blender-studio`, `mcp_config.json` (generated dynamically by the installer), and the local Blender MCP server (18 tools)
- `mre-axioma` — provides `/mre-axioma`, source-bound Math_re discovery, numeric verification, role revision and local Lean-status reporting

## Verification Inside Antigravity
1. Open **Customizations → Plugins** and confirm all four plugins are enabled.
2. Test `/kr-compile` with `kr doctor`.
3. Test `/orchestrate` by initializing `.orchestrator/` with `max_workers = 3`.
4. Test `/kr-blender-studio` by running `inspect_scene` or `new_scene` via the MCP server.
5. Test `/mre-axioma` with `python skills/mre-axioma/scripts/mre_axioma.py status`; it must report a readable Math_re source database.

> *Disclaimer:* KR Developer Studio is developed by KR Research Labs and is not an official Google product.
