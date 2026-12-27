# Dialogue Insight 0.6.0

Preview companion dialogue consequences in **Knights of the Old Republic II**. This Windows release combines the 0.4 and 0.5 companion builds in one installer for **English Steam Workshop TSLRCM**. No earlier version is needed.

## What appears in game

| Label | Meaning |
| --- | --- |
| `[Influence Check]` | An explicit dialogue check. Success alone does not award influence. |
| `[+ Influence: Kreia]` or `[- Influence: Atton]` | A predicted change for the named companion. |
| `[Influence: MAX]` or a companion label ending in MIN or MAX | The relevant limit has been reached. |
| `[+ Light]` or `[+ Dark]` | A predicted alignment change, hidden at the corresponding limit. |
| `[Teach Visas: Dominate Mind]` | The first eligible technique in a supported teaching sequence. |

Supported conversations include Atton, Bao-Dur, Disciple, G0-T0, Handmaiden, Hanharr, HK-47, Kreia, Mira, T3-M4 and Visas. Coverage varies by companion. An unmarked option can still have consequences. The mod does not add Jedi recruitment markers, numerical rewards or credits.

## Install on Windows

1. Install the English Steam game and English TSLRCM, Workshop item **485537937**, in the same Steam library. Use Python 3.10 or later with the Windows Python launcher or Python on PATH. No additional Python packages are needed.
2. Extract the entire ZIP outside Steam. Close the game and let Workshop downloads finish.
3. Double-click **Install.cmd** and select **1** to check compatibility without writing any files. If asked, paste the path to the library's **steamapps** folder. Check the target displayed on screen.
4. Run **Install.cmd** again and select **2**. Read the warning. Type **INSTALL** to continue. Any other answer cancels.
5. Wait for the verification message. Launch the game and open a supported conversation. A new playthrough is unnecessary.

The installer generates all files locally. It backs up and replaces 11 Workshop dialogues and adds 20 label scripts. It leaves the base Override, dialog.tlk, modules and saved games alone. The verified backup stays in `%LOCALAPPDATA%\DialogueInsight\Backups\` under a folder specific to your Steam library. Keep this folder private and retain it for removal.

## Restore or recover

Close the game. Run **Install.cmd**, select **3** and type **RESTORE**. The installer verifies the backup before restoring original dialogue files and removing matching scripts. You can also use this after an interruption if the files still match a known original or generated version. A backup from an earlier manual pilot is separate. If all 31 files already match, the installer skips installation and does not invent a backup.

**If a file differs, stop and keep your backup.** Other mods, language variants and Workshop updates can replace resources. Unknown changes block installation or restoration. The checks cannot detect every load-order or module conflict. Do not copy old dialogues over a newer TSLRCM build. Check the reported filename and verify the installed version first.

## Command line

From the extracted folder, use one of the following commands. Omit the library argument to try Steam detection. Install and restore always require confirmation.

```powershell
py -3 -B installer.py check --steamapps "D:\SteamLibrary\steamapps"
py -3 -B installer.py install --steamapps "D:\SteamLibrary\steamapps"
py -3 -B installer.py restore --steamapps "D:\SteamLibrary\steamapps"
```

[Spanish instructions](INSTALACION.md) · [Technical notes](TECHNICAL.md) · [Changes](CHANGELOG.md)

## License

Copyright (C) 2026 Sourenics

The original Dialogue Insight code, installer and documentation are licensed under the [GNU General Public License, version 3 only](LICENSE) (GPL-3.0-only). This software comes without warranty.

This license does not cover KOTOR II or TSLRCM resources. Their respective owners retain all rights to those assets. The installer uses your local copies.

[Source repository](https://github.com/Sourenics/KSEII-Dialogue-Insight)
