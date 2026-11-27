import numpy as np

from hmcore import foot_impact as fi


def walk_heel():
    t = np.arange(0.0, 3.0, 1 / 24)
    return t, 0.02 + 0.06 * np.maximum(np.sin(2 * np.pi * t / 1.1), 0.0)


def test_each_step_gives_one_touchdown():
    t, z = walk_heel()
    events = fi.touchdowns(z, 24)
    gaps = np.diff(events)
    assert len(events) >= 2
    assert np.all(np.abs(gaps - 1.1) < 0.06)


def test_touchdowns_on_flat_ground_are_none():
    assert fi.touchdowns(np.zeros(100), 24) == []


def test_a_pulse_arrives_later_and_smaller_further_up():
    n = 2
    normals = np.tile([0.0, 0.0, 1.0], (60, n, 1))
    distance = [np.array([0.05, 1.2])]
    field = fi.pulses([[1.0]], normals, distance, 24, speed=20.0)
    times = np.arange(0.9, 1.3, 0.002)
    series = np.array([field_at(field, x) for x in times])
    near, far = series[:, 0], series[:, 1]
    assert times[np.argmax(far)] > times[np.argmax(near)]
    assert far.max() < near.max()


def field_at(field, t, fps=24, steps=1000):
    frame = int(t * fps)
    step = int((t * fps - frame) * steps)
    return field(frame, step, steps)


def test_a_soft_landing_gives_a_small_pulse_and_a_stamp_a_bigger_one():
    # the heel falls 6 cm at a steady speed, then rests: its landing speed is that speed
    def heel(speed, fps=30):
        drop = list(np.arange(0.08, 0.0, -speed / fps)) + [0.0] * 10
        return np.array([0.08] * 5 + drop)
    for speed in (0.1, 0.4, 0.8):
        events, speeds = fi.touchdowns(heel(speed), 30, speeds=True)
        assert len(events) == 1
        assert abs(speeds[0] - speed) < 0.02
    soft, step, stamp = fi.landing_scales([0.07, 0.37, 1.5], 0.37)
    assert soft < 0.25 and abs(step - 1.0) < 1e-9 and stamp == 2.0


def test_scaled_pulses_follow_their_scale():
    normals = np.tile([0.0, 0.0, 1.0], (60, 1, 1))
    distance = [np.array([0.05])]
    full = fi.pulses([[1.0]], normals, distance, 24)
    half = fi.pulses([[1.0]], normals, distance, 24, scales=[[0.5]])
    a, b = field_at(full, 1.0)[0], field_at(half, 1.0)[0]
    assert a > 0 and abs(b - 0.5 * a) < 1e-9
