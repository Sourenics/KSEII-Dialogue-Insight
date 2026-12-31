# KOTOR II – Dialogue Insight 0.9.0

> [!WARNING]
> **Pre-release.** The new campaign annotations and base game support await in-game testing. Optional module editing changes original archives. Keep the verified backups and restore before changing mods or updating game files.

Preview selected dialogue consequences in English KOTOR II on Windows Steam. [Guía en español](INSTALACION.md)

| Profile | Standard · Override only | With optional modules |
|---|---:|---:|
| Base game | 907 replies in 111 dialogues | 1,068 replies in 152 dialogues |
| English TSLRCM Workshop | 944 replies in 115 dialogues | 1,142 replies in 166 dialogues |

Each total includes the 0.8 annotations. Multiple menu links to one reply count once. Counts describe edited dialogue resources, including conditional labels that may be hidden in your current game. See [campaign coverage](COVERAGE.md) for regional counts, exclusions and verification.

## What appears in game

| Label | Meaning |
| --- | --- |
| `[Possible + Light]` | A conditional path or an occupied script slot prevents a live prediction. Static hints can remain visible at a limit. |
| `[Possible Light or Dark]` | The branch can lead to different alignment actions. |
| `[Learn Ability]` | A supported grant script runs before another visible choice. You may already know the ability. |
| `[Influence Check]` | An explicit dialogue check. Success alone does not award influence. |
| `[+ Influence: Kreia]` or `[- Influence: Atton]` | A predicted change for the named companion. |
| `[Influence: MAX]` or a companion label ending in MIN or MAX | The relevant limit has been reached. |
| `[+ Light]` or `[+ Dark]` | A predicted alignment change, hidden at the corresponding limit. |
| `[Teach Visas: Dominate Mind]` | The first eligible technique in a supported teaching sequence. |

Supported conversations include Atton, Bao-Dur, Disciple, G0-T0, Handmaiden, Hanharr, HK-47, Kreia, Mira, T3-M4 and Visas. Coverage varies by companion. An unmarked option can still have consequences. The mod does not add Jedi recruitment markers, numerical rewards or credits.

## Installation

1. Use English KOTOR II on Windows Steam and Python 3.10 or later. For restored content use [English TSLRCM Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=485537937) in the same Steam library. Other languages and standalone TSLRCM are unsupported.
2. Close the game and pause downloads. Extract the entire release outside Steam. Run **Install.cmd** and choose **1 Base game** or **2 TSLRCM Workshop**. Choose **1 Check**. Enter the steamapps folder if prompted.
3. Choose **1 Standard** to keep modules intact. **2 Include shared dialogues** additionally edits 24 base ERF archives or 28 Workshop archives. Identical dialogue filenames in different areas are patched separately. Use the second option only if you accept module edits. Avoid concurrent mods that change the same files.
4. Reopen the launcher, select the same profile, **2 Install** and the same scope. Review the paths and type **INSTALL**. Backups are stored under `%LOCALAPPDATA%\DialogueInsight\Backups`. Keep your installer, backups and any earlier versions' backups. Original dialog.tlk and saves stay untouched.
5. For verification, use **1 Check** again. To change scope or undo, select the installed profile and **3 Restore**, then type **RESTORE**. Restoring an upgrade returns to the previous version. Unknown changes stop restoration to protect later edits. If a check fails after a Steam update, preserve the backup and investigate before continuing.

## Switching to TSLRCM later

**The [TSLRCM authors](https://deadlystream.com/files/file/578-tsl-restored-content-mod/) require a new game when moving from vanilla to TSLRCM.** Updating Dialogue Insight alone does not require restarting. Restoring files cannot convert saves.

Close the game. Run **Install.cmd → Base game → Restore → RESTORE**. If an earlier Dialogue Insight version remains, restore that version too. This works even if Workshop has already downloaded TSLRCM. Finish installing English TSLRCM. Run **Install.cmd → TSLRCM Workshop → Check**, then reopen and select **TSLRCM Workshop → Install**, choose the scope and type **INSTALL**. Start a new TSLRCM game.

## Command line

```text
py -3 -B installer.py check --mode base --scope standard
py -3 -B installer.py check --mode tslrcm --scope modules
py -3 -B installer.py install --mode tslrcm --scope modules
py -3 -B installer.py restore --mode tslrcm
```

Add `--steamapps` followed by the library's steamapps path to select a library. See [technical notes](TECHNICAL.md) and [version history](CHANGELOG.md).

## License

Copyright (C) 2026 Sourenics

The original Dialogue Insight code, installer and documentation are licensed under the [GNU General Public License, version 3 only](LICENSE) (GPL-3.0-only). This software comes without warranty.

This license does not cover KOTOR II or TSLRCM resources. Their respective owners retain all rights to those assets. The installer uses your local copies.

[Source repository](https://github.com/Sourenics/KSEII-Dialogue-Insight)
