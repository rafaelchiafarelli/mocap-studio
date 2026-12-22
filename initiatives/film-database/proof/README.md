# Proof: two programs on one film database (2026-12-21)

`two_writers.py`: two real processes, Windows Python 3.12.10, a database on `G:` (NTFS), today's `mocap_contracts.db` and its `Request` table standing in for a film's records. `Film`, in the script, is the candidate for what `mocap_contracts.db` lacks. `windows_and_wsl.sh` runs one of the two inside WSL (paths of the test machine).

| Trial | Result |
|---|---|
| Today's access: both read, change and save one record 150 times | **150 of 300 changes lost, and no error shown** |
| Today's access: opening while the other program writes | sometimes fails: "database is locked" (opening writes too) |
| Candidate, same count | 300 of 300 kept; 80 saves over an old copy refused and redone |
| Candidate, both killed at random, 24 kills | 1377 groups of 3 records: none incomplete, none announced and lost, the file whole |
| Candidate, a new film opened by both at once, 15 times | 30 of 30 |
| One program holding the file for 2 s | the other waits its turn; with a short limit, it gives up cleanly |
| Noticing the other's changes | 20 of 20, within 49 ms, looking every 50 ms |
| **One program on Windows, the other in WSL** | **fails**: "disk I/O error" on the WSL side, half the changes missing; the file stayed whole |

**Verdict:** no central service is needed, for two programs on the same Windows machine. Needed: writes in groups, a check on every save that the record is still as it was read, opening in turn.

**Not proven:** a power cut (only killed processes), a network or synchronized folder, more than two programs.

A first run looked fine without the two programs ever overlapping (no save refused). `meet` and `think` force the overlap; without them the trial proves nothing.
