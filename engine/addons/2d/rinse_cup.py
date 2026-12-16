"""2D twin of engine/addons/3d/rinse_cup.py: stool, basin and cup; foam goes into the basin, then the cup comes up."""
import math
from engine.kit import *

WOODEN = (222, 176, 120); BASIN = (130, 190, 240); RINSE_WATER = (190, 232, 255); RINSE_CUP = (255, 168, 80)


def rinse_cup(p, x, y, s=1.0, t=0.0, mouth=(640, 340), spit=0.5, sip=2.6):
    """Stool with basin and cup standing on y, centred on x (~220 px wide at s=1). mouth = the host's mouth point."""
    mx, my = mouth
    for dx in (-70, 70):
        p.rect(x + (dx - 9) * s, y - 90 * s, x + (dx + 9) * s, y, WOODEN, r=6 * s)
    p.rect(x - 105 * s, y - 110 * s, x + 105 * s, y - 86 * s, WOODEN, r=10 * s)
    bx = x + 30 * s
    p.poly([(bx - 62 * s, y - 158 * s), (bx + 62 * s, y - 158 * s), (bx + 44 * s, y - 110 * s), (bx - 44 * s, y - 110 * s)], BASIN)
    p.ell(bx, y - 158 * s, 62 * s, 13 * s, RINSE_WATER, w=4)
    for i in range(7):
        k = (t - spit - i * 0.2) / 0.8
        if 0.0 < k < 1.0:
            fx = mx + (bx - mx) * k
            fy = my + (y - 160 * s - my) * k - 70 * s * math.sin(math.pi * k)
            p.ell(fx, fy, (11 + 3 * (i % 3)) * s, (11 + 3 * (i % 3)) * s, (255, 255, 255), w=3)

    def ease(k):
        k = max(0.0, min(1.0, k))
        return k * k * (3 - 2 * k)

    up = ease((t - sip) / 0.6) - ease((t - sip - 1.8) / 0.6)
    cx = x - 72 * s + (mx - 70 * s - (x - 72 * s)) * up
    cy = y - 110 * s + (my + 45 * s - (y - 110 * s)) * up
    p.poly([(cx - 30 * s, cy - 62 * s), (cx + 30 * s, cy - 62 * s), (cx + 22 * s, cy), (cx - 22 * s, cy)], RINSE_CUP)
    p.ell(cx, cy - 62 * s, 30 * s, 7 * s, RINSE_WATER, w=3)
    if t > sip + 0.4:
        for i in range(8):
            a = t * 4.0 + i * math.pi / 4
            p.ell(mx + 95 * s * math.cos(a), my + 40 * s * math.sin(a), 9 * s, 9 * s, RINSE_WATER, w=3)
