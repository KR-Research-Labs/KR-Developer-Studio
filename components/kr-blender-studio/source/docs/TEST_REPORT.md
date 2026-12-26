# KR Blender Studio 1.0.0 — Testreport
Datum: 26.12.2026
Umgebung: Linux x64, GNU g++ 14.2.0, Blender 4.3.2, Python 3.12+ (siehe Laufzeitversion unten).
Kein Windows-, KR-IDE- oder Antigravity-Host in diesem Prüfstand.

| Prüfschritt | Ergebnis |
|---|---|
| C++20 Linux Build -Wall -Wextra -Werror | PASS |
| Python-Syntax und Manifest/MCP-Beispiel-JSON | PASS |
| MCP initialize, notifications/initialized, tools/list (18), ping | PASS |
| Schemafehler und doppeltes Projekt ablehnen | PASS |
| Native Bridge → reales Blender → atomare .blend-Speicherung | PASS |
| Primitive und eigenes Mesh, Transform, Bevel, prozedurales Material | PASS |
| Figur, 13 Knochen, vollständige Vertexgewichtung, keine degenerierten Flächen des Figuren-Basismeshes | PASS |
| Benutzerarmature, automatische Gewichtung, Bone-Keyframes, Walk Cycle | PASS |
| Terrain, Szene, Inventar | PASS |
| PNG-Preview (128², MCP-Image-Inhalt), zwei Animationsframes | PASS |
| GLB, FBX, OBJ, STL erzeugt, Dateien nicht leer | PASS |
| GLB Reimport: zwei Rigs, zwei Actions, mindestens ein Rig mit 13 Bones | PASS |
| USD: Blender meldet fehlendes Build-Feature; erwartete Ablehnung | PASS (Fehlererkennung), tatsächlicher USD-Export NICHT AUSGEFÜHRT |
| Addon: Register, Charakter-Operator, Inspect, Unregister in Blender | PASS |
| Demo: native .blend, GLB, zwei 384² Modellansichten | PASS |
| Windows x64 Win32-Bridge, PowerShell-Installer, KR Compiler IDE v4.3.2 | NICHT AUSGEFÜHRT |
| Antigravity agy plugin validate / UI-Verbindung / tatsächlicher Gemini-Aufruf | NICHT AUSGEFÜHRT |
| Interaktive Addon-Installation unter Windows | NICHT AUSGEFÜHRT |

Die ersten beiden Entwicklungsläufe deckten einen fehlenden Denoiser in der Linux-Distribution und den fehlenden USD-Buildsupport auf. Denoising wurde für die portable Preview deaktiviert. USD wird jetzt über bpy.app.build_options.usd erkannt. Der abschließende Durchlauf ist in evidence/smoke.log dokumentiert. Die USD-Funktion wird bei einem USD-fähigen Blender real ausgeführt und andernfalls explizit übersprungen; sie ist nicht als empirisch bestanden zu bewerten.
Kein Benchmark zur Geschwindigkeit, keine quantitative visuelle Qualitätseinstufung und kein Nachweis der Eignung für fotorealistische Charaktere. Die Demo zeigt einen segmentierten humanoiden Basistyp. Kein automatischer KI-Qualitätsscore.
Windows-Abnahmekriterien: Installation unter H:, GNU-KR-Toolchain-Build ohne Warnungen, TEST.ps1 -AnimationRender, im Antigravity-Workspace 18 erkannte Tools, ein Gemini-Aufruf new_scene → create_character → render_preview → export_asset mit sichtbarer PNG-Antwort. USD bei passendem Blender-Build prüfen. Verify-Systemschreibzugriffe auf C: separat, falls erforderlich.
Python 3.12.16
