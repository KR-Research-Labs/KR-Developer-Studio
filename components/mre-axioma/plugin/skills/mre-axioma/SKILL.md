---
name: mre-axioma
description: Use the local MRE AXIOMA and Math_re engine for source-bound mathematical hypothesis discovery, numerical falsification, role-based revision, and local Lean verification. Use when a task asks to research or develop formulas with Math_re/AXIOMA.
---

# MRE AXIOMA Research Skill

Use the local helper:

```powershell
python "<plugin-root>\skills\mre-axioma\scripts\mre_axioma.py" <command>
```

## Workflow

1. Inspect availability:

   ```powershell
   python ...\mre_axioma.py status
   ```

2. Generate a source-bound candidate pool when the task calls for new
   mathematical relations:

   ```powershell
   python ...\mre_axioma.py discover --count 32 --strategy cross_domain --seed 41
   ```

3. Ask AXIOMA's four roles to analyse a selected question. State domain,
   assumptions, target relation, desired counterexamples and required output
   fields. Do not request a Lean proof if `status` reports Lean unavailable.

   ```powershell
   python ...\mre_axioma.py research --agents 4 --tokens 1024 --topic "..."
   ```

4. Inspect the returned run directory. Treat an unstructured role, a rejected
   revision or an empty verification report as an unfinished research cycle.

5. Produce a self-contained HTML dossier only after the artifacts have been
   inspected:

   ```powershell
   python ...\mre_axioma.py report --run "<run-dir>"
   ```

## Required reporting

Report the source candidate IDs, tested formula, numerical status, revision
decision and Lean status separately. Never silently replace a failed Lean proof
with an LLM explanation.
