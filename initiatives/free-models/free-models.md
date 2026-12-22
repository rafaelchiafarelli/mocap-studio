# free-models — pieces from free model sites

**Status:** Planned 2026-12-21, epics outlined. Needs `piece-library/format` and `ai-pieces/clean-up`.

**Goal:** find a free model from inside the storyboarder and turn it into a piece, with its license recorded.

**Repository:** `mocap-storyboard`.

**Free to download isn't free to sell.** The project accepts only licenses that allow commercial use, so each site is treated by what it allows. Checked by web search on 2026-12-21; the terms are to be read in full before each task:

| Site | What was found | Plan |
|---|---|---|
| Poly Haven | everything CC0; the API may be used commercially, asks for a credit and has its own terms | first |
| Sketchfab | download API with a license filter; each user signs in with their account; the license must be shown | second, CC0 and CC-BY only |
| Free3D | no API found; free models may carry the uploader's own terms, sometimes personal use only | by hand: Rafael downloads, the program asks for the license and link |
| Tripo | not a model site but an AI generator; most sources say the free plan is public and not for commercial use | moved to `paid-generation` |

## Epics (outlined)

1. `import-a-file` — any `.glb`, `.fbx`, `.obj` or `.blend` that Rafael downloaded becomes a piece; license and link required. Serves every site, including those without an API.
2. `poly-haven` — takes over the writer's `visual-references/poly-haven`.
3. `sketchfab`.
4. `credits` — the film's list of who must be credited.

No scraping of sites without an API.

**Gate:** a tree from a site is in a panel, and its author is in the film's credits.
