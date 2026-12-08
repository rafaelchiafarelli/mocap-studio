# The capture's image cannot be rebuilt, and no one image runs every check

- **Symptom:** `docker build -f human-model/Dockerfile.reference` fails: `No matching distribution found for mediapipe==0.10.14` (PyPI now offers 0.10.15 and later). `hm.sh --ref` works only because `mocap-human-model-ref` is cached on this machine.
- **Where:** `human-model/requirements-reference.txt` (pins `mediapipe==0.10.14`); `pytest.ini` points pytest at `human-model/investigations`, whose `test_two_cameras.py` imports OpenCV, which only the reference image has, and that image has no pytest.
- **Reproduce:** `docker build --no-cache -f human-model/Dockerfile.reference human-model`; before the `conftest.py`, `human-model/hm.sh pytest` failed collecting (`No module named 'cv2'`).
- **Impact:** a new machine cannot build the capture's image. Since 2026-12-07 `human-model/investigations/pose-capture/conftest.py` leaves `test_two_cameras.py` out of `hm.sh pytest` when OpenCV is missing, so the suite runs in two commands: `hm.sh pytest` and `hm.sh --ref python human-model/investigations/pose-capture/test_two_cameras.py`.
- **Also hit (2026-12-07):** `mocap-extract`'s `make venv` fails the same way: `freemocap==1.8.2` pins `mediapipe==0.10.14` (`No matching distribution found`), so its suite could not run after the merge into its `dev` on 2026-12-07.
- **Status:** Open. Likely fix: Rafael chooses a newer mediapipe (it may change the capture's landmarks), then one image with pytest.
