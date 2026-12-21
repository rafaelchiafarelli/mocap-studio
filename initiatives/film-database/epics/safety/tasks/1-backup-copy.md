# 1 — A whole copy in the backup

**Repository:** `mocap-contracts, then mocap-writer`
**Needs:** two-writers/2

**In:** the writer's backup zips (`trelby/backups.py`)

**Out:**
- `db.copy_to(path)`: a consistent copy while programs work (SQLite's own backup).
- The writer's zips carry that copy, never the live file.

**Done when:**
- A copy taken during heavy writing opens, is whole, and holds only complete groups.
