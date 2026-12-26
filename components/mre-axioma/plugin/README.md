# MRE AXIOMA Research – Antigravity Plugin

Dieses Plugin verbindet Antigravity mit der **lokalen** MRE-AXIOMA-Installation.
Es ist kein Textgenerator fuer angebliche Beweise: Jede Formel wird mit ihrer
Math_re-Herkunft, numerischen Pruefung und – falls vorhanden – dem lokalen
Lean-Ergebnis dokumentiert.

## Voraussetzungen

- Portable Installation: `D:\MRE_AXIOMA_PORTABLE`
- `data\math_re\research.sqlite`
- `build-axioma\Release\math_research_v03.exe`

Abweichender Installationsort:

```powershell
$env:MRE_AXIOMA_HOME = 'E:\MeineTools\MRE_AXIOMA_PORTABLE'
```

## Workspace-lokal installieren

Damit kein globaler Antigravity-Plugin-Speicher auf `C:` verwendet wird:

```powershell
& 'H:\KR-Developer-Studio-Release\verify\clone\components\mre-axioma\INSTALL.ps1' `
  -Workspace 'H:\KR-Developer-Studio-Release\verify\clone' `
  -AxiomaHome 'D:\MRE_AXIOMA_PORTABLE'
```

Die Installation liegt dann unter `.agents\plugins\mre-axioma` im gewaehlten
Workspace. Antigravity danach fuer diesen Workspace neu laden.

## Befehle fuer Agenten

```powershell
python skills/mre-axioma/scripts/mre_axioma.py status
python skills/mre-axioma/scripts/mre_axioma.py discover --count 32 --strategy cross_domain
python skills/mre-axioma/scripts/mre_axioma.py research --agents 4 --topic "..."
python skills/mre-axioma/scripts/mre_axioma.py report --run "D:\MRE_AXIOMA_PORTABLE\axioma_runs\axioma_..."
```

`discover` schreibt seine Kandidatendatenbank ausschliesslich unter
`<MRE_AXIOMA_HOME>\research_discovery`. `research` verwendet den normalen
AXIOMA-Ablauf und legt Laufartefakte unter `axioma_runs` ab.

## Ergebnisregeln

- `NUMERIC_SURVIVED` bedeutet: numerische Tests haben keinen Gegenbeweis
  gefunden. Es ist **kein** formaler Beweis.
- Nur `FORMALLY_PROVEN` mit erfolgreichem lokalem Lean-Lauf gilt als formaler
  Beweis.
- Ein Modelltext ohne strukturierte Kandidaten, Quellen-ID und Pruefobjekt ist
  kein Forschungsergebnis.
