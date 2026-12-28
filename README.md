# KOTOR II – Dialogue Insight 0.8.0

> [!WARNING]
> **v0.8.0 is a pre-release. Base game support (without TSLRCM) is experimental.** Installation and restoration passed tests in a temporary Steam library. The base game profile has not yet been tested in-game.
>
> The English TSLRCM Workshop profile uses the same files as v0.7.0. Players have tested selected conversations in-game. Some dialogue branches remain unverified.

Preview selected dialogue consequences in English KOTOR II on Windows Steam. Choose the **base game** or **English TSLRCM from Steam Workshop**. [Guía en español](INSTALACION.md)

The new base profile covers 561 replies across 36 dialogues. The Workshop profile keeps the 0.7 content, with 588 replies across 38 dialogues. Both include companion conversations, shared reactions and selected Nar Shaddaa dialogues. These counts describe annotated replies, including dynamic labels that may be hidden in your current state. The whole-game audit identifies further candidates for review.

## What appears in game

| Label | Meaning |
| --- | --- |
| `[Influence Check]` | An explicit dialogue check. Success alone does not award influence. |
| `[+ Influence: Kreia]` or `[- Influence: Atton]` | A predicted change for the named companion. |
| `[Influence: MAX]` or a companion label ending in MIN or MAX | The relevant limit has been reached. |
| `[+ Light]` or `[+ Dark]` | A predicted alignment change, hidden at the corresponding limit. |
| `[Teach Visas: Dominate Mind]` | The first eligible technique in a supported teaching sequence. |

Supported conversations include Atton, Bao-Dur, Disciple, G0-T0, Handmaiden, Hanharr, HK-47, Kreia, Mira, T3-M4 and Visas. Coverage varies by companion. An unmarked option can still have consequences. The mod does not add Jedi recruitment markers, numerical rewards or credits.

## Installation

1. Use English KOTOR II on Windows Steam with Python 3.10 or later. For restored content use [English TSLRCM](https://steamcommunity.com/sharedfiles/filedetails/?id=485537937) in the same Steam library. Standalone TSLRCM and other languages are unsupported.
2. Close the game, pause downloads and extract the entire release ZIP outside Steam. Run **Install.cmd**. Select **1 Base game** or **2 TSLRCM Workshop**, then **1 Check**. If prompted, select the library's steamapps folder. Stop if unexpected files are reported.
3. Reopen the launcher, select the same profile, then **2 Install**. Check the target and type **INSTALL**. Keep the backup under `%LOCALAPPDATA%\DialogueInsight\Backups` and the installer. Existing verified 0.7 Workshop files need no reinstall.
4. To undo, select the installed profile, then **3 Restore** and type **RESTORE**. A Workshop upgrade from 0.6 restores the 0.6 core. Keep its original backup for full removal. Steam updates or other mods may invalidate checks. Never force a mismatched restore.

## Switching to TSLRCM later

**The [TSLRCM authors](https://deadlystream.com/files/file/578-tsl-restored-content-mod/) require a new game when switching from vanilla to TSLRCM.** Installing or updating Dialogue Insight alone does not require a new game. Restoring Dialogue Insight does not convert your saves.

1. Close the game. Run **Install.cmd → 1 Base game → 3 Restore → RESTORE**. Wait for verification. This also works if you have already downloaded Workshop TSLRCM.
2. Subscribe to English Workshop item 485537937 if needed. Let Steam finish. Keep vanilla saves separate.
3. Run **Install.cmd → 2 TSLRCM Workshop → 1 Check**. Reopen and choose **2 TSLRCM Workshop → 2 Install → INSTALL**. Start a new TSLRCM game. If you already play with TSLRCM, this transition warning does not apply to a Dialogue Insight update.

## Command line

```text
py -3 -B installer.py check --mode base --steamapps "D:\SteamLibrary\steamapps"
py -3 -B installer.py restore --mode base --steamapps "D:\SteamLibrary\steamapps"
py -3 -B installer.py install --mode tslrcm --steamapps "D:\SteamLibrary\steamapps"
```

See [technical notes](TECHNICAL.md) and [version history](CHANGELOG.md).

## License

Copyright (C) 2026 Sourenics

The original Dialogue Insight code, installer and documentation are licensed under the [GNU General Public License, version 3 only](LICENSE) (GPL-3.0-only). This software comes without warranty.

This license does not cover KOTOR II or TSLRCM resources. Their respective owners retain all rights to those assets. The installer uses your local copies.

[Source repository](https://github.com/Sourenics/KSEII-Dialogue-Insight)
