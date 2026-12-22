# 5 — The change log, revert and review

**Repository:** `mocap-writer` · **Needs:** 2-4

**Out:** `Film.changes()` and `revert()` read and put back records from `RecordChange`, and the lines from before the database (`table = file`) as before; the review view's reject finds the value a proposal replaced in either.

**Done when:** a value changed before the conversion and one after it can each be reverted.
