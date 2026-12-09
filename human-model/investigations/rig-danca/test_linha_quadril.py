"""fita_extra.pit, the navel finder, on synthetic front profiles (body faces -Y: a pit is a local rise of y)."""
import os, sys
import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hm_editor")]
import fita_extra as F

Z = np.arange(0.84, 1.14, 0.002)


def belly(z):
    """A belly bulging forward at 0.92 m, sloping back below to the pubis and above to the waist."""
    return -0.14 + 0.3 * (z - 0.92) ** 2


def test_finds_the_pit_at_its_height():
    y = belly(Z) + 0.004 * np.exp(-((Z - 0.985) / 0.006) ** 2)
    i, depth = F.pit(Z, y)
    assert abs(Z[i] - 0.985) <= 0.002
    assert 0.002 < depth <= 0.004


def test_a_sloping_belly_with_no_pit_is_refused():
    with pytest.raises(ValueError):
        F.pit(Z, belly(Z))


def test_a_pit_near_the_window_end_is_found():
    y = belly(Z) + 0.003 * np.exp(-((Z - 1.122) / 0.004) ** 2)
    i, _ = F.pit(Z, y)
    assert abs(Z[i] - 1.122) <= 0.002
