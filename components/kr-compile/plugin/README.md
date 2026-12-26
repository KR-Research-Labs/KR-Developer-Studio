# KR Compile IDE Plugin für Antigravity

Dieses Plugin rüstet Antigravity und seine KI-Agenten für die **KR Unified Language (`.kr`)** und die lokale **KR Compiler IDE für Windows** aus.

---

## Funktionen

1. **Agenten-Regeln (`rules/AGENTS.md`)**:
   - Vollständige FFI-Regeln für die nahtlose Mehrsprachenfusion (C++20, Rust, Go und Python) in einer Quelldatei oder modularen `*.krproject`-Projekten.
   - Strikte Prüfung von Typmapping, Ownership, Single-Entry (`main`) und fehlertoleranter FFI.

2. **Agenten-Skill (`skills/kr-compile/SKILL.md`)**:
   - Progressive Unterweisung für den Agenten bei der Erstellung, Validierung und Fehlerdiagnose von KR-Code.

3. **Integrierter CLI-Assistent (`kr`)**:
   - `kr check <datei.kr|ordner>`: Prüft Quelltexte auf Symbolkollisionen, FFI-Kompatibilität und Entry-Point-Gültigkeit.
   - `kr new <Name> [--type console|gui|modular]`: Erstellt sofort kompilierbare Projekt-Templates (Konsole, SDL3-GUI, Modulare Enterprise-Struktur).
   - `kr build <ordner> --target WINDOWS`: Kompiliert über die Headless-Schnittstelle der installierten KR Compiler IDE.
   - `kr doctor`: Prüft Runtime, JAR und Toolchain der KR Compiler IDE.
   - `kr status <ordner>`: Liest den Build-Log aus `KR_BUILD/build.log` und vorhandene Ergebnisdateien aus.

---

## Dateistruktur des Plugins

```text
~/.gemini/config/plugins/kr-compile/
├── plugin.json
├── README.md
├── rules/
│   └── AGENTS.md
└── skills/
    └── kr-compile/
        ├── SKILL.md
        └── scripts/
            ├── kr_tool.py
            └── kr.cmd
```

## Windows-Compiler einrichten

Der Helfer sucht den Compiler zuerst in `KR_COMPILER_HOME`, danach in
`H:\KR-Compiler\KR-Compiler-Windows-x64-v4.3.1` und
`C:\KR-Compiler\KR-Compiler-Windows-x64-v4.3.1`.

Für `kr` als Terminalbefehl kopiere `skills\kr-compile\scripts\kr.cmd` nach
`%USERPROFILE%\.gemini\antigravity\bin\kr.cmd`, stelle den Ordner im Benutzer-
`PATH` bereit und starte Antigravity neu. Der Starter findet die installierte
`kr_tool.py` automatisch. Details stehen in [INSTALLATION.md](INSTALLATION.md).
Alternativ kann ein Agent stets direkt `python skills\kr-compile\scripts\kr_tool.py`
ausführen.

Eine vollständige Installation und die Release-Prüfschritte stehen in
[INSTALLATION.md](INSTALLATION.md).

Ein dokumentierter End-to-End-Nachweis – Erstellen, Prüfen, Kompilieren und
Ausführen eines C++/Rust/Go-Projekts – steht in [VALIDATION.md](VALIDATION.md).

```powershell
$env:KR_COMPILER_HOME = 'H:\KR-Compiler\KR-Compiler-Windows-x64-v4.3.1'
python skills/kr-compile/scripts/kr_tool.py doctor
python skills/kr-compile/scripts/kr_tool.py check C:\src\mein-projekt
python skills/kr-compile/scripts/kr_tool.py build C:\src\mein-projekt --target WINDOWS
python skills/kr-compile/scripts/kr_tool.py status C:\src\mein-projekt
```
