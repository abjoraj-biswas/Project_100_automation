"""Professor Hoot: host of the kids-education channel. Do not restyle: change poses through parameters only.

hoot(p, x, y, s, t, eyes=open|happy|closed, mouth=smile|open, arms={"left":(x,y), "right":(x,y), "front":bool},
     look=(dx,dy) pupil offset -1..1)  -> x,y is the head centre; s=1 is ~420px tall incl. tufts and feet.
Look: round soft-brown owl, cream tummy, big round glasses, small orange beak, tiny green bow tie,
stubby wings used like hands, orange feet.
"""
import math
from engine.kit import *

OWL = (184, 138, 102); OWL_SH = (160, 116, 84); OWL_LT = (214, 176, 140); CREAM = (255, 242, 216)
BEAK = (255, 166, 64); BEAK_SH = (232, 128, 40); BOW = (104, 196, 112); BOW_SH = (76, 160, 88)
LENS = (240, 250, 255); FRAME = (96, 72, 110); OWL_MOUTH = (150, 50, 80); CHEEK = (255, 176, 170)


def wing(p, sx, sy, hx, hy, s):
    """Stubby wing from the shoulder (sx,sy) to the wing tip / 'hand' at (hx,hy)."""
    ang = math.degrees(math.atan2(hy - sy, hx - sx))
    mx, my = (sx + hx) / 2, (sy + hy) / 2
    ln = math.hypot(hx - sx, hy - sy)
    p.rell(mx, my, ln / 2 + 22 * s, 30 * s, ang, OWL_SH)
    p.ell(hx, hy, 24 * s, 24 * s, OWL_SH)
    for k in (-1, 0, 1):  # little feather tips
        a = math.radians(ang + k * 35)
        p.ell(hx + 18 * s * math.cos(a), hy + 18 * s * math.sin(a), 9 * s, 9 * s, OWL_LT, ol=None)


def hoot(p, x, y, s=1.0, t=0.0, eyes="open", mouth="smile", arms=None, look=(0, 0), bob=True):
    u = s
    y = y + (3 * math.sin(t * 2.2) * u if bob else 0)
    arms = arms or {}
    lh = arms.get("left", (x - 128 * u, y + 200 * u)); rh = arms.get("right", (x + 128 * u, y + 200 * u))
    shL, shR = (x - 92 * u, y + 125 * u), (x + 92 * u, y + 125 * u)
    # feet
    for side in (-1, 1):
        fx, fy = x + side * 46 * u, y + 272 * u
        for k in (-1, 0, 1):
            p.ell(fx + k * 14 * u, fy, 10 * u, 14 * u, BEAK, w=3)
    # body
    p.ell(x, y + 170 * u, 116 * u, 112 * u, OWL)
    p.ell(x, y + 182 * u, 78 * u, 86 * u, CREAM, ol=None)
    for r, yy in enumerate((140, 180, 220)):  # scalloped tummy feathers
        for k in range(-2 + (r % 2), 3, 2) if r % 2 == 0 else (-1, 1):
            p.arc(x + k * 22 * u, (y + yy * u), 13 * u, 9 * u, 20, 160, OWL_LT, 3.5 * u)
    if not arms.get("front"):
        wing(p, *shL, *lh, u); wing(p, *shR, *rh, u)
    # ear tufts
    for side in (-1, 1):
        p.poly([(x + side * 62 * u, y - 70 * u), (x + side * 104 * u, y - 128 * u), (x + side * 100 * u, y - 52 * u)], OWL_SH)
    # head
    p.ell(x, y, 118 * u, 100 * u, OWL)
    p.ell(x, y + 6 * u, 100 * u, 80 * u, OWL_LT, ol=None)  # facial disc
    for side in (-1, 1):
        p.ell(x + side * 78 * u, y + 44 * u, 16 * u, 10 * u, CHEEK, ol=None)
    # eyes behind big round glasses
    for side in (-1, 1):
        ex, ey = x + side * 44 * u, y - 6 * u
        p.ell(ex, ey, 40 * u, 40 * u, LENS, ol=FRAME, w=7 * u)
        if eyes == "open":
            px, py = ex + look[0] * 8 * u, ey + look[1] * 8 * u
            p.ell(px, py, 19 * u, 21 * u, INK, ol=None)
            p.ell(px + 7 * u, py - 8 * u, 7 * u, 7 * u, (255, 255, 255), ol=None)
        elif eyes == "happy":
            p.arc(ex, ey + 8 * u, 18 * u, 15 * u, 200, 340, INK, 5.5 * u)
        else:
            p.arc(ex, ey - 6 * u, 18 * u, 12 * u, 20, 160, INK, 5.5 * u)
    p.line([(x - 6 * u, y - 10 * u), (x + 6 * u, y - 10 * u)], FRAME, 6 * u)  # bridge
    # beak
    by = y + 36 * u
    if mouth == "open":
        p.poly([(x - 15 * u, by - 6 * u), (x + 15 * u, by - 6 * u), (x, by + 8 * u)], BEAK, w=3)
        p.ell(x, by + 18 * u, 12 * u, 9 * u, OWL_MOUTH, w=3)
        p.poly([(x - 11 * u, by + 26 * u), (x + 11 * u, by + 26 * u), (x, by + 36 * u)], BEAK_SH, w=3)
    else:
        p.poly([(x - 15 * u, by - 6 * u), (x + 15 * u, by - 6 * u), (x, by + 22 * u)], BEAK, w=3)
        p.arc(x - 26 * u, by + 14 * u, 12 * u, 9 * u, 20, 120, INK, 3.5 * u)
        p.arc(x + 26 * u, by + 14 * u, 12 * u, 9 * u, 60, 160, INK, 3.5 * u)
    # tiny green bow tie under the chin
    ty = y + 98 * u
    p.poly([(x, ty), (x - 30 * u, ty - 16 * u), (x - 30 * u, ty + 16 * u)], BOW, w=3)
    p.poly([(x, ty), (x + 30 * u, ty - 16 * u), (x + 30 * u, ty + 16 * u)], BOW, w=3)
    p.ell(x, ty, 9 * u, 9 * u, BOW_SH, w=3)
    if arms.get("front"):
        wing(p, *shL, *lh, u); wing(p, *shR, *rh, u)
