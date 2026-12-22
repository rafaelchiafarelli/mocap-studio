# 2 — The storyboard's own files, once

**Repository:** `mocap-storyboard`
**Needs:** 1

**In:** `storyboard/pecas.json`, `storyboard/estado.json`

**Out:**
- `scripts/migrar.py <film root> [--fazer]`: `pecas.json` to the pieces, light states and settings (through `pecas_banco`), `estado.json` to the drawings; only into empty tables, never over what the storyboarder already has. Without `--fazer`, what it would do.
- The files stay, renamed `*.migrado` after it is done, so the engine reads the database.

**Done when:**
- Tests: into empty tables, refused when they have records, the engine draws nothing again after it.

**Notes:**
- Done 2026-12-22.
