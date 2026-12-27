# KR Blender Studio 1.0.0
KR Research Labs — lokales, agentengesteuertes 3D-Authoring.

## Installieren (Windows 11 x64)

Das ZIP nach **H:\KR-Blender-Studio** entpacken (dort müssen INSTALL.ps1, native, plugin usw. liegen, nicht eine zusätzliche Ebene).
Voraussetzungen: bereits vorhandenes Antigravity, Blender 4.3.2 x64 (portable ZIP auf H:), KR-Toolchain mit GNU g++ auf H:, Python 3.10+ (Blenders mitgeliefertes Python wird normalerweise automatisch gefunden).
Keine Downloads, pip, npm, globalen Registrierungen, Administratorrechte oder Installer auf C:. Der Installer schreibt Projekt-, Build-, Konfigurations- und temporäre Dateien nach H:. Windows, Treiber und bereits installierte Antigravity können unabhängig davon systemeigene Daten schreiben; ein absolutes Verbot sämtlicher Schreibzugriffe durch fremde Prozesse ist damit nicht bewiesen.

In PowerShell:
```powershell
Set-Location H:\KR-Blender-Studio
.\INSTALL.ps1 -Blender 'H:\Blender\blender.exe' -Compiler 'H:\KR-Toolchain\bin\g++.exe'
.\TEST.ps1 -AnimationRender
```
Die tatsächlichen Pfade zu deiner Blender-Installation und dem g++ der KR Compiler IDE v4.3.2 einsetzen. Die native Bridge ist Standard-C++20 und verwendet keinen fremden JSON-Parser. Bei abweichendem Python-Pfad -Python 'H:\...\python.exe' angeben. Alternativ ist -CompilerKind MSVC vorgesehen, falls eine bereits auf H: eingerichtete passende Toolchain existiert.

INSTALL.ps1 baut bin\kr_bridge.exe (Warnings-as-errors), schreibt runtime.json und plugin\mcp_config.json und kopiert das Plugin nach H:\KR-Blender-Studio\.agents\plugins\kr-blender-studio. Öffne H:\KR-Blender-Studio als vertrauenswürdigen Workspace im Antigravity IDE, lade das Fenster neu und kontrolliere das Plug-in im Customizations-Bereich und die MCP-Verbindung. Für ein anderes Projekt auf H: gib -Workspace 'H:\DeinSpiel' an. Projekte liegen dann unter diesem Workspace\projects.

Falls deine Antigravity-Version den Workspace-Plugin-Loader nicht bereitstellt, kopiere den einzelnen Server-Eintrag aus plugin\mcp_config.json in die vorhandene Workspace-Datei .agents\mcp_config.json (bestehende Einträge erhalten, nicht beide Varianten gleichzeitig einschalten). Die offizielle Antigravity-CLI kann mit einem vorhandenen agy ausführbaren Programm das Plugin prüfen:
```powershell
agy plugin validate H:\KR-Blender-Studio\plugin
```
Kein globales agy plugin install in diesem Installer, weil dessen globaler Speicher auf C: liegen kann. Die Dokumentation beschreibt lokale Plugin-Ordner im Workspace. Zur Deinstallation .\UNINSTALL.ps1; Projekte bleiben erhalten. Vor erneuter Installation zuerst deinstallieren. Schließe vorher aktive MCP-Sessions.

## Blender-Addon
Das mitgelieferte KR-Blender-Addon.zip kann in Blender 4.3 über Preferences > Add-ons > Install from Disk installiert und aktiviert werden. Verwende dafür eine portable Blender-Konfiguration auf H: (BLENDER_USER_CONFIG, BLENDER_USER_SCRIPTS, BLENDER_USER_DATAFILES auf H: setzen, siehe START_BLENDER.ps1). Im 3D-Viewport N-Taste > KR Studio: humanoiden Charakter einfügen, Szene inspizieren. Der MCP-Worker benutzt denselben bpy-Engine-Code ohne Addon-Aktivierung. Das Addon bietet keine Live-Synchronisation mit einer geöffneten Datei; nach MCP-Änderungen die gespeicherte scene.blend neu öffnen. Für MCP muss Blender nicht geöffnet sein.

## Beispielprompt
> Erstelle ein neues Projekt KrythScout. Modellier einen stilisierten humanoiden Kundschafter mit eigenem Material und einem kleinen Terrain. Erzeuge zwei Gehzyklen, richte Kamera und Licht ein, rendere Vorder- und Dreiviertelansicht, prüfe die Mesh-Topologie und exportiere GLB. Gib mir die Pfade zur nativen Blender-Datei und zur Exportdatei.

## Architektur
Antigravity (JSON-RPC/MCP stdio) → mcp_server.py (stdlib, Validierung, Serialisierung, Jobverwaltung) → kr_bridge.exe (C++20, direkter Prozessstart, Windows Job Object) → Blender im Hintergrund → worker.py → kr_blender/engine.py (bpy).

Ein Projekt besitzt scene.blend, geschrieben über einen temporären Blender-Save und atomaren Dateiaustausch. Projekte werden durch einen einfachen Ordner-Lock vor gleichzeitigen MCP-Jobs geschützt. Bei abruptem Serverabbruch kann ein stale .lock verbleiben; nur nach Prüfung, dass kein Job mehr läuft, manuell löschen. Keine Netzwerkserver, keine freie Python-Ausführung per MCP, keine beliebigen Pfade durch Toolargumente. Der lokale Benutzer vertraut dem installierten Blender und dem Projektordner; dies ist keine Sandbox gegen manipulative lokale Prozesse oder bösartige .blend-Dateien. Kein Import fremder Blend-Dateien als Tool.
Blender-Konfiguration, Joblogs und temporäre Dateien bleiben lokal. Blender-Python und Prozess-IPC sind hier technisch begründet; C++ enthält die native Prozesssteuerung. Anstelle einer ständig laufenden Named-Pipe-Verbindung wird die robuste transaktionale Dateischnittstelle verwendet. Jedes Tool startet Blender neu; dafür keine persistente Hintergrundinstanz und kein dauerhaft offenes IPC-Netzwerk.

## Werkzeuge (46)
- new_scene / save_project: neue Szene, persistenter nativer Projektpfad
- import_asset / inspect_asset / normalize_asset: lokaler OBJ-, GLB- oder glTF-Import sowie nachvollziehbare Asset-Inventur und Transform-/Ursprungs-Normalisierung
- import_pbr_textures: lokale PBR-Texturzuweisung aus einem absoluten Verzeichnis (Base Color, Normal, Roughness, Metallic, AO, Emission)
- ensure_uv / generate_lod / bake_texture: UV-Erzeugung, nichtdestruktive LOD-Kopien und CPU-Cycles-Baking als lokale PNG
- create_mesh: Primitive und eigene Vertex-/Face-Listen
- transform_object / mesh_modifier: Position, Rotation, Skalierung; Subdivision, Bevel, Decimation, Solidify
- create_material: PBR-Basisfarbe, Metall, Rauheit, Noise/Checker
- create_character: stilisierte segmentierte 13-Knochen-Figur mit deterministischen Gewichten (kein hochrealistischer organischer Sculpt)
- create_armature / auto_weight: eigene Knochensysteme und robuste Blender-Autogewichtung mit Heat-, Proxy-Transfer- und Envelope-Fallback
- create_animation / walk_cycle / retarget_animation: Objekt-/Bone-Keyframes, prozeduraler In-place-Zyklus und abgetastetes Retargeting zwischen kompatiblen Rigs
- generate_idle / generate_walk / generate_run / generate_jump / generate_fly / generate_turn / generate_emote: benannte native Actions für grundlegende Charakterbewegungen und Gesten
- setup_foot_ik / blend_animations: lokale IK-Fußziele und Blender-NLA-Übergänge zwischen gespeicherten Actions
- configure_animation_states / set_animation_state / list_animations / audit_animation: expliziter Zustandsautomat sowie Bibliotheks- und Loop-/Root-Motion-/Fußdrift-Prüfung
- save_pose / apply_pose / list_poses: szenelokale Pose-/Animationsbibliothek mit optionalen Keyframes
- create_terrain: deterministische Gitterlandschaft
- list_studio_presets / create_country_studio / inspect_studio: acht lokale, länderspezifisch inspirierte Präsentationsstudios mit Character- und Genre-Anpassung
- setup_scene: Kamera, 3 Lichtquellen, Weltlicht, FPS
- inspect_scene / validate_mesh: Szeneninventar, Topologie und Gewichtungsabdeckung
- quality_audit: Topologie-, UV-, Material-, Gewichtungs- und Dreiecksbudget-Prüfung für Mobile, Desktop oder Cinematic
- render_preview / render_animation: echte PNG-Vorschau bzw. PNG-Framefolge; MCP-Preview enthält Bilddaten
- export_asset: GLB, FBX, OBJ, STL, USD (formatabhängig, nicht jedes Format bewahrt Rig/Animation)

Positionen in Blender-Einheiten, Rotationen in Grad. Blender-Rendering nutzt CPU-Cycles, 4 Threads, 12 Samples, 128–1024 px; auf deiner Vega-GPU wird kein ungetesteter HIP-Support vorausgesetzt. Vorschauen sind auf Qualitätssichtung ausgelegt, nicht finale Produktionsrenderings.
Die visuelle Qualität bewertet der Antigravity-Agent anhand des MCP-Bildes; Blender liefert zusätzlich Topologiemessungen, profilbasierte Qualitätsberichte und Bewegungs-Audits. Acht austauschbare Länder-Studio-Presets erzeugen lokale Präsentationsumgebungen, nicht fotorealistische Rekonstruktionen bestimmter Orte. IK-Fußziele und NLA-Übergänge sind enthalten, aber keine automatische Retopologie, UV-Überlappungsprüfung, Selbstüberschneidungsanalyse oder Motion-Capture. Der Demo-Walkcycle hat keine physikalische Fußkontakt-/IK-Korrektur. Das Addon ist bewusst klein; die vollständigen 46 Tools liegen im MCP.

`auto_weight` nutzt standardmäßig Heat Weights. Bei unvollständiger Gewichtung berechnet es die Gewichte auf einer temporären, bei 0,0005 geschweißten Proxy-Kopie und überträgt ausschließlich Vertex Groups über die nächstgelegene Flächeninterpolation zurück auf das Original. Dadurch bleiben UVs, Materialien und Originaltopologie erhalten. Scheitert auch dieser Weg, folgt Blender Envelope Weighting. Der Rückgabewert dokumentiert verwendete Methode und verworfene Versuche. Das ist eine robuste Fallback-Kette, keine Garantie für korrekte Deformation beliebiger KI-Geometrie oder eines unpassenden Rigs; vor Export sind Sichtprüfung und Animation-Audit erforderlich.

## Reproduzierbarkeit
Linux-Test: `./BUILD_LINUX.sh && python3 -B tests/smoke.py --animation-render` (Blender 4.3.2, g++ 14+, Python 3.10+). Windows: TEST.ps1. Die Suite benutzt jedes Tool über einen echten stdio-MCP-Client, prüft erwartete Fehler, tatsächliche Dateien, PNG-Header, Rig und Vertexgewichte. Testprojektnamen sind zufällig, Terrain-Seed fest. Testausgaben und Logs liegen unter projects bzw. test-projects. Siehe docs/TEST_REPORT.md für den tatsächlich ausgeführten Stand.
Die Windows-/KR-/Antigravity-Abnahme ist separat erforderlich; keine Windows-EXE wird vorgetäuscht.

## Offizielle Spezifikationen
- https://antigravity.google/docs/build-plugins/ (Manifest, mcp_config.json, Workspace-Plugins)
- https://antigravity.google/docs/plugins/ (Workspace-Installation)
- https://antigravity.google/docs/build-mcp-servers/ (stdio, Tool-Timeouts, Test)
- https://antigravity.google/docs/mcp/ (Workspace-Config-Fallback)
- https://docs.blender.org/api/4.3/ (bpy)
- https://modelcontextprotocol.io/specification/2025-06-18

## Beispiel und zusätzliche Prüfungen
examples/KR_Scout.blend und KR_Scout.glb stammen aus dem echten MCP-Demo-Lauf. Die PNGs zeigen dieselbe Rig-Figur aus zwei Perspektiven. Erzeuge sie erneut mit tests/demo.py.
Für den Zusatztest unter Linux:
```bash
blender -b --factory-startup --disable-autoexec --python-exit-code 17 --python tests/check_addon.py
blender -b --factory-startup --disable-autoexec --python-exit-code 17 --python tests/check_glb.py -- /absoluter/pfad/zum/smoke-test/asset.glb
```
USD setzt einen Blender-Build mit aktivierter USD-Unterstützung voraus; inspect_scene meldet die verfügbaren Formate. Der getestete Linux-Build besitzt sie nicht.
