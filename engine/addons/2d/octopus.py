"""Opal the octopus (2D). x, y = bottom centre (arm tips rest on y), ~250 px tall at s=1."""
import math
from engine.kit import *

OCTO_COLS = {"orange": (255, 168, 128), "sand": (238, 214, 156), "green": (150, 210, 160), "pink": (250, 170, 200)}
OCTO_SH = {"orange": (240, 140, 104), "sand": (214, 188, 128), "green": (120, 184, 134), "pink": (232, 140, 176)}


def _pulse(t, t0, d=0.6):
    k = (t - t0) / d
    return math.sin(math.pi * k) if 0 < k < 1 else 0.0


def octopus(p, x, y, s=1.0, t=0.0, color="orange", wave=False, hearts=0, heart_col="pink",
            count_from=None, step=0.7, squash=0.0, eyes="open", dance=False):
    """Octopus with 8 arms. color orange|sand|green|pink. wave: two arms wave. hearts 0..3: that many hearts above
    (heart_col pink|blue). count_from: seconds when arms lift one by one (every `step` s). squash 0..1 flattens."""
    body, sh = OCTO_COLS.get(color, OCTO_COLS["orange"]), OCTO_SH.get(color, OCTO_SH["orange"])
    kx, ky = 1.0 - 0.45 * squash, 1.0 - 0.0 * squash
    X = lambda dx: x + dx * s * kx
    Y = lambda dy: y + dy * s * ky
    bob = 3 * math.sin(t * 2.2)
    # arms first (behind the head)
    for k in range(8):
        f = (k - 3.5) / 3.5                       # -1 .. 1 across the front
        lift = 14 + 8 * math.sin(t * 2.0 + k)
        if wave and k >= 6:
            lift += 40 + 30 * math.sin(t * 6 + k)
        if dance:
            lift += 20 * math.sin(t * 4 + k * 0.8)
        if count_from is not None:
            lift += 70 * _pulse(t, count_from + k * step)
        bx, by = f * 40, -95
        tipx = f * 112 + f * lift * 0.25
        tipy = -6 - lift * 1.1
        pts = []
        for i in range(9):
            u = i / 8
            ax = bx + (tipx - bx) * u + 10 * math.sin(u * 5 + k + t * 1.5) * u
            ay = by + (tipy - by) * (u ** 0.7) - 14 * math.sin(math.pi * u)
            pts.append((X(ax), Y(ay)))
        wd = 26 * s
        p.line(pts, INK, wd + 8)
        p.line(pts, body, wd)
        ex, ey = pts[-1]
        p.ell(ex, ey, wd * 0.5, wd * 0.5, body, w=4)
        p.ell(pts[-3][0], pts[-3][1] + 3 * s, 4 * s, 3 * s, sh, ol=None)
    # head / mantle
    hx, hy = X(0), Y(-150) + bob
    p.ell(hx, hy, 82 * s * kx, 92 * s, body, w=4)
    p.ell(hx - 30 * s * kx, hy - 40 * s, 22 * s * kx, 14 * s, (255, 255, 255), ol=None)
    for dx in (-40, 0, 40):
        p.ell(hx + dx * s * kx, hy - 62 * s, 8 * s * kx, 6 * s, sh, ol=None)
    for sd in (-1, 1):
        ex = hx + sd * 30 * s * kx
        ey = hy + 6 * s
        if eyes == "closed" or (t % 3.3) < 0.13:
            p.arc(ex, ey, 14 * s, 10 * s, 200, 340, INK, 4)
        else:
            p.ell(ex, ey, 17 * s, 20 * s, (255, 255, 255), w=3)
            p.ell(ex + 2 * s, ey + 3 * s, 9 * s, 12 * s, INK, ol=None)
            p.ell(ex + 5 * s, ey - 2 * s, 3.5 * s, 4 * s, (255, 255, 255), ol=None)
        p.ell(hx + sd * 54 * s * kx, hy + 34 * s, 10 * s, 6 * s, PINK, ol=None)
    p.arc(hx, hy + 28 * s, 18 * s * kx, 12 * s, 20, 160, INK, 4)
    # hearts above
    for i in range(min(3, int(hearts))):
        beat = 1 + 0.12 * max(0.0, math.sin(2 * math.pi * 1.2 * t))
        col = (120, 190, 255) if heart_col == "blue" else (255, 120, 160)
        heart(p, hx + (i - 1) * 70 * s, hy - 135 * s - 6 * math.sin(t * 2 + i), 26 * s * beat, col)
