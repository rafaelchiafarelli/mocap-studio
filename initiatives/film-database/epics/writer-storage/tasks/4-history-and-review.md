# 4 — Revert, review and the change log from the database

**Repository:** `mocap-writer`
**Needs:** 3

**Out:** `Film.changes()` and `Film.revert()` read and put back records from `RecordChange` (table, key, before, after), and the lines from before the database (`table = file`) as today. The review view's reject finds the value a proposal replaced in either.

**Done when:** the review and revert tests pass on both stores; a value changed before the change-over and after it can each be reverted.
