# 1 — Bible

**Repository:** `mocap-contracts`
**Needs:** two-writers/3

**In:** `BibleItem`, `BibleValue`, `BibleLink`, `NotProps`

**Out:**
- Item, value and link as three tables, each row with its own key: two values of one item can change apart.
- Conversion to and from today's `item.json`.

**Done when:**
- The bible fixtures go to the tables and come back equal, unset fields still unset.

**Notes:**
- Checked 2026-12-21: Harpia keeps a list of records in a table if they hold plain fields only, as `BibleValue` and `BibleLink` do. Three tables are still wanted, for the reason above.
- Done 2026-12-21, tasks 1-4 together, in `mocap-contracts` branch `1-4-writer-tables`: `schema/Include/film_tables.harpia`, `mocap_contracts/film_tables.py`. Values are two tables, story and look, since an owner is of a whole table (split approved by Rafael, 2026-12-21).
