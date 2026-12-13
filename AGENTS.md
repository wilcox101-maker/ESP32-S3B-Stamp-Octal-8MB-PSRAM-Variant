# Rules for AI collaborators — Stamp-S3B

The owner owns the project. Project detail lives in [`README.md`](README.md) and [`docs/`](docs/); the current state
and next actions are in the newest handoff ([`docs/Stamp-S3B_HANDOFF.md`](docs/Stamp-S3B_HANDOFF.md)). Rules shared by every project (order of work, evidence, letters, git,
sessions, lessons learned): Claudius-Maximus `docs/agent-rules.md`; this file's hard rules win.

## Place in the org
- **Owner** — owns the project and holds final say.
- **Claudius Maximus** — overseer; may act for any agent here within this file's rules.
- A **standalone hardware + firmware project** (the owner, 2026-12-02): kept separate from the Cardputer ADV clone,
  ReduxOS and other projects. **Firmware mods are part of the plan**: any firmware that uses the FPC display
  needs a "conversion" (build profile) or an "interpreter" (runtime pin layer); see
  [`docs/firmware-compatibility.md`](docs/firmware-compatibility.md). Shared support from **Custom Hardware Design**.
  Roles: to define.

## Project facts
- An M5Stack Stamp-S3A (S007-V033)–compatible module on the **ESP32-S3-PICO-1-N8R8** (8 MB flash, 8 MB octal
  PSRAM). Octal PSRAM takes GPIO33–37, so the back-side FPC display signals are rerouted (spec §4).
- Based on M5Stack's public docs and `m5stack/M5_Hardware`, and Espressif datasheets. Not affiliated with either.

## Hard rules
- **Evidence tags stay honest:** every design fact carries its source tag ([M5], [ESP], [E], [U]); an
  estimate or unverified item is never promoted without a datasheet citation or a measurement.
- **Source first** (the owner, 2026-12-13): before any test, measurement, fix or design choice, read the primary
  source (M5Stack docs and KiCad files, Espressif datasheets and ESP-IDF source) and check how other boards and
  projects solved it; cite both. Nothing that rests on a guess runs.
- **Copy, don't redraw:** footprints and outline come from M5Stack's KiCad files and Espressif's land pattern.
- **The owner decides** anything irreversible (eFuse burns such as `set_flash_voltage`, fab orders, spending) and
  the rule files (`AGENTS.md`, `CLAUDE.md`).
- **No secrets, ever.** No personal information in this public repo.
- **Brevity:** result first, at most 5 lines unless the work needs more.
