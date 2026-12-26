# Installation: KR Compile IDE Plugin für Antigravity

## Voraussetzungen

- Antigravity IDE für Windows
- Python 3 im `PATH`
- KR Compiler IDE für Windows, Version 4.3.1 oder kompatibel

Der Compiler wird in dieser Reihenfolge gesucht:

1. Umgebungsvariable `KR_COMPILER_HOME`
2. `H:\KR-Compiler\KR-Compiler-Windows-x64-v4.3.1`
3. `C:\KR-Compiler\KR-Compiler-Windows-x64-v4.3.1`

## Plugin installieren

1. Das Release-Archiv entpacken.
2. Den Ordner `kr-compile` nach `%USERPROFILE%\.gemini\config\plugins\` kopieren.
3. Optional den Befehlsstarter installieren:

   ```powershell
   Copy-Item .\kr-compile\skills\kr-compile\scripts\kr.cmd `
     "$env:USERPROFILE\.gemini\antigravity\bin\kr.cmd" -Force
   ```

   Der Starter findet `kr_tool.py` danach automatisch in der installierten
   Plugin-Struktur. Es ist nicht nötig, die Python-Datei in den `bin`-Ordner
   zu kopieren.

4. Stelle sicher, dass `%USERPROFILE%\.gemini\antigravity\bin` im
   Benutzer-`PATH` enthalten ist. Falls nicht, einmalig in PowerShell:

   ```powershell
   $krBin = "$env:USERPROFILE\.gemini\antigravity\bin"
   $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
   if (($userPath -split ';') -notcontains $krBin) {
     [Environment]::SetEnvironmentVariable('Path', "$userPath;$krBin", 'User')
   }
   ```

5. Antigravity IDE vollständig beenden und neu starten.
6. In **Customizations** nach **KR Compile IDE** suchen und das Plugin aktivieren.

## Compiler konfigurieren

Falls der Compiler nicht unter einem der Standardpfade liegt, setze die Variable permanent:

```powershell
[Environment]::SetEnvironmentVariable(
  'KR_COMPILER_HOME',
  'D:\Tools\KR-Compiler-Windows-x64-v4.3.1',
  'User'
)
```

Danach Antigravity neu starten.

## Funktionsprüfung

In einem Antigravity-Terminal:

```powershell
Get-Command kr
kr doctor
kr new KRSmokeTest --type console --dir C:\Temp
kr check C:\Temp\KRSmokeTest
kr build C:\Temp\KRSmokeTest --target WINDOWS
kr status C:\Temp\KRSmokeTest
```

`kr build` muss mit Exit-Code 0 enden. Der erzeugte Build liegt unter
`C:\Temp\KRSmokeTest\KR_BUILD\`.

## Fehlerbehebung

- **`kr` nicht gefunden:** Den optionalen Starter aus Schritt 3 kopieren, den PATH aus Schritt 4 setzen und Antigravity neu starten. Alternativ `python <pluginpfad>\skills\kr-compile\scripts\kr_tool.py` verwenden.
- **Compiler nicht gefunden:** `KR_COMPILER_HOME` setzen und `kr doctor` erneut ausführen.
- **Build fehlgeschlagen:** `kr status <projekt>` ausführen, die Quelldateien außerhalb von `KR_BUILD` korrigieren und dann `kr check` sowie `kr build` wiederholen.
