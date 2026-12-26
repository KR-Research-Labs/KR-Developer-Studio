# Tri-Agent Orchestrator (Antigravity Plugin)

Offizielles Antigravity-Plugin für ein **Orchestrator-System mit festem Worker-Pool** (Standard: **max. 3 parallele Unteragenten**) — komplett ohne Patchen der Antigravity-Desktop-App.

## Architektur

```text
Antigravity Desktop / CLI  ──►  Lokales Dashboard (127.0.0.1:47890)
          │
     Orchestrator (Skill: orchestrate)
      ├─ Agent 1: planner      (Analyse & Planung, Read-only)
      ├─ Agent 2: implementer  (Implementierung im isolierten Git-Worktree)
      └─ Agent 3: reviewer     (Tests, Review & Sicherheitsprüfung)
          │
     .orchestrator/
      ├── config.json   (max_workers=3, Freigabe-Policies)
      ├── state.json    (Gemeinsamer Aufgaben- & Statusspeicher)
      ├── events.jsonl  (Strukturierte Logs & Rückfragen)
      └── worktrees/    (Isolierte Git-Worktrees pro Agent)
```

## Funktionen

- **Einstellbare Parallelitätsgrenze** (`max_workers`, Standard: `3`)
- **Isolierte Git-Worktrees** pro Implementierungs-Aufgabe (keine gegenseitigen Überschreibungen)
- **Gemeinsamer Aufgaben- & Statusspeicher** mit atomarem Speichern
- **Rechte- & Freigabegrenzen** für `terminal`, `network` und `git-push`
- **Lokales Web-UI** für Fortschritt, Worker-Pool, Logs & Rückfragen (`orchestrator.py serve`)
