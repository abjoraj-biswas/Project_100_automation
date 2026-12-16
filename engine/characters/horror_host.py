"""Sam: host of the horror channel (2D backup of assets/blender/horror_host.blend). Friendly, never scary.
Do not restyle: change poses through parameters only.

horror_host(p, x, y, s, t, eyes=open|closed|wide, mouth=smile|flat|oh, arms={"left":(x,y), "right":(x,y), "front":bool},
            torch=True, look=(dx,dy) pupil offset -1..1)
-> x,y is the head centre; s=1 is ~410 px tall (hair top ~y-78, feet ~y+330).
Look: young person, short dark-brown hair with a fringe, dark-teal hoodie with white strings and a front pocket,
blue jeans, dark trainers with white soles, a small grey torch in the right hand (its lit lens glows).
"""
import math
from engine.kit import *

SKIN = (222, 170, 136); SKIN_SH = (196, 142, 112); HAIR = (46, 34, 30); HOODIE = (34, 104, 112); HOODIE_DK = (24, 78, 86)
JEANS = (62, 78, 110); JEANS_DK = (50, 62, 90); SHOE = (40, 40, 48); SOLE = (226, 226, 230); TORCH = (84, 88, 98)
LENS = (255, 244, 200); OUT = (16, 18, 28)


def _arm(p, sx, sy, hx, hy, s):
    p.line([(sx, sy), (hx, hy)], OUT, 34 * s)
    p.line([(sx, sy), (hx, hy)], HOODIE, 26 * s)
    a = math.atan2(hy - sy, hx - sx)
    cx, cy = hx - 14 * s * math.cos(a), hy - 14 * s * math.sin(a)
    p.ell(cx, cy, 15 * s, 15 * s, HOODIE_DK, ol=OUT, w=3)                 # cuff
    p.ell(hx, hy, 14 * s, 14 * s, SKIN, ol=OUT, w=3)


def _torch(p, hx, hy, ang, s):
    """Torch held in the hand at (hx,hy), pointing along ang (radians, 0 = right)."""
    c, si = math.cos(ang), math.sin(ang)
    tail, head = (hx - 18 * s * c, hy - 18 * s * si), (hx + 40 * s * c, hy + 40 * s * si)
    p.line([tail, head], OUT, 20 * s); p.line([tail, head], TORCH, 14 * s)
    p.ell(head[0], head[1], 12 * s, 12 * s, TORCH, ol=OUT, w=3)
    p.ell(head[0] + 4 * s * c, head[1] + 4 * s * si, 8 * s, 8 * s, LENS, ol=None)


def horror_host(p, x, y, s=1.0, t=0.0, eyes="open", mouth="smile", arms=None, torch=True, look=(0, 0), **_):
    u = s
    breathe = 2 * u * math.sin(2 * math.pi * 0.25 * t)
    sh_y = y + 108 * u                                                     # shoulders
    hip_y = y + 205 * u
    # legs + shoes
    for side in (-1, 1):
        lx = x + side * 28 * u
        p.rect(lx - 22 * u, hip_y - 10 * u, lx + 22 * u, y + 305 * u, JEANS, r=10 * u, ol=OUT, w=3)
        p.line([(lx + side * 6 * u, hip_y + 10 * u), (lx + side * 6 * u, y + 300 * u)], JEANS_DK, 3 * u)
        p.rect(lx - 26 * u + side * 6 * u, y + 298 * u, lx + 30 * u + side * 6 * u, y + 324 * u, SHOE, r=10 * u, ol=OUT, w=3)
        p.rect(lx - 26 * u + side * 6 * u, y + 318 * u, lx + 30 * u + side * 6 * u, y + 330 * u, SOLE, r=5 * u, ol=OUT, w=2)
    a = arms or {}
    rest = {"left": (x - 72 * u, y + 250 * u), "right": (x + 72 * u, y + 250 * u)}
    hands = {k: a.get(k, rest[k]) for k in ("left", "right")}
    front = a.get("front", False)
    if not front:
        for k, side in (("left", -1), ("right", 1)):
            _arm(p, x + side * 58 * u, sh_y + 6 * u, hands[k][0], hands[k][1], u)
    # hoodie body
    p.rect(x - 72 * u, sh_y - 20 * u + breathe, x + 72 * u, hip_y + 8 * u, HOODIE, r=40 * u, ol=OUT, w=3.5)
    p.rect(x - 70 * u, hip_y - 14 * u, x + 70 * u, hip_y + 10 * u, HOODIE_DK, r=10 * u, ol=OUT, w=3)   # waistband
    p.rect(x - 44 * u, y + 150 * u, x + 44 * u, y + 186 * u, HOODIE_DK, r=12 * u, ol=OUT, w=3)          # pocket
    p.ell(x, sh_y - 10 * u, 52 * u, 22 * u, HOODIE_DK, ol=OUT, w=3)                                     # hood behind neck
    for side in (-1, 1):
        p.line([(x + side * 14 * u, sh_y), (x + side * 16 * u, sh_y + 46 * u)], (236, 236, 240), 4 * u)
    if front:
        for k, side in (("left", -1), ("right", 1)):
            _arm(p, x + side * 58 * u, sh_y + 6 * u, hands[k][0], hands[k][1], u)
    if torch:
        hx, hy = hands["right"]
        ang = math.atan2(hy - (sh_y + 6 * u), hx - (x + 58 * u))
        _torch(p, hx, hy, ang, u)
    # head
    p.rect(x - 16 * u, y + 52 * u, x + 16 * u, y + 92 * u, SKIN_SH, r=6 * u, ol=OUT, w=3)                # neck
    for side in (-1, 1):
        p.ell(x + side * 60 * u, y + 6 * u, 11 * u, 17 * u, SKIN_SH, ol=OUT, w=3)                       # ears
    p.ell(x, y, 60 * u, 68 * u, SKIN, ol=OUT, w=3.5)
    p.poly([(x - 63 * u, y - 4 * u), (x - 60 * u, y - 48 * u), (x - 20 * u, y - 80 * u), (x + 34 * u, y - 76 * u),
            (x + 62 * u, y - 40 * u), (x + 63 * u, y - 4 * u), (x + 44 * u, y - 34 * u), (x - 6 * u, y - 28 * u),
            (x - 40 * u, y - 36 * u)], HAIR, ol=OUT, w=3)                                               # hair + fringe
    blink = (t % 3.6) > 3.6 - 0.13
    for side in (-1, 1):
        ex, ey = x + side * 22 * u, y + 6 * u
        p.line([(ex - 12 * u, ey - 22 * u), (ex + 12 * u, ey - 24 * u)], HAIR, 5 * u)                    # brows
        if eyes == "closed" or blink:
            p.arc(ex, ey, 9 * u, 5 * u, 0, 180, OUT, 3 * u)
        else:
            r = 11 * u if eyes == "wide" else 9 * u
            p.ell(ex, ey, r * 0.8, r, (255, 255, 255), ol=OUT, w=2)
            p.ell(ex + look[0] * 3 * u, ey + look[1] * 3 * u, r * 0.5, r * 0.6, OUT, ol=None)
            p.ell(ex + look[0] * 3 * u + 2 * u, ey + look[1] * 3 * u - 3 * u, 2.5 * u, 2.5 * u, (255, 255, 255), ol=None)
    p.ell(x, y + 22 * u, 6 * u, 7 * u, SKIN_SH, ol=None)                                                 # nose
    if mouth == "oh":
        p.ell(x, y + 44 * u, 8 * u, 10 * u, (110, 50, 60), ol=OUT, w=2)
    elif mouth == "flat":
        p.line([(x - 12 * u, y + 44 * u), (x + 12 * u, y + 44 * u)], OUT, 3 * u)
    else:
        p.arc(x, y + 34 * u, 16 * u, 12 * u, 20, 160, OUT, 3 * u)
    return {"right_hand": hands["right"], "left_hand": hands["left"]}
