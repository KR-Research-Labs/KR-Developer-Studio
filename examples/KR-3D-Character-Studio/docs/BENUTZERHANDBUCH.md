# KR 3D Character Studio v1.0.0 — Benutzerhandbuch

## Übersicht
**KR 3D Character Studio v1.0.0** ist eine eigenständig ausführbare, hardwarebeschleunigte 3D-Anwendung für **Windows 11 x64**. Sie lädt den vollständig mit **KR Blender Studio** erstellten humanoiden Forschungsroboter **KR-NEXUS** (`kr_nexus.glb`, 17 Bones, 37 gewichtete Meshes, 5 Animationen) sowie die begehbare **Research-Lab-Umgebung** (`kr_research_lab.glb`, 32 Meshes) in Echtzeit mit **OpenGL 3.3 Core** und **SDL3**.

---

## Schnellstart (Portables Release)
1. Öffnen Sie den Ordner `release\KR-3D-Character-Studio-v1.0.0\`.
2. Starten Sie **`START.cmd`** (oder direkt `KR-3D-Character-Studio.exe`).
3. Es ist **keine Entwicklungsumgebung** und keine Installation auf Laufwerk `C:` erforderlich.

---

## Steuerung

| Taste / Eingabe | Funktion |
|---|---|
| `W`, `A`, `S`, `D` | Charakter bewegen (bzw. Kamera im freien Inspektionsmodus) |
| `Maus` (Ziehen / Bewegen) | Kamera drehen / neigen |
| `Mausrad` | Kamera zoomen |
| `Shift` | Laufen (`Run`-Animation + höhere Geschwindigkeit) |
| `Q` / `E` | Charakter drehen (`Turn`-Animation im Stand) |
| `F` | Winken (`Wave`-Animation) |
| `1` – `5` | Direkte Animationsauswahl (`Idle`, `Walk`, `Run`, `Turn`, `Wave`) |
| `C` | Kameramodus umschalten (`Third-Person` ↔ `Free Inspect`) |
| `Tab` | Charakterinspektor ein-/ausblenden |
| `F11` | Fenster-/Vollbildmodus umschalten |
| `ESC` | Start-/Pausenmenü öffnen oder schließen |

---

## Benutzeroberfläche (KR Research Labs HUD)
- **Startmenü (`ESC`)**: `STARTEN`, `KAMERAMODUS`, `VOLLBILD (F11)`, `BEENDEN`.
- **Telemetrieleiste (oben links)**: Echtzeit-FPS, Framezeit (ms), Arbeitsspeicherverbrauch (MB), Leistungsstufe, aktiver Kameramodus und aktive Animation.
- **Charakterinspektor (rechts, `Tab`)**:
  - Modell- und Skelettinformationen (Vertices, Triangles, Meshes, Materialien, Bones, Animationsdauer).
  - Anklickbare Animationsauswahl (`1:IDLE` bis `5:WAVE`).
  - Kameraeinstellungen (`MODE`, `FOV`, `DIST`).
  - Grafikeinstellungen (`LIGHT`, `GLOW`, `VSYNC`, `WIRE`).

---

## Automatisierte CLI-Optionen
- `--headless-smoke` — Prüft GLB-Import, Meshes, Materialien, Skelett, Kollisionen und Polyglot-Helfer ohne Fenster.
- `--screenshot <pfad.bmp> --frames <N>` — Speichert einen echten OpenGL-Framebuffer-Screenshot nach `N` Frames.
- `--soak-seconds <S> --log <pfad>` — Führt einen kontinuierlichen Live-Stabilitätstest über `S` Sekunden aus.
- `--anim <Idle|Walk|Run|Turn|Wave>` — Startet mit einer bestimmten Animation.
- `--cam <third|inspect>` — Wählt den Start-Kameramodus.
- `--no-menu` — Startet direkt in die 3D-Szene ohne Startmenü.
- `--angle <Grad>` — Setzt den horizontalen Startkamerawinkel.

---

## Systemanforderungen (Referenzhardware)
- **OS**: Windows 11 x64
- **CPU**: AMD Ryzen 5 (oder kompatible x64-CPU)
- **RAM**: 16 GB (Anwendungsbedarf ~170 MB)
- **GPU**: AMD Vega / Radeon Graphics mit OpenGL 3.3 Core (4 GB VRAM)
