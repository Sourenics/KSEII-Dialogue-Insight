# Technical notes

## 0.9 campaign pass

The installer reconstructs the earlier profile in memory or verifies an exact existing set. The source and output digests in campaign.json pin every changed conversation. The campaign pass follows automatic continuations until another visible reply. It intersects effects across paths, records alternatives as possible and stops traversal at cycles, 100 levels or 4096 visits per answer. It does not evaluate arbitrary predicates. Earlier annotated replies keep their existing predictions.

Optional mode appends new DLG payloads to verified MOD or ERF copies and redirects their resource offsets and sizes. It preserves other resource bytes and indices. The installer stores original archives and prior loose files before writing. Restoration verifies the manifest, original bytes and each current file. Steam or another mod can invalidate the backup relationship.

From the source package run `python -B -m unittest -q`. For the live-data regression run `python -B test_campaign.py STEAMAPPS` with clean base resources and verified 0.8 Workshop files before applying 0.9. The baseline audit below measures pre-campaign coverage. Restore 0.9 before running it.


This is a local patch generator for two verified English Steam profiles. The custom installer rebuilds dialogue changes and compiles small token scripts directly from Python. It needs no game assets in the repository and no external script compiler.

## Base profile and audit

`vanilla.json` pins the base inputs and both output sets. The base profile uses 36 dialogue copies and 57 scripts. It supports the known loose Handmaiden file or the original BIF resource. Backups are separated by destination and source layout. When adding only new files, the manifest records their hashes and restoration removes only exact matches. The Workshop profile retains the 0.7 backup directory for compatibility.

The source edition includes `audit.py`. Use a clean English Steam base with clean Workshop TSLRCM in the same library. Run `py -3 -B audit.py "D:\SteamLibrary\steamapps" "audit-output"` before installation. For a fully patched Workshop profile, append the backup folders containing all twelve original DLG files. Restore base patches first. The tool writes inventories, directed links, per-reply evidence, script signatures and totals, excluding dialogue text. A known action or byte signature is a review signal. Neither the engine's exact load order nor runtime state can be inferred for every branch. The analysis does not execute game scripts.

## Workshop build and verification

* `profile.json` pins input resources, selected K2 scripts and the 31 core outputs by SHA-256. Changing a digest to bypass a mismatch invalidates the compatibility checks.
* `resources.py` reads KEY/BIF and GFF resources. `baseline.py` reconstructs the original three-dialogue text pass in memory. `companions.py` applies the dynamic core. `expansion.py`, `writer.py` and `engine.py` build the eight additional dialogues and scripts.
* Only selected English reply strings and previously empty Script2 fields are targeted. Original StrRefs are recorded in the local backup manifest. Dialogue conditions, rewards and links are preserved. The scripts read current state and write custom text tokens. The pilot uses CUSTOM56 through CUSTOM59 and CUSTOM62 through CUSTOM98. Static inspection found no direct overlap in the reviewed installation. Other mods may reuse tokens.
* `installer.py` checks the Steam path and expected files. It stages individual writes beside their target and verifies the result. A caught failure triggers reversal in reverse order. A power loss can interrupt a multi-file change. Restore accepts only recognized file states and needs the matching backup and manifest. Files modified independently are preserved.

## Tests and limits

Run `py -3 -B -m unittest -v` from the repository root. The synthetic tests cover installation, restoration, injected failures in both directions, conflicting files, an interrupted operation and a damaged backup. No game files are required for these tests.

The full installer was also exercised on a temporary Windows fixture populated with verified local originals. Check, cancellation, installation, duplicate detection and restoration passed. Core outputs match the 0.4 and 0.5 pilot hashes. Both fresh and upgrade restoration paths passed. In-game feedback confirmed dynamic Kreia labels and predicted dark side and influence outcomes in HK-47 and Handmaiden conversations. Individual branches and teaching sequences still need playtesting.

The verified build omits internal checks, unsupported party-distance conditions and ambiguous paths. Mandalore and Remote have no supported outcome in the reviewed files. Atton reply 375 and Mira reply 179 omit a prediction because existing actions occupy required slots. A tag is a forecast at menu time. It cannot cover all later scripts or user choices.

## 0.7 planet audit

`planets.py` indexes KEY, RIM, ERF and MOD resources. It rejects duplicate planet names across modules. `nar.json` pins the five English TSLRCM module files, source dialogues and 50 expansion outputs. Each new loose DLG is generated locally in the Workshop override. Original archives stay unchanged. Engine load precedence must still be confirmed in play.

The new labels cover 122 Nar Shaddaa choices and 33 shared reaction choices. The graph check exercised 270 incoming menu links at influence and alignment values 0, 50 and 100. It checks all incoming entries for empty Script2 fields, original answer text, and correct token assignments. Run `python -B test_planets.py STEAMAPPS` from the source distribution before installation. After installing, append the path to the backed-up 000react.dlg.

The review excluded 12 shared resource names. In the reviewed unique files, five choices had occupied hooks. Four choices in miratch were omitted because a later conditional alignment action could reverse or qualify the prediction. Other conditional outcomes beyond mandatory silent links are outside this pass. The original game and restored content can trigger further events after the prediction window.

Rebuild the comparison using `python -B report09.py audit-output/replies.csv comparison` with the matching English baseline. The comparison exports identifiers and labels without dialogue text.
