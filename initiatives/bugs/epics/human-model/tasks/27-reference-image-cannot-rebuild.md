# The capture's image cannot be rebuilt, and no one image runs every check

- **Symptom:** `docker build -f human-model/Dockerfile.reference` fails: `No matching distribution found for mediapipe==0.10.14` (PyPI now offers 0.10.15 and later). `hm.sh --ref` works only because `mocap-human-model-ref` is cached on this machine.
- **Where:** `human-model/requirements-reference.txt` (pins `mediapipe==0.10.14`); `pytest.ini` points pytest at `human-model/investigations`, whose `test_two_cameras.py` imports OpenCV, which only the reference image has, and that image has no pytest.
- **Reproduce:** `docker build --no-cache -f human-model/Dockerfile.reference human-model`; `human-model/hm.sh pytest` (collection error, `No module named 'cv2'`).
- **Impact:** the checks run one by one: `hm.sh --ref python human-model/investigations/pose-capture/test_*.py` (all three passed on 2026-12-07). A new machine cannot build the capture's image.
- **Status:** Open. Likely fix: Rafael chooses a newer mediapipe (it may change the capture's landmarks), then one image with pytest.
