# 2 — Access for two programs

**Repository:** `mocap-contracts`
**Needs:** task 1

**In:** `Film` in `proof/two_writers.py`

**Out:**
- `with db.group():` every write inside is saved, or none.
- `Table.delete(key)`.
- `db.changed()`: true once after another program saved.
- `open(path, wait=10)`: creates or migrates in its turn; the wait before giving up is a parameter, and giving up raises an error of the package's own.
- The text "one program writes at a time" (`db.py`, README, as-built) corrected. The comment in `workflow.harpia` waits for `storyboard-tables/1`, which regenerates the code anyway.

**Done when:**
- The proof's trials run as tests with two processes, short enough for the suite, with the forced overlap.
- Existing users of `db.open` keep working unchanged.

**Notes:**
- Done 2026-12-21: `mocap-contracts` branch `2-shared-access`. Also run on the Windows Python over `G:`: 300 of 300 saves kept, 24 kills, 1012 groups, none incomplete or lost.
- Harpia is a black box: only the generated DAO's methods and Python's `sqlite3`. The proof holds back the DAO's own commit through a connection subclass; if a Harpia version breaks that, the tests must show it.
