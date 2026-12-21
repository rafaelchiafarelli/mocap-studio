# 3 — Stale check and owner on every table

**Repository:** `mocap-contracts`
**Needs:** task 2

**In:** the owners' table in `film-database.md`

**Out:**
- `update` and `delete` take the record as it was read (`seen`) and refuse if the stored one differs (`StaleRecord`, carrying the current one). By content, not by a revision number as first planned: no new field, no table changed.
- `open(path, program="writer" | "storyboarder" | "agents")`: writing a table of another owner is refused.
- One list, in the package, of which program owns which table.

**Done when:**
- Two processes over one record lose nothing (300 of 300).
- For each table, a test that each wrong program is refused.
- Existing users of `db.open`, with no `program`, keep working unchanged.

**Notes:**
- Done 2026-12-21: `mocap-contracts` branch `3-owners` (the stale check itself went in with `2-shared-access`). The agents' tool tests in `mocap-preprod` pass against it (64).
- Every new table needs its line in `db.OWNERS`.
- A shot is two tables, so the owner is always a whole table, never a field.
- Creating a shot is the exception both programs share: the storyboarder may create a mark, never change one.
