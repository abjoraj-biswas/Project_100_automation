"""Wet paws (2D): water beads on a paw and drops dripping down from it. Draw it after the host, once per paw.
3D twin: engine/addons/3d/drips.py (stage prop "drips"). First used in kids-cartoon 2026-11-25 video1.
"""
from engine.kit import *


def drips(p, x, y, s=1.0, t=0.0, n=3, beads=True, fall=120):
    """x, y = the paw centre. n falling drops loop every ~1.1 s and fall `fall` px; beads=True adds
    3 droplets sitting on the paw."""
    if beads:
        for dx, dy, r in ((-10, -8, 6), (11, -4, 5), (0, 9, 6)):
            water_drop(p, x + dx * s, y + dy * s, r * s)
    for k in range(n):
        ph = (t * 0.9 + k / n) % 1
        water_drop(p, x + (k - (n - 1) / 2) * 9 * s, y + 22 * s + fall * s * ph * ph, 8 * s)
