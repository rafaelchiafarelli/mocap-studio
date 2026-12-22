# 3 — Where a film may be opened

**Repository:** `mocap-contracts`
**Needs:** two-writers/2

**In:** a film's path

**Out:**
- Writing from WSL to a film on a Windows drive is refused, with the reason said.
- A warning when the film is inside a cloud folder.

**Done when:**
- Tests for both, and reading from WSL still allowed.

**Notes:**
- This reaches the agents' tool in `mocap-preprod`, which writes `workflow.sqlite` from Docker. It is parked; when it returns it must run on Windows or work on a copy.
- The storyboard engine already refuses such a database by itself (`mocap-storyboard/scripts/planos.py`, `open_film`), reading included, since opening writes; it can use this task's refusal instead. An older program opening a newer database is already refused (`db.SCHEMA`, `DatabaseTooNew`).
- Done 2026-12-21: `db.open` raises `WrongSystem`; reading from WSL is `db.snapshot`, which needs no lock. Tried with Windows writing on `G:` without a stop and WSL reading: 80 reads, none broken.
