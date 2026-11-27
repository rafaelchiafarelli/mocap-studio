"""The moment each foot touches the ground, and the pulse it sends up the body (initiative animation-body). The impact lasts less than a frame, so it's built from the event, not from the motion."""
from __future__ import annotations

import numpy as np

CONTACT_M = 0.012  # above the foot's lowest height, within this the heel counts as on the ground
LIFTED_M = 0.03  # it must have risen this far since the last touch


SPEED_FRAMES = 3  # a touchdown's speed: the fastest descent of the heel over this many frames before it


def touchdowns(heel_z, fps, speeds=False):
    """Times (s) where the heel comes down to the ground. heel_z: one foot's heel height per frame. With speeds, also each
    touchdown's landing speed (m/s): the heel's fastest descent over the SPEED_FRAMES frames before it."""
    ground = float(np.min(heel_z))
    contact, lifted, events, v = ground + CONTACT_M, ground + LIFTED_M, [], []
    up = heel_z[0] > lifted
    for f in range(1, len(heel_z)):
        if up and heel_z[f] <= contact:
            a, b = heel_z[f - 1], heel_z[f]
            events.append((f - 1 + (a - contact) / max(a - b, 1e-9)) / fps)
            seg = np.asarray(heel_z[max(0, f - SPEED_FRAMES): f + 1], float)
            v.append(float(max(0.0, -(np.diff(seg) * fps).min())) if len(seg) > 1 else 0.0)
            up = False
        elif not up and heel_z[f] > lifted:
            up = True
    return (events, v) if speeds else events


def landing_scales(speeds, ref_speed, most=2.0):
    """Each touchdown's pulse in proportion to how fast the foot came down, against ref_speed (a walk's heel strike lands
    at ~0.37 m/s): a foot set down softly barely shakes the body, a stamp shakes it up to `most` times a step's."""
    return [min(most, max(0.0, s / ref_speed)) for s in speeds]


def pulses(events, normals, distance, fps, height=None, size=90.0, width=0.012, speed=40.0, reach=0.9, scales=None):
    """A function of (frame, substep, steps) giving, per vertex, the acceleration the impacts add along the normal.
    events: per foot, its touchdown times; distance: per foot, each vertex's distance from it along the skin; normals: frames x vertices x 3. The pulse goes up, as a heel strike does.
    scales: per foot, one factor per touchdown (landing_scales); without it every touchdown is a full step."""
    if scales is None:
        scales = [np.ones(len(t)) for t in events]
    feet = [(np.asarray(t, float), np.where(np.isfinite(d), d, 1e9)) for t, d in zip(events, distance)]
    gains = [np.asarray(g, float) for g in scales]
    attenuations = [np.exp(-d / reach) for _, d in feet]
    delays = [d / speed for _, d in feet]

    def field(frame, step, steps):
        t = (frame + (step + 0.5) / steps) / fps
        total = np.zeros(normals.shape[1])
        for (times, _), attenuation, delay, gain in zip(feet, attenuations, delays, gains):
            near = (times > t - 0.2) & (times < t + 0.05)
            for t0, g in zip(times[near], gain[near]):
                total += g * attenuation * np.exp(-(((t - t0 - delay) / width) ** 2))
        return size * total * normals[min(frame, len(normals) - 1)][:, 2]

    return field
