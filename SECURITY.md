# Security policy

## Scope
Design files (KiCad schematics, footprints, libraries), docs and helper scripts in this repository.
Stamp-S3B is a personal development module, not a certified product (no FCC/CE testing).

## Reporting a problem
Use GitHub's **private vulnerability reporting** (Security tab → "Report a vulnerability") for anything
sensitive, such as an exposed credential or a script that could harm a user's machine. Design errors that are
not sensitive (wrong pin, footprint mismatch) can go in a normal issue.

## Rules for this repo
- No secrets, tokens, keys or personal information in commits. GitHub secret scanning and push protection are on.
- Fabrication outputs are generated, not committed, except tagged releases under `hardware/fab/release-*`.
- eFuse burns (`espefuse.py`) are irreversible; documentation must label them and the owner decides (AGENTS.md).
