# 3 — Revision and owner on every record

**Repository:** `mocap-contracts`
**Needs:** task 2

**In:** the owners' table in `film-database.md`

**Out:**
- A revision field on every table record, raised by the package on each save.
- `update` refuses a record read at an older revision (`StaleRecord`, carrying the current one).
- `open(path, program="writer" | "storyboarder" | "agents")`: writing a table of another owner is refused.
- One list, in the package, of which program owns which table.

**Done when:**
- Two processes over one record lose nothing (300 of 300).
- For each table, a test that each wrong program is refused.
- An existing `workflow.sqlite` opens and gets its revisions.

**Notes:**
- A shot is two tables, so the owner is always a whole table, never a field.
- Creating a shot is the exception both programs share: the storyboarder may create a mark, never change one.
