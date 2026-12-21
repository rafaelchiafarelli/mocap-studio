# 2 — Access for two programs

**Repository:** `mocap-contracts`
**Needs:** task 1

**In:** `Film` in `proof/two_writers.py`

**Out:**
- `with db.group():` every write inside is saved, or none.
- `Table.delete(key)`.
- `db.changed()`: true once after another program saved.
- `open(path, wait=10)`: creates or migrates in its turn; the wait before giving up is a parameter, and giving up raises an error of the package's own.
- The text "one program writes at a time" (`db.py`, `workflow.harpia`, README, CHANGELOG) corrected.

**Done when:**
- The proof's trials run as tests with two processes, short enough for the suite, with the forced overlap.
- Existing users of `db.open` keep working unchanged.

**Notes:**
- Harpia is a black box: only the generated DAO's methods and Python's `sqlite3`. The proof holds back the DAO's own commit through a connection subclass; if a Harpia version breaks that, the tests must show it.
