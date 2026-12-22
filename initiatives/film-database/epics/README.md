# film-database — epics and tasks, in order

1. **two-writers**: 1 proof (done 2026-12-21), 2 shared access (done 2026-12-21), 3 stale check and owner (done 2026-12-21)
2. **storyboard-tables**: 1 shots, 2 elements and pieces, 3 drawings, 4 the engine reads the database (all done 2026-12-21)
3. **writer-tables**: 1 bible, 2 notes and shot marks, 3 scenes, settings and front matter, 4 history (all done 2026-12-21)
4. **safety**: 1 backup copy, 2 export to files, 3 where a film may be opened (all done 2026-12-21; the writer's part waits for a `mocap-contracts` release)

5. **writer-storage**: 1 contracts, 2 store, 3 database store, 4 history and review, 5 live, 6 change-over, 7 gate (planned 2026-12-22, `writer-storage/README.md`; decisions D1-D4 for Rafael)

`film-migration` (`converter`, `real-film`) came between 4 and 5 (done 2026-12-22).

`storyboard-tables` and `writer-tables` need `two-writers`, not each other. `storyboard-tables/4` needs `writer-tables/1-3` to stop reading the writer's files. The tables of both go into one `mocap-contracts` release, so the database changes shape once.
