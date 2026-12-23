# Initiatives

The full process (initiative → epic → task → contract, branch chain, per-task
loop, stop-and-ask rules) lives in the **mocap-workflow** skill
(`.claude/skills/mocap-workflow/SKILL.md`). Read it before anything else.

Rules specific to this repository:

- **Layout:** `initiatives/<initiative>/epics/<epic>/tasks/<n>-<task>.md`.
  The number is the implementation order, and the file name is the branch name.
- **Done marker:** `-done` suffix on the **file name** (`git mv` in a separate
  commit, right after the implementation commit). Never a status line.
- **Order between epics:** in `initiatives/<initiative>/epics/README.md`.
- **Order between repositories:** in `mocap-studio/HANDOFF.md`.
- **Test suite:** `pytest` at the root (Python repositories) or
  `pio test -e native` (mocap-sync-fw). "Not broken" = green suite.
- **Contracts between repositories** only through the `mocap-contracts` package
  and the session folder layout. Never import code from another mocap repository.
  A change that crosses repositories starts in `mocap-contracts`.

## Open problems

- **Faces, major (2026-11-02):** believable faces are a requirement, and Rafael is
  reconsidering the project over them. **Read [faces](faces/faces.md) before any face,
  character or planning work.**
- **Body results are also bad (Rafael, 2026-11-02).** On 2026-12-07 he pruned the
  failed paths and chose springs and dampers on bones over the whole MPFB body:
  [corpo-molas](corpo-molas/corpo-molas.md). Don't treat body capture as working.

## Index

| Initiative | Status |
|---|---|
| [film-database](film-database/film-database.md) | Under way — proof done 2026-12-21, tasks written — one Harpia database for the writer and the storyboarder; who owns each piece of data |
| [film-migration](film-migration/film-migration.md) | Planned 2026-12-21, outlined — an existing film's files into the database, and back |
| [storyboarder-ui](storyboarder-ui/storyboarder-ui.md) | Planned 2026-12-21; PySide6, English + pt-BR, stays here (2026-12-22); fast-preview and shell done, panel, open-in-blender and output built (gates wait for Rafael), in `dev` since 2026-12-23 — the storyboard as a program: board, panel, elements |
| [piece-library](piece-library/piece-library.md) | Planned 2026-12-21, outlined — reusable `.blend` pieces, local, with a copy in Google Drive |
| [ai-pieces](ai-pieces/ai-pieces.md) | Planned 2026-12-21, outlined — pieces made by AI, any provider |
| [free-models](free-models/free-models.md) | Planned 2026-12-21, outlined — free model sites, only licenses that allow commercial use |
| [paid-generation](paid-generation/paid-generation.md) | Registered 2026-12-21, not to be started — paid 3D generation |
| [writer-cleanup](writer-cleanup/writer-cleanup.md) | Planned 2026-12-21 — the writer's functions one by one: keep, hide, join, remove |
| [faces](faces/faces.md) | Open — the major open problem, its results and the best tool so far |
| [corpo-molas](corpo-molas/corpo-molas.md) | Planned 2026-12-07, under way — the MPFB body on springs and dampers: joint limits and twist, joint helper bones, muscle bones, fat and springs |
| [controles-animador](controles-animador/controles-animador.md) | Planned 2026-12-08, outlined — the rig's controls for the animator: the character map the control surfaces read, a correction layer over the capture, body pose shapes, face controls |
| [roupas-parametricas](roupas-parametricas/roupas-parametricas.md) | Planned 2026-12-07 — garments made to a character's measure from 2D patterns: technical sheet (ARD-031 shorts v3 first), lines on the body, placed at rest, bound to the armature |
| **human-model** — our own full-body model in layers, bones to skin | First pass 2026-11-03; pruned 2026-12-07, code at tag `arquivo/modelo-humano-2026-12-07` (history: `git log -- initiatives/human-model`) |
| **muscle-physics** — what simulated tissue can do | Dropped 2026-12-07 in the pruning (code at tag `arquivo/modelo-humano-2026-12-07`; history: `git log -- initiatives/muscle-physics`) |
| **tissue-research** — measured tissue data | Dropped 2026-12-07 in the pruning (history: `git log -- initiatives/tissue-research`) |
| **xray-view** — see through the layered model | Dropped 2026-12-07 in the pruning (history: `git log -- initiatives/xray-view`) |
| **floor-contact** — a floor the character stands on | Dropped 2026-12-07 in the pruning (history: `git log -- initiatives/floor-contact`) |
| [animation-face](animation-face/animation-face.md) | Planned, under way — the animation body's face, judged against the mouth faders: faders on the new face, lip contact, soft tissue, eyes, audio to face, more actors |
| **animation-body** — a whole MPFB2 woman with folds and walking shock waves | Dropped 2026-12-07 in the pruning: springs replace the waves (history: `git log -- initiatives/animation-body`) |
| **body-type-selection** — silhouette and biotype by name, bones from measures | Dropped 2026-12-07 in the pruning; all of it on branch `body-type-selection-backup` (history: `git log -- initiatives/body-type-selection`) |
| **fast-review** — both bodies in one Blender file | Dropped 2026-12-07 in the pruning (history: `git log -- initiatives/fast-review`) |
| [bugs](bugs/bugs.md) | Backlog |
| [baseline](baseline/baseline.md) | Planned — not active while the MVP (`MVP-plan.md`) is on hold |
| [versioning](versioning/versioning.md) | To be planned — one versioning system for the whole workflow |
| **face-anatomy** — anatomy research for a character that moves like a person | Done 2026-11-02; findings in `human-model` (history: `git log -- initiatives/face-anatomy`) |
| **face-audio** — mouth from recorded speech with Audio2Face-3D | Retired 2026-11-03; see [faces](faces/faces.md) (history: `git log -- initiatives/face-audio`) |
| **face-video** — eyes and brows from video, merged with the Audio2Face mouth | Retired 2026-11-03; see [faces](faces/faces.md) (history: `git log -- initiatives/face-video`) |
| **face-character** — declared per-character face gain | Retired 2026-11-03; see [faces](faces/faces.md) (history: `git log -- initiatives/face-character`) |
| **face-in-shot** — the MVP character speaks | Retired 2026-11-03; see [faces](faces/faces.md) (history: `git log -- initiatives/face-in-shot`) |
| **environments** | Moved 2026-11-03 to `mocap-blender` `initiatives/environments/` |
