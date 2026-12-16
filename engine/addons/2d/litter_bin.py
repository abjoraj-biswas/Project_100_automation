"""2D twin of the "litter_bin" stage prop: a smiling green bin and rubbish that floats into it."""
import math
from engine.kit import *

BIN_GREEN = (120, 205, 140); BIN_RIM = (80, 170, 110); BIN_HOLE = (55, 110, 80); BIN_PAPER = (250, 250, 245)
BIN_BANANA = (255, 218, 70); BIN_JUICE = (255, 160, 70)


def _litter(p, kind, x, y, s):
    if kind == "banana":
        for dx in (-34, 0, 34):
            p.line([(x, y - 46 * s), (x + dx * s, y - 8 * s)], INK, 22 * s)
        for dx in (-34, 0, 34):
            p.line([(x, y - 46 * s), (x + dx * s, y - 8 * s)], BIN_BANANA, 15 * s)
        p.ell(x, y - 52 * s, 9 * s, 11 * s, (150, 110, 60), w=3)
    elif kind == "juice":
        p.line([(x + 8 * s, y - 60 * s), (x + 20 * s, y - 86 * s)], INK, 8 * s)
        p.rect(x - 24 * s, y - 64 * s, x + 24 * s, y, BIN_JUICE, r=8 * s)
        p.ell(x, y - 30 * s, 14 * s, 14 * s, BIN_BANANA, w=3)
    else:
        for dx, dy, r in ((-18, -22, 21), (18, -23, 22), (2, -48, 18), (0, -28, 29)):
            p.ell(x + dx * s, y + dy * s, r * s, r * 0.9 * s, BIN_PAPER, w=3)


def litter_bin(p, x, y, s=1.0, t=0.0, items=(), via=(640, 500)):
    """Bin standing on y, centred on x (~190 px tall at s=1). items: (paper|banana|juice, floor_x, go_s or None);
    each floats from the floor to `via`, then arcs into the bin."""
    p.poly([(x - 66 * s, y), (x + 66 * s, y), (x + 84 * s, y - 165 * s), (x - 84 * s, y - 165 * s)], BIN_GREEN)
    p.line([(x - 84 * s, y - 165 * s), (x - 66 * s, y), (x + 66 * s, y), (x + 84 * s, y - 165 * s)], INK, 4)
    p.ell(x, y - 170 * s, 94 * s, 22 * s, BIN_RIM)
    p.ell(x, y - 172 * s, 72 * s, 12 * s, BIN_HOLE, w=3)
    for side in (-1, 1):
        if (t % 3.3) < 0.13:
            p.arc(x + side * 28 * s, y - 104 * s, 9 * s, 7 * s, 200, 340, INK, 4)
        else:
            p.ell(x + side * 28 * s, y - 104 * s, 9 * s, 13 * s, INK, ol=None)
            p.ell(x + side * 28 * s + 3 * s, y - 109 * s, 3 * s, 4 * s, (255, 255, 255), ol=None)
        p.ell(x + side * 50 * s, y - 76 * s, 12 * s, 8 * s, PINK, ol=None)
    p.arc(x, y - 80 * s, 24 * s, 20 * s, 20, 160, INK, 4)
    for kind, fx, go in items:
        px, py, k_s = fx, y, 1.0
        if go is not None and t > go:
            u = t - go
            if u < 1.3:
                k = min(1.0, u / 0.8)
                px, py = fx + (via[0] - fx) * k, y + (via[1] - y) * k
            else:
                k = (u - 1.3) / 0.9
                if k >= 1.0:
                    continue
                px = via[0] + (x - via[0]) * k
                py = via[1] + (y - 150 * s - via[1]) * k - 180 * math.sin(math.pi * k)
                k_s = 1.0 - 0.35 * k
        _litter(p, kind, px, py, s * k_s)
