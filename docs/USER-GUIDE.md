# User Guide — KR Developer Studio v1.0.0

## `/kr-compile` — Multilingual Native Builds
```powershell
set "KR_COMPILER_HOME=H:\KR-Developer-Studio\kr-compile"
python "%USERPROFILE%\.gemini\config\plugins\kr-compile\skills\kr-compile\scripts\kr_tool.py" doctor
python "%USERPROFILE%\.gemini\config\plugins\kr-compile\skills\kr-compile\scripts\kr_tool.py" check H:\my-kr-project
python "%USERPROFILE%\.gemini\config\plugins\kr-compile\skills\kr-compile\scripts\kr_tool.py" build H:\my-kr-project --target WINDOWS
```

## `/orchestrate` — Multi-Agent Worker Pool (`max_workers = 3`)
```powershell
H:\KR-Developer-Studio\orchestrate\orchestrator.cmd init --repo H:\my-project --max-workers 3
H:\KR-Developer-Studio\orchestrate\orchestrator.cmd task-add t1 "Implement feature" --agent implementer --repo H:\my-project
H:\KR-Developer-Studio\orchestrate\orchestrator.cmd worktree-create t1 implementer --repo H:\my-project
H:\KR-Developer-Studio\orchestrate\orchestrator.cmd serve --repo H:\my-project --port 47890
```
Open `http://127.0.0.1:47890/` for the live progress dashboard.

## `/kr-blender-studio` — 18 Local Blender MCP Tools
Available MCP tools include: `new_scene`, `setup_scene`, `create_mesh`, `create_character`, `create_terrain`, `create_material`, `mesh_modifier`, `transform_object`, `create_armature`, `auto_weight`, `create_animation`, `walk_cycle`, `inspect_scene`, `validate_mesh`, `render_preview`, `render_animation`, `export_asset`, and `save_project`.

## `/mre-axioma` — Math_re Formula Research

The AXIOMA component includes the native MathResearchEngine and its canonical
Git-LFS formula corpus. Do not copy or replace `data\math_re\research.sqlite`;
the plugin opens it read-only and writes new candidate databases and run
artifacts separately.

```powershell
python "H:\KR-Developer-Studio\.agents\plugins\mre-axioma\skills\mre-axioma\scripts\mre_axioma.py" status
python "H:\KR-Developer-Studio\.agents\plugins\mre-axioma\skills\mre-axioma\scripts\mre_axioma.py" discover --count 32 --strategy cross_domain
python "H:\KR-Developer-Studio\.agents\plugins\mre-axioma\skills\mre-axioma\scripts\mre_axioma.py" research --agents 4 --topic "Develop a source-bound algebraic hypothesis."
```

Report source IDs, numerical result, revision result and Lean result separately.
`NUMERIC_SURVIVED` is not a formal proof.
