# 1 — Where the time goes

**Repository:** `mocap-studio` (`mocap-storyboard/`) · **Needs:** nothing

**In:** a neutral film made by the tests (no film of Rafael's): one scene, one shot with a character and a prop.

**Out:** `mocap-storyboard/scripts/medir.py <film root>`: draws the film's first shot 5 times on Windows and prints, per run, the time of each step: Blender's start, building the scene (`monta_quadro.py`), Blender's start again, Line Art and passes (`traco_blender.py`), ink (`traco_svg.py`), PNG (`resvg`), records. The numbers go into this file's notes.

**Done when:** the numbers are in the notes, and say which steps task 2 and 3 must remove.

**Notes (2026-12-22):**
- `scripts/medir.py --neutro`, 5 runs on this PC (RTX 4080, OptiX), neutral film on `C:`, panel 1920×1080. Medians, in seconds:

  | step | s |
  |---|---|
  | Blender start, nothing to do (counted twice per panel) | 0.46 |
  | build the scene (`monta_quadro.py`, its Blender start included) | 1.59 |
  | lines and passes (`traco_blender.py`, its Blender start included) | 5.24 |
  | ink (`traco_svg.py`, a new Python) | 1.22 |
  | PNG (`resvg`) | 0.17 |
  | the rest (shot, records, files) | 0.03 |
  | **panel** | **8.28** |

- **The plan's guess was wrong:** starting Blender twice is 0.92 s, 11% of the panel. Inside the steps (profiled once each):
  - `traco_blender.py` 4.75 s of script: the light render (96 samples) 3.0-3.2 s, of which the **denoiser on the CPU** (OpenImageDenoise, `denoising_use_gpu` off) is about 2.5 s: the same render without denoising takes 0.44 s, with OIDN on the GPU 0.61 s, with the OptiX denoiser 0.55 s. The ids render 0.30 s; Line Art bake 0.55 s; `np.savez_compressed` of the passes 0.54 s.
  - `monta_quadro.py` 1.1 s of script: 0.93 s is the mannequin, made of one icosphere every 1.2 cm along each limb (`limb`).
  - `traco_svg.py` 1.24 s: regions 0.50 s, writing the brush paths 0.38 s, imports 0.24 s.
- **What tasks 2 and 3 must remove:** the CPU denoiser (2.5 s), then the mannequin rebuilt each time (0.9 s), the compressed passes file (0.5 s), the two Blender starts and the ink's imports (1.2 s). That would leave about 2 s of real work (renders 0.75 s, Line Art 0.55 s, ink 1.0 s). About a second needs task 3 too: on a camera change keep the scene, the mannequin and the GPU warm.
- **For Rafael:** moving the denoiser to the GPU changes the light pass by tiny amounts, so the drawing is not byte for byte the old one. Task 2's done-when asks for byte for byte; either the comparison becomes "the same drawing to the eye, the light pass within a tolerance", or the GPU denoiser is a separate change he looks at.
