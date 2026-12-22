# ai-pieces — pieces made by AI, from any provider

**Status:** Planned 2026-12-21, epics outlined. Needs `piece-library/format`.

**Goal:** from the description in the bible to a `.blend` piece, with Claude or another AI, without the storyboarder depending on one of them.

**Repository:** `mocap-storyboard`.

**The contract, the same for every provider:** in go the description, reference pictures, size and what it is (hard object, plant, creature, garment, set); out come one or more proposals, each with a picture, its origin, license and cost. **Rafael approves; nothing enters a film by itself.**

**Two families:**
1. **AI that writes a Blender script** (Claude, other language models). Light, clean, editable; good for machines, furniture, sets. The pieces of 2026-12-20 were made this way.
2. **AI that gives a finished mesh** (services, or a model on this computer). Better for organic shapes; arrives dense and with a photo texture.

**What has to be proven first:**
- The ink on a mesh of the second family: a dense, irregular mesh may fill the drawing with false lines. If simplifying it doesn't solve that, the family is out.
- What a piece costs, in tokens or credits, and how many attempts until approval. Cost already stopped the pre-production agents.

**Risks:**
- A script written by an AI is code that runs on this computer. It runs apart from the film: a separate Blender, a time limit, no network, and only the finished `.blend` comes out. Blender doesn't isolate a script by itself, so how to do it is a task.
- Keys never go in a repository or in the film.
- Descriptions and pictures of an unreleased film go to the provider: Rafael decides what may leave, per provider.

## Epics (outlined)

1. `proof` — the same three elements (time machine, tree, wizard's hat) through each family; ink, cost and time side by side.
2. `clean-up` — any mesh becomes a piece: scale, front, simplification, flat colours.
3. `provider-claude` — the first one.
4. `second-provider` — proves that the contract isn't Claude's in disguise.
5. `local-model` — only with a license that allows commercial use and measured on the RTX 4080 (project rule).

**Decision for Rafael:** which providers he already has a key for; monthly limit.

**Gate:** two wizards, one with a hat, a forest and a time machine, described only in the bible, drawn in one panel.
