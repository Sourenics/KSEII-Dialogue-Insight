# Dialogue Insight 0.7.0

Preview companion dialogue consequences in **Knights of the Old Republic II**. This Windows release adds Nar Shaddaa and companion reactions to the complete 0.6 companion set for **English Steam Workshop TSLRCM**. No earlier version is needed.

## New in 0.7.0

This test release adds 155 predictions across 26 Nar Shaddaa dialogues and the shared companion reaction dialogue. The expansion includes 73 influence, 52 dark and 30 light outcomes. Conditions can suppress individual labels. In-game verification of the new conversations is pending.

A verified 0.6 installation is detected automatically. Run the same installer to upgrade. Keep your earlier backup.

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

The installer generates all files locally. On a fresh installation it backs up and replaces 12 Workshop dialogues and adds 26 dialogue copies and 43 scripts. An upgrade from 0.6 replaces only 000react.dlg and adds 26 dialogue copies and 23 scripts. It leaves the base Override, dialog.tlk, modules and saved games alone. The verified backup stays in `%LOCALAPPDATA%\DialogueInsight\Backups\` under a folder specific to your Steam library. Keep this folder private and retain it for removal.

## Restore or recover

Close the game. Run **Install.cmd**, select **3** and type **RESTORE**. The installer verifies the backup before restoring original dialogue files and removing matching additions. You can also use this after an interruption if the files still match a known original or generated version. Restoring an upgrade returns to 0.6. Restoring a fresh install returns to the verified pre-install files. Always restore 0.7 first before removing a previously installed 0.6.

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
