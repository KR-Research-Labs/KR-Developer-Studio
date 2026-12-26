# MRE AXIOMA Research Rules

When this plugin is active, use AXIOMA as a local research instrument, not as
an authority that may invent mathematical facts.

1. Begin with `mre_axioma.py status`. Do not claim Math_re or Lean availability
   unless the reported local paths are ready.
2. For original formula exploration, run `discover` first. Preserve the emitted
   discovery database and candidate IDs in the research record.
3. Use `research --agents 4` only for a precise research question. Require each
   role to return a source-bound, structured candidate with a non-trivial
   numeric test object.
4. Read `team_outcome.json`, `verification_report.json`, `revision_decisions.json`
   and `math_re_formalization_ledger.json` before summarising a run.
5. Feed every accepted numeric result and every counterexample into the next
   revision. A response that contradicts its own verified test must be revised
   or rejected.
6. Never label `NUMERIC_SURVIVED` as proved. Only a successful local Lean check
   may be reported as `FORMALLY_PROVEN`.
7. Keep all generated databases, runs, temporary files and reports below the
   configured `MRE_AXIOMA_HOME`. Do not use C:, H:, F: or a profile directory
   as AXIOMA runtime storage.
