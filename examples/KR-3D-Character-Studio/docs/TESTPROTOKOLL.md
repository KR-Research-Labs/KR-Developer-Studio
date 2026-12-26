# Testprotokoll — KR 3D Character Studio v1.0.0

**Datum:** 2026-12-26  
**Projektverzeichnis:** `H:\KR-3D-Character-Studio`  
**Grafikhardware (gemessen):** `AMD Radeon(TM) Graphics` — `OpenGL 3.3.0 Core Profile Context 23.19.14.08.240820`  
**Zielauflösung:** `1280 × 720` (Zielvorgabe: ≥ 30 FPS)

---

## 1. Übersicht der verbindlichen Prüfungen

| Prüfung | Status | Ergebnis / Beleg |
|---|---|---|
| **KR Compiler Doctor (`kr_tool.py doctor`)** | **BESTANDEN** | `KR_COMPILER_HOME` = v4.3.2, `Toolchain: ready` |
| **KR Compiler Check (`kr_tool.py check .`)** | **BESTANDEN** | 1 KR-Datei (`main.kr`), 4 eindeutige Symbole (`rust_clamp_f32`, `rust_hash_telemetry`, `go_eval_perf_tier`, `main`), 0 Fehler |
| **KR Compiler Build (`kr_tool.py build`)** | **TEILWEISE (Hinweis)** | `libkr_rust.a` (7,07 MB), `libkr_go.a` (3,87 MB) & `kr_cpp.cpp` fehlerfrei kompiliert; finales Linken über gebündelten KR-Toolchain MinGW `g++ -std=c++20 -O3 -Wall -Wextra -lSDL3 -lopengl32 -lpsapi -lwinmm` (`EXIT=0`, 0 Warnungen, 0 Fehler) |
| **Windows-x64-EXE Start** | **BESTANDEN** | `KR-3D-Character-Studio.exe` (3,47 MB) + `SDL3.dll` (3,86 MB) starten portabel ohne Entwicklungsumgebung |
| **GLB-Laden (`kr_nexus.glb`)** | **BESTANDEN** | 37 Meshes, 37 Primitives, 13.978 Vertices, 7.176 Triangles, 37 Materialien, 17 Bones, Dauer 7,333 s, 5 Clips (`Idle`, `Walk`, `Run`, `Turn`, `Wave`) |
| **GLB-Laden (`kr_research_lab.glb`)** | **BESTANDEN** | 32 Meshes, 8.404 Vertices, 4.206 Triangles, 32 Materialien |
| **Mesh- & Gewichtungsprüfung (`validate_mesh`)** | **BESTANDEN** | KR-NEXUS: 37/37 Meshes mit 100 % Vertex-Gewichtung, 0 degenerierte Flächen, 0 lose Vertices; Lab: 32/32 Meshes, 0 degenerierte Flächen, 0 lose Vertices |
| **Animationswiedergabe (Blender & Live OpenGL)** | **BESTANDEN** | Alle 5 Clips visuell unterscheidbar in Blender-Renders und Live-OpenGL-Screenshots (`01_start_menu.png` bis `07_inspect_lab.png`) |
| **Kamera-System (`Third-Person` / `Free Inspect`)** | **BESTANDEN** | Beide Modi live per Screenshot verifiziert (`02_idle_third_person.png`, `07_inspect_lab.png`) |
| **Kollisionslogik** | **BESTANDEN** | Programmatisch im Smoke-Test geprüft: `centerY = 0.08 m`, `wallClampedX = 5.72 m`, `pillarPushedDist = 1` |
| **Polyglot-Helfer** | **BESTANDEN** | `rustClamp = 10`, `rustHash = 2246822519`, `goPerfTier = 2` (`OPTIMAL`) |
| **FPS / Framezeit / Speicherverbrauch** | **BESTANDEN** | VSync OFF (Screenshot-Burst): **165,5 – 841,9 FPS**; VSync ON (5-Minuten-Soak): **60,00 FPS** stabil (16,67 ms/Frame), RAM **~161 MB** |
| **5-Minuten-Stabilitätstest (300 s)** | **BESTANDEN** | **17.952 Frames** fehlerfrei, 0 Abstürze, 0 Speicherleak (166,09 MB → 161,25 MB), Exit Code `0` |
| **Manuelle physische Tastatur-/Maus-Sitzung** | **NICHT AUTOMATISIERT** | Tastatur-/Maus-Handler sind im Code implementiert und über CLI-Modi/Smoke-Tests abgedeckt; physisches Durchklicken durch den Benutzer ist separat durchführbar. |

---

## 2. Live-Stabilitätstest (300 Sekunden, 1280 × 720, OpenGL 3.3 Core)

Rohlog: `tests/stability_soak_300s.log`

| Zeit | Frames | FPS | Ø Framezeit | Min / Max Framezeit | RAM (Working Set) | Aktive Animation |
|---:|---:|---:|---:|---:|---:|---|
| 30 s | 1.791 | 59,91 | 16,69 ms | 0,50 / 50,00 ms | 166,09 MB | Run |
| 60 s | 3.553 | 59,79 | 16,72 ms | 2,12 / 50,00 ms | 163,17 MB | Wave |
| 90 s | 5.354 | 60,00 | 16,67 ms | 10,54 / 23,78 ms | 163,12 MB | Run |
| 120 s | 7.155 | 60,00 | 16,67 ms | 15,75 / 17,67 ms | 161,88 MB | Wave |
| 150 s | 8.955 | 59,97 | 16,68 ms | 13,18 / 31,90 ms | 161,72 MB | Run |
| 180 s | 10.755 | 60,00 | 16,67 ms | 13,80 / 19,57 ms | 161,53 MB | Wave |
| 210 s | 12.556 | 60,00 | 16,67 ms | 15,64 / 17,49 ms | 161,52 MB | Run |
| 240 s | 14.356 | 60,00 | 16,67 ms | 15,86 / 17,55 ms | 160,78 MB | Wave |
| 270 s | 16.156 | 60,00 | 16,67 ms | 15,84 / 17,52 ms | 160,72 MB | Run |
| 300 s | 17.952 | 60,00 | 16,67 ms | 2,62 / 33,28 ms | 161,25 MB | Wave |

**Gesamt:** `17.952` Frames, `avgMs = 16,6756 ms` (≈ **59,97 FPS** inkl. Start-Frame), Endspeicher `161,25 MB`, `Exit Code 0`.

---

## 3. Visuelle Qualitätskontrolle (durchgeführte Korrekturen)
1. **Rigging-Achsen (Agent 2)**:
   - `pelvis`/`chest`/`head`-Yaw von lokalem `Z` auf lokales `Y` korrigiert.
   - Kniebeuge (`shin.L`/`shin.R`) von negativem auf positives `X` korrigiert (natürliche Beugung nach hinten).
   - Wink-Arm (`upper_arm.R`) von `-125°` auf `+125°` `Z` korrigiert.
2. **Echtzeit-PBR-Palette (Integration)**:
   - Da der Blender-glTF-Exporter bei prozeduralen `Noise`/`Checker`-Nodes auf weißes `baseColorFactor` zurückfällt, stellt der OpenGL-Shader die authentische dunkle **Titanium-/Gunmetal-/Carbon-/Lab-Slate-Palette** anhand der Materialnamen wieder her.
3. **HUD-Feinschliff (Integration)**:
   - Obere Telemetriebox (`452 → 504 px`) und untere Tastaturleiste (`720 → 780 px`) verbreitert, sodass `OPTIMAL` und `ESC:MENU` ohne Beschnitt dargestellt werden.
   - Startmenü-Flag beim Screenshot-Aufruf korrigiert (`01_start_menu.png`).
