# Dependencies — what to download, and where it lives

**Status: kept current; agreed as a baseline on 2026-10-04.** Versions marked **?**
are still to be pinned.

## The three rules

| Kind | Where it lives | How the version is locked |
|---|---|---|
| **A. Software we compile ourselves** | Git submodule of the repo that builds it | Submodule pinned to a tag/commit |
| **B. Libraries our code imports** | The repo's `Dockerfile` | Base image by digest, apt packages by version, Python by lockfile with hashes |
| **C. Apps we run** (Blender, …) | `/mnt/g/mocap-studio-downloads/apps/` | Version in the folder name + `SHA256SUMS` |

Raw takes and other large data also go on `/mnt/g/mocap-studio-downloads/`
(layout at the end).

---

## A. Compiled ourselves → submodules

| Software | Used for | Submodule of | Pin | Notes |
|---|---|---|---|---|
| **Harpia** (`rafaelchiafarelli/harpia`) | `.harpia` → Python package and Java Gradle project (Harpia's Python and Java targets), including the ZeroMQ transport for the hand-off events and the camera control channel (pyzmq / JeroMQ on Android); used as a black box | `mocap-contracts` (`third_party/harpia`) | **`V7`** (2026-11-01 V6: fixed hidden field names `HARPIA_*`, optional presence through the database, `read_by_<field>`, `autokey`, transitive imports; V7: the nested-list defect fixed, a list of messages inside a table message may hold only plain fields and anything deeper is refused, `LISTED_RECORD_FIELD`) | Used only through its documented interface. The pin moved V4 → V5 in `mocap-contracts` messages-v0/7 (same generated code), V5 → V6 in workflow-records/2, released in `v0.8.0` (same wire numbers), and V6 → V7 in `v0.9.0`. |

Nothing else is planned to be compiled from source. FFmpeg, OpenCV and
MediaPipe all come as prebuilt packages (B). **We'll probably have to patch
FreeMoCap ourselves.** When that happens, it moves here as a fork submodule of
`mocap-extract`, pinned to our patched commit.

---

## B. Libraries → Dockerfiles

One Dockerfile per Python repo, so each one keeps its own isolated environment.
This replaces the "separate venvs" in `initiatives/baseline/epics/bootstrap/tasks/1-repos-yaml-and-bootstrap.md`.

**Locking mechanism (proposal):** `requirements.in` (direct deps) →
`uv pip compile --generate-hashes` → `requirements.lock`, committed. The Dockerfile
installs only from the lockfile. Base images are pinned by `@sha256:` digest.

### Shared base

| Item | Version | Why |
|---|---|---|
| Python | **3.12** | FreeMoCap 1.8.2 needs `>=3.10,<3.13`; skellytracker `<3.13`. Use the same minor everywhere. |
| Base image | `ubuntu:24.04@sha256:…` (digest pinned when the first Dockerfile is written) | System Python is 3.12. Same base for every image, `mocap-extract` included (the CUDA runtime comes inside the torch wheels). |
| FFmpeg + ffprobe | apt, version from the base image | Recording (`-c:v copy`), per-frame timestamps, resampling |
| `v4l-utils` (`v4l2-ctl`) | apt | Only for UVC webcams, **parked** (`mocap-capture/initiatives/future/uvc/`): not needed now |
| `pytest` | lockfile | Test suite in every Python repo |

### Per repo

| Repo | Direct dependencies | Version constraints we already know |
|---|---|---|
| `mocap-contracts` | the generated Python package's own runtime deps (protobuf among them), `hatchling`. Generation needs only Harpia's Docker image, no `protoc` of ours. | **protobuf 4.25.x**: MediaPipe 0.10.14 needs `protobuf>=4.25.3,<5`. `mocap-extract` imports both, so the range the generated package declares must include 4.25.x (checked in bootstrap/2). Newest release: `v0.9.0` (2026-12-22: the film's database tables, `human_model.harpia`), the one to pin; every release is in its `CHANGELOG.md`. Its slow tests (`make test-slow`) use `gradle:8.7-jdk17`, pinned by digest. |
| `mocap-capture` | `mocap_contracts`, `pyyaml` + `pydantic` 2 (config validation), `typer`, `pyudev` | Runs on the recorder PC. `rsync` + `openssh-client` (apt) for the hand-off; the container needs `--device /dev/video*`. |
| `mocap-extract` | `mocap_contracts` (incl. its ZeroMQ receiver), `freemocap==1.8.2`, `opencv-contrib-python==4.8.*` | FreeMoCap pins `skellytracker[all]==2025.10.1024`, which pulls in `mediapipe==0.10.14`, `torch==2.8.*`, `torchvision==0.23.*`, `ultralytics~=8.3.132` and `numpy<2`. |
| `mocap-adapt` | `mocap_contracts`, `numpy<2`, `scipy` (Butterworth), One Euro filter (small, can be vendored) | Keep `numpy<2` so it matches extract. |
| `mocap-studio` | stdlib + `pyyaml` (CLI and study report) | `shellcheck` (apt) for `bootstrap.sh` |
| `mocap-dashboard` | `fastapi`, `uvicorn`, `pydantic` 2; UI: React + Vite on Node.js 22 (build only) | Python 3.12, **Docker** (decided 2026-10-12): `ubuntu:24.04` + `node:22-bookworm-slim` (UI build stage) pinned by digest, `requirements.lock` with hashes. |
| `mocap-preprod` | `pytest`, `mcp` (the MCP Python SDK, MIT) for the agents' workflow tool; `mocap_contracts` | Python 3.12, **Docker** for the tests and the MCP server only (the agents themselves run no Python): `ubuntu:24.04` pinned by digest, `requirements.lock` with hashes. **Exception (Rafael, 2026-10-31): `mocap-contracts` is not pinned.** The image installs its newest `v*` release tag at build (`docker/test.sh` reads it with `git ls-remote` and passes it as a build argument), and the test run prints it. The agents read the formats from the `mocap-contracts` checkout beside the repository. A format change that breaks the agents shows up as a failing test. |
| `human-model` (in `mocap-studio`) | `numpy`, `scipy`, `nibabel`, `scikit-image`, `pytest` (`requirements.txt`, hashed; nibabel and scikit-image served code archived on 2026-12-07). **Reference image:** `mediapipe==0.10.14`, its OpenCV, `pillow` (`requirements-reference.txt`, hashed; `Dockerfile.reference`, with `libgl1` and `libglib2.0-0t64` by apt version); mediapipe 0.10.14 is no longer on PyPI, so it can't be rebuilt from scratch (bug 27 of `initiatives/bugs/epics/human-model`) | `python:3.12-slim` pinned by digest for both. The GPU image (Warp) was removed on 2026-12-07 with the code that used it (tag `arquivo/modelo-humano-2026-12-07`) |
| `mocap-audio` | shared utilities: `numpy<2`, `scipy`, `soundfile`, `librosa` | Each generator (ACE-Step 1.5, MOSS-SoundEffect, Chatterbox, Kokoro) in its **own** environment with cu128 torch; weights under `models/` (section D) with their license recorded. Commercial-use licenses only. |
| Streaming tests | already have their own Dockerfiles (JDK 17, Android SDK 34, Gradle 8.7, adb) | Base image and SDK packages aren't pinned by digest yet. |
| `mocap-camera-app` | Android SDK 34, JDK 17, Gradle (as `camera-stream-eval`); `mocap-contracts` generated Java (protobuf, gRPC, JeroMQ via Harpia's Java target) | Base image pinned by digest from the start (bootstrap/1). **`minSdk 24`** (Harpia's verified Android configuration). |

**Decisions for B**
- **FreeMoCap 1.8.2 for the baseline** (decided).
  **Watch item:** check FreeMoCap 2.0 (`v2.0.0-alpha.x`: SkellyCam/SkellyTracker
  rewrite, Blender 5 support) for a stable release whenever we touch
  `mocap-extract`. We'll probably patch FreeMoCap, so a newer line on the horizon
  matters: a patch may be easier to make, or already made, on 2.0.
- **Processing PC GPU: NVIDIA GeForce RTX 4080, 16 GB VRAM** (Ada, `sm_89`), Windows
  driver 591.86, which supports up to CUDA 13.1.
  **`mocap-extract` uses the CUDA 12.8 build of torch:** `torch==2.8.*+cu128` and
  `torchvision==0.23.*+cu128` from `https://download.pytorch.org/whl/cu128`,
  on the shared `ubuntu:24.04` base. The torch wheels bundle the CUDA runtime, so
  no `nvidia/cuda` base image is needed. The only host requirement is a Windows
  NVIDIA driver that supports CUDA ≥ 12.8 (driver ≥ 570), and 591.86 does.
  Don't drop the driver below that.
- The processing PC runs **Windows**, so the containers run in Docker Desktop on
  WSL2 with GPU passthrough (NVIDIA Windows driver + `--gpus all`). No Linux CUDA
  driver inside WSL.
- FreeMoCap pulls in PySide6 (GUI). We run it headless, so we only accept the size cost (no display needed).

---

## C. Apps → `/mnt/g/mocap-studio-downloads/apps/`

| App | Version | Files to download | Runs on |
|---|---|---|---|
| **Blender** | **5.2.2 LTS** (supported until July 2028) | `blender-5.2.2-windows-x64.zip` (portable, no installer) | Windows PC (the best machine, same as the processing PC) |
| **FreeMoCap Blender add-on** | `v2026.04.1041` (AGPL-3.0) | release `.zip`, unpacked next to it | Not installed: `mocap-blender` runs it from the unpacked folder |
| **MPFB** | `2.0.18` (code GPL-3.0+, MakeHuman base mesh and rigs CC0) | `add-on-mpfb-v2.0.18.zip` from extensions.blender.org | Installed into Blender's **portable** folder (`blender-5.2.2-windows-x64/portable/`), not the Windows profile |
| **OpenSeeFace** | `v1.20.5` (code and models BSD-2-Clause) | `OpenSeeFace-v1.20.5.zip`, sha256 `c9223f35...`, unpacked in `apps/openseeface/v1.20.5/` | Windows. Face experiment only (`experiments/face-mouth/`) |
| **Parrot Lipsync** | `1.1.4` (manifest says MIT, repository GPL-3.0; **not settled**) | `parrotLipsync-1.1.4-windows-x64-blender_5.1.0.zip`, sha256 `1f25b279...`, in `apps/parrot/` | Installed into Blender's extensions. Old test only: the faders don't use it |
| **Tissue** | `0.3.76` (GPL-3.0+), `add-on-tissue-v0.3.76.zip` in `apps/tissue/`, sha256 `997e9114...` | From extensions.blender.org | Installed into Blender's extensions. Human-model experiment only; recommended against |
| **Mouth Faders** | `0.2.0` (ours, `experiments/face-mouth/mouth_faders/`) | Built and installed by `run_experiment.py` | Installed into Blender's extensions. Face experiment only |
| **Human Model Editor** | `0.1.0` (ours, GPL-3.0-or-later like MPFB; source archived 2026-12-07 at tag `arquivo/modelo-humano-2026-12-07`, only `human-model/hm_editor/tape.py` kept) | The zip stays in `apps/hm-editor/` | Still installed into the portable Blender's extensions |
| Android platform-tools (`adb`) | **?** (pin a release zip) | `platform-tools_r<ver>-<os>.zip` | Only needed outside Docker, e.g. Windows side |
| `usbipd-win` | **?** | `.msi` | Windows host, to attach USB devices to WSL2. Only UVC webcams (**parked**) needed it: not needed now |
| Windows Python | `3.12.10` (PSF; the last 3.12 with Windows binaries) | `python.3.12.10.nupkg` from nuget.org (published by the Python Software Foundation), sha256 `0eb85c2d...`, unpacked in `apps/python/3.12.10/` | Windows host, unpacked and not installed: the installer would overwrite the registry entries of the Store's Python and Miniconda. Runs the native `mocap-writer`. The stream-eval scripts also measure from Windows because WSL2 NAT stalls TCP. |
| Docker Engine / Desktop | **?** | — | Every PC. It runs B, so it can't live inside B. |
| NVIDIA Container Toolkit | `1.20.1-1` (Apache 2.0) | NVIDIA's apt repository, installed with `sudo` by `setup_gpu_host.sh` (archived 2026-12-07 at tag `arquivo/modelo-humano-2026-12-07`) | Processing PC, in WSL (Ubuntu 24.04, `docker.io` 29.1.3). Lets a container use the GPU; no image uses it since 2026-12-07. Never install a driver inside WSL: the Windows driver provides it |

The add-on and the `mocap-contracts` wheel have to work with **Blender's bundled
Python**, which is not ours: **Blender 5.2.2 bundles Python 3.13.13 and numpy
2.3.4** (checked 2026-10-12, `mocap-blender` mvp/shot task 1).

**Notes for C**
- **Exception to rule B** (Rafael, 2026-12-20): the native Windows
  `mocap-writer` has its libraries in a Windows venv, not in Docker, from its
  own hashed lockfile (`mocap-writer/windows/requirements.lock`). Docker stays
  its development and test environment. Only for `mocap-writer`.
- **Exception to rule B** (Rafael, 2026-12-21): the storyboarder
  (`mocap-storyboard/`) runs on the native Windows Python too, with its own
  hashed lockfile (`mocap-storyboard/requirements.lock`, one for Windows and
  WSL). It starts the Windows Blender and shares the film's database with the
  writer, and a database written from Windows and WSL at once fails
  (`initiatives/film-database/proof/README.md`). Its venv in WSL is for tests
  and for a film that has no database yet. Its window is PySide6-Essentials
  6.12.1 (Qt for Python, LGPL-3.0: commercial use allowed, linked as the
  wheels ship it; storyboarder-ui shell/1, 2026-12-22).
- Blender runs on **Windows** for now. The Linux archive gets added only if that changes.
- Blender 5.2.2 runs the FreeMoCap add-on `v2026.04.1041` headless (verified
  2026-10-12 on FreeMoCap's test recording). It sets the scene to 24 fps; our
  takes are 30, so `mocap-blender` sets it back.
- Paths handed to Windows Blender (`\\wsl.localhost\...`) must stay under 260
  characters, or files silently "don't exist": keep the data root short (`~/mocap-data`).
- **Test fixtures** (`/mnt/g/mocap-studio-downloads/fixtures/`, sha256 next to each):
  FreeMoCap's test recording (skellysamples `test_data_v06_09_25`, AGPL-3.0; `make
  fixtures` in `mocap-extract`) and its 60-frame `mocap-extract body` output
  (`freemocap-test-output-60f`, for `mocap-blender`).
- `/mnt/g/` is the Windows `G:` drive, so the Windows apps run straight from
  `G:\mocap-studio-downloads\apps\`.

---

## D. Models and data files (not in the three rules — proposal)

| Item | Needed by | Proposal |
|---|---|---|
| MediaPipe pose/hand models | FreeMoCap (baseline) | Bundled inside the `mediapipe` wheel, so they're locked by B. Nothing to download. |
| YOLO weights (if skellytracker uses them) | FreeMoCap | `downloads/models/` with SHA256, mounted read-only into the container |
| MediaPipe Face Landmarker | Face experiments | Apache-2.0, in `models/face_landmarker/` |
| BootsTAPIR | Face experiment, dense tracking (`experiments/face-history/dense_face/`) | Apache-2.0, weights included, in `models/tapir/` |
| Audio2Face-3D v3.0 | Face experiment (`experiments/face-history/audio2face/`) | NVIDIA Open Model License, read but not yet confirmed by Rafael, in `models/audio2face-3d-v3.0/` |
| TotalSegmentator CT dataset v2.0.1 labels | `human-model` (archived 2026-12-07): bones and statistics | CC BY 4.0, in `models/totalsegmentator-ct-v2.0.1/`, read by byte range from Zenodo 10047292 |
| BMF Toolkit, commit `e3e781e` | `human-model` (archived 2026-12-07): legs and feet | zlib, in `models/bmf-toolkit/` |
| Rajagopal 2016 model and geometry | `human-model` (archived 2026-12-07): forearm, hand, leg muscle paths | MIT on SimTK; files from `opensim-models`, in `models/rajagopal-2016/` |
| Fukuchi 2018 ASCII data | `human-model` (archived 2026-12-07): walking | CC BY 4.0, in `models/fukuchi-2018/` |
| ANSUR II CSVs | `human-model` (archived 2026-12-07): validation only | Public release, in `models/ansur-ii/` |
| MPFB asset packs | Character tests | CC0, in `apps/mpfb/` |
| Allosaurus `uni2005` | Face experiment (`experiments/face-mouth/`) | Code GPL-3.0; **model's terms not found, settle before production**. Saved in `face/baseline_mouth_faders_2026-11-02/generated/` |
| ChArUco calibration board | Calibration | **Changed 2026-10-12 to A4** (A0 couldn't be printed): FreeMoCap "5x3 Charuco", 55 mm squares, A4 landscape: `calibration/charuco-5x3-55mm-A4.pdf`. Detects to ~2.5 m from a 1920 px camera, so cameras stay within that of the volume centre. A second board, `calibration/charuco-5x3-55mm-A4-wall-ids7-13.pdf` (same layout, markers 7–13), is for the wall: FreeMoCap ignores it, so it can stay up during calibration takes. The A0 file (200 mm) stays for a bigger volume (`mocap-capture` studio-setup decision 2) |

---

## Proposed layout of `/mnt/g/mocap-studio-downloads`

```
/mnt/g/mocap-studio-downloads/
├── apps/
│   ├── blender/5.2.2/                     blender-5.2.2-linux-x64.tar.xz …
│   ├── freemocap-blender-addon/v2026.04.1041/
│   └── …/<version>/
├── models/<name>/<version>/               weights + SHA256
├── calibration/                           board PDFs
├── fixtures/                              test recordings, sha256 next to each
├── face/                                  face tests and the frozen mouth-fader baseline
├── review/<date>/                         files for Rafael to look at, never committed
├── backups/                               copies of data worth keeping
├── sessions/<session>/<take>/             raw takes (one file per camera)
├── SHA256SUMS                             one line per downloaded file
└── MANIFEST.md                            what, version, source URL, date — mirrors section C/D
```

Docker volumes mount `models/` (read-only) and `sessions/` into the containers.

**Takes are recorded to the recorder PC's local fast SSD first and copied here
afterwards** (decided). This drive is the archive, not the recording target. The
recorder PC (fast SSD, 2 CPUs) is currently commissioned to another task. How
and when the copy happens is part of the recorder → processing PC hand-off
contract, still to be planned in `mocap-contracts`.
