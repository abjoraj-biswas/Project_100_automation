"""Block tower (2D twin of engine/addons/3d/block_tower.py)."""
from engine.kit import *


def block_tower(p, x, y, s=1.0, t=0.0, count=4):
    """Toy blocks stacking one by one; (x, y) = bottom centre, each block 64 px at s=1."""
    for k in range(count):
        t0 = 0.4 + 0.7 * k
        if t < t0:
            break
        u = min(1.0, (t - t0) / 0.45)
        block(p, x, y - (64 * k + 32) * s - 90 * s * (1 - u * u), 64 * s, BLOCK_COLS[k % len(BLOCK_COLS)])
