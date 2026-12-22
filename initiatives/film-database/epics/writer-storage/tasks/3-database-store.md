# 3 — The same interface on the database

**Repository:** `mocap-writer`
**Needs:** 2

**Out:**
- `DatabaseStore`: the interface of 2 on `mocap_contracts.db`, opened as `writer`. A save is one group: the records of one item, note or shot, `Table.replace(seen, wanted)`, with `seen` the records as the writer last read them. Ids and shot numbers from `db.new_id` / `new_shot_number`. The scene index and settings as their tables. The change log is the database's own (`by` = creator or the agent).
- A film whose `film.json` says database (1) opens with it. On a disk of the other system (the Docker writer on `G:`), a clear refusal, or read-only (D4).
- The bible's `sync/` change sets stay files: the agents read them.

**Done when:** the suite runs twice, on each store, through the same tests; a neutral film saved in the database exports back to the files the file store would have written.
