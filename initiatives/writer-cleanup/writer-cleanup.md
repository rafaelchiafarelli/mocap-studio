# writer-cleanup — only what serves the writing stays on screen

**Status:** Planned 2026-12-21. The table below waits for Rafael, function by function.

**Goal:** a writer with nothing in the way. What it does well doesn't change.

**Repository:** `mocap-writer`; once the table is decided, the tasks are written there.

**How:** first take off the menus (*hide*), use it for some weeks, and only then delete the code of what wasn't missed. *Join* makes one command out of two. No film loses data.

Menus read from `trelby/trelbyframe.py` on 2026-12-21. "Proposed" is Claude's suggestion, not a decision; "decide" means there is no basis to suggest.

| Menu | Function | Proposed | Why | Rafael |
|---|---|---|---|---|
| File | New, Open, Save, Save As, Close | keep | - | |
| File | Revert | hide | recovery copies and backups cover it | |
| File | New film, Open film | keep | first in the menu: the film is the unit of work | |
| File | Import, Import into film | join | one Import that asks where | |
| File | Export, Print (via PDF) | keep | - | |
| File | Settings: Change | keep | - | |
| File | Settings: Load, Save as | remove | one user, one machine | |
| File | Settings: Spell checker dictionary | join | with the script's dictionary | |
| File | Exit | keep | - | |
| Edit | Undo, Redo, Cut, Copy, Paste | keep | - | |
| Edit | Copy (system): Unformatted, Formatted; Paste (system) | join | Ctrl+C and Ctrl+V use the Windows clipboard | |
| Edit | Select scene, Select all, Goto page, Goto scene, Find & Replace | keep | - | |
| Edit | Insert non-breaking space | remove | rarely needed | |
| Edit | Delete elements | hide | deletes a whole kind of element at once | |
| View | Draft, Layout, Side by side | decide | which does Rafael use? | |
| View | Show/Hide Toolbar, Show formatting | decide | - | |
| View | Bible, Show annotations, Dark theme, Fullscreen | keep | - | |
| Script | Find next error, Paginate | keep | needed before printing | |
| Script | Renumber all scenes | keep | - | |
| Script | Annotate, Annotations here, Unattached annotations | keep, smaller | the shot form goes to the storyboarder | |
| Script | Sync to spec, Review proposals | hide | they serve the pre-production agents, parked | |
| Script | Auto-completion, Headers, Locations | decide | - | |
| Script | Title pages | keep | - | |
| Script | Spell checker dictionary | join | see File | |
| Script | Settings: Change | keep | - | |
| Script | Settings: Load, Save as | remove | the settings live in the film | |
| Reports | Script, Location, Scene, Character | decide | - | |
| Reports | Dialogue chart | decide | - | |
| Tools | Spell checker | keep | - | |
| Tools | Name database | decide | - | |
| Tools | Character map | remove | Windows has one | |
| Tools | Compare scripts | decide | useful with the backups | |
| Tools | Generate watermarked PDFs | decide | only for sending copies to several people | |
| Help | Commands, Manual, About | keep | - | |
| Element | Scene, Action, Character, Parenthetical, Dialogue, Transition, Act break, Note | keep | - | |
| Element | Shot | decide | a line in the text, easily taken for a storyboard shot | |
| New | Mark a shot; Open the storyboard | add | one line of intent; needs `film-database` | |

The toolbar, the settings window and the right-click menu get the same review after the menus.

## Epics (outlined)

1. `decide` — the table, with Rafael.
2. `hide-and-join` — menus, toolbar, shortcuts, manual.
3. `shot-mark` — the Shot form gives way to a mark; only when the storyboarder can edit the rest (`storyboarder-ui/panel`), or there would be nowhere to fill it in.
4. `delete` — the code of what wasn't missed.

**Gate:** Rafael writes a scene without looking for anything.
