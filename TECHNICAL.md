# Technical notes

This is a local patch generator for one verified English Steam layout. The custom installer rebuilds dialogue changes and compiles small token scripts directly from Python. It needs no game assets in the repository and no external script compiler.

## Build and verification

* `profile.json` pins input resources, selected K2 scripts and all 31 expected outputs by SHA-256. Changing a digest to bypass a mismatch invalidates the compatibility checks.
* `resources.py` reads KEY/BIF and GFF resources. `baseline.py` reconstructs the original three-dialogue text pass in memory. `companions.py` applies the dynamic core. `expansion.py`, `writer.py` and `engine.py` build the eight additional dialogues and scripts.
* Only selected English reply strings and previously empty Script2 fields are targeted. Original StrRefs are recorded in the local backup manifest. Dialogue conditions, rewards and links are preserved. The scripts read current state and write custom text tokens. The pilot uses CUSTOM62 through CUSTOM98. Static inspection found no direct overlap in the reviewed installation. Other mods may reuse tokens.
* `installer.py` checks the Steam path and expected files. It stages individual writes beside their target and verifies the result. A caught failure triggers reversal in reverse order. A power loss can interrupt a multi-file change. Restore accepts only recognized file states and needs the matching backup and manifest. Files modified independently are preserved.

## Tests and limits

Run `py -3 -B -m unittest -v` from the repository root. The synthetic tests cover installation, restoration, injected failures in both directions, conflicting files, an interrupted operation and a damaged backup. No game files are required for these tests.

The full installer was also exercised on a temporary Windows fixture populated with verified local originals. Check, cancellation, installation, duplicate detection and restoration passed. Generated files matched the installed 0.4 and 0.5 pilot hashes. In-game feedback confirmed dynamic Kreia labels and predicted dark side and influence outcomes in HK-47 and Handmaiden conversations. Individual branches and teaching sequences still need playtesting.

The verified build omits internal checks, unsupported party-distance conditions and ambiguous paths. Mandalore and Remote have no supported outcome in the reviewed files. Atton reply 375 and Mira reply 179 omit a prediction because existing actions occupy required slots. A tag is a forecast at menu time. It cannot cover all later scripts or user choices.
