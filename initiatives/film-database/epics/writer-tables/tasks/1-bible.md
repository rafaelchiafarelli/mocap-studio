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
- First step: a small check that Harpia's Python tables keep a list of composite records. Its documents promise it for lists in general and don't speak of this case. Three tables avoid depending on it.
- Pictures and `.blend` stay files, by path.
