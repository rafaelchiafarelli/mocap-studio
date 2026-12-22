# 5 — The change log, revert and review

**Repository:** `mocap-writer` · **Needs:** 2-4

**Out:** `Film.changes()` and `revert()` read and put back records from `RecordChange`, and the lines from before the database (`table = file`) as before; the review view's reject finds the value a proposal replaced in either.

**Done when:** a value changed before the conversion and one after it can each be reverted.

**Notes:**
- Done 2026-12-22 in `mocap-writer` branch `5-history-and-review`, merged into `tasks`.
- `Film.changes` returns `RecordChange`s (no longer `Change`s); `history/*.jsonl` is neither written nor read (the converter already brought its lines in as table `file`).
- Reverting a file change puts back the whole record the file held, so later unreverted changes of that record go with it (gotcha in `trelby/CLAUDE.md`).
- Tests: Linux 502, Windows 501 + 1 skipped.
