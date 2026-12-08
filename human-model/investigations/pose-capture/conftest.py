"""test_two_cameras.py needs OpenCV, which only the reference image has, and that image has no pytest (bug 27 of
initiatives/bugs/epics/human-model). In the plain image (`hm.sh pytest`) it is left out of collection; it runs as
`hm.sh --ref python human-model/investigations/pose-capture/test_two_cameras.py`."""
import importlib.util

collect_ignore = [] if importlib.util.find_spec("cv2") else ["test_two_cameras.py"]
