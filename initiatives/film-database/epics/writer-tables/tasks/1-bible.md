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
- The appearance fields are edited by both programs, the rest by the writer. Owners are per table today: either appearance values get a table of their own, or the owner check looks at the field. To decide here, with the list of groups that are appearance.
- Pictures and `.blend` stay files, by path.
