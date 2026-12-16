"""Bibi the Bunny: host of the kids-cartoon channel. Do not restyle: change poses through parameters only.

bibi(p, x, y, s, t, eyes=open|happy|closed, mouth=smile|open|tongue|oh|grin, ears=wiggle amount,
     arms={"left":(x,y), "right":(x,y), "front":bool})  -> x,y is the head centre; s=1 is ~600px tall incl. ears.
"""
import math
from engine.kit import *

def arm(p, sx, sy, hx, hy, s):
    p.line([(sx, sy), (hx, hy)], INK, 30 * s)
    p.line([(sx, sy), (hx, hy)], PJ, 22 * s)
    p.ell(hx, hy, 17 * s, 17 * s, FUR, w=3.5)


def bibi(p, x, y, s=1.0, t=0.0, eyes="open", mouth="smile", ears=0.0, arms=None, body=True, blush=True):
    """x,y = head centre. arms: dict left/right -> (hx,hy) hand positions (absolute)."""
    u = s
    wig = math.sin(t * 3) * 3 * ears
    # ears
    for side in (-1, 1):
        ex, ey = x + side * 48 * u, y - 140 * u
        ang = side * (10 + wig)
        p.rell(ex, ey, 32 * u, 84 * u, ang, FUR)
        p.rell(ex + side * 1 * u, ey + 8 * u, 15 * u, 60 * u, ang, PINK, ol=None)
    # body (pajamas)
    if body:
        for side in (-1, 1):
            p.ell(x + side * 45 * u, y + 278 * u, 42 * u, 22 * u, FUR)
        p.ell(x, y + 172 * u, 96 * u, 110 * u, PJ)
        for dx, dy in [(-40, 130), (35, 120), (-10, 175), (45, 200), (-50, 215), (10, 245)]:
            p.ell(x + dx * u, y + dy * u, 7 * u, 7 * u, PJ_DOT, ol=None)
    arms = arms or {}
    lh = arms.get("left", (x - 112 * u, y + 205 * u)); rh = arms.get("right", (x + 112 * u, y + 205 * u))
    if body and not arms.get("front"):
        arm(p, x - 70 * u, y + 115 * u, *lh, u); arm(p, x + 70 * u, y + 115 * u, *rh, u)
    # head
    p.ell(x, y, 116 * u, 104 * u, FUR)
    p.ell(x, y + 52 * u, 60 * u, 34 * u, FUR_SH, ol=None)  # muzzle shade
    if blush:
        for side in (-1, 1):
            p.ell(x + side * 74 * u, y + 30 * u, 19 * u, 12 * u, PINK, ol=None)
    # eyes
    for side in (-1, 1):
        ex, ey = x + side * 42 * u, y - 14 * u
        if eyes == "open":
            p.ell(ex, ey, 15 * u, 20 * u, INK, ol=None)
            p.ell(ex + 5 * u, ey - 7 * u, 5.5 * u, 6.5 * u, (255, 255, 255), ol=None)
        elif eyes == "happy":
            p.arc(ex, ey + 6 * u, 15 * u, 13 * u, 200, 340, INK, 5 * u)
        else:  # closed / sleepy
            p.arc(ex, ey - 6 * u, 15 * u, 11 * u, 20, 160, INK, 5 * u)
    # nose
    p.ell(x, y + 22 * u, 11 * u, 8 * u, PINK, w=3)
    my = y + 38 * u
    if mouth == "smile":
        p.arc(x - 13 * u, my, 13 * u, 11 * u, 10, 170, INK, 4 * u)
        p.arc(x + 13 * u, my, 13 * u, 11 * u, 10, 170, INK, 4 * u)
        p.rect(x - 12 * u, my + 9 * u, x - 1 * u, my + 27 * u, TOOTH, r=4 * u, w=3)
        p.rect(x + 1 * u, my + 9 * u, x + 12 * u, my + 27 * u, TOOTH, r=4 * u, w=3)
    elif mouth in ("open", "tongue", "oh"):
        rx, ry = (36, 34) if mouth != "oh" else (18, 18)
        p.ell(x, my + 22 * u, rx * u, ry * u, MOUTH, w=4)
        if mouth == "tongue":
            p.ell(x, my + 52 * u, 24 * u, 28 * u, TONGUE, w=3.5)
            p.line([(x, my + 38 * u), (x, my + 58 * u)], (220, 80, 110), 3 * u)
        if mouth != "oh":
            for i in range(-2, 3):  # top row of teeth
                tw = 12 if abs(i) < 1 else 11
                p.rect(x + (i * 13 - tw / 2) * u, my - 8 * u, x + (i * 13 + tw / 2) * u, my + (12 if i == 0 else 8) * u, TOOTH, r=3 * u, w=2.5)
    elif mouth == "grin":
        p.d.chord([(x - 52 * u) * SS, (my - 30 * u) * SS, (x + 52 * u) * SS, (my + 40 * u) * SS], 0, 180,
                  fill=MOUTH, outline=INK, width=int(4 * SS))
        p.d.chord([(x - 46 * u) * SS, (my - 4 * u) * SS, (x + 46 * u) * SS, (my + 22 * u) * SS], 0, 180,
                  fill=TOOTH, outline=None)
        for i in range(-3, 4):
            p.line([(x + i * 13 * u, my + 5 * u), (x + i * 12 * u, my + 14 * u)], (200, 200, 220), 2 * u)
    if body and arms.get("front"):
        arm(p, x - 70 * u, y + 115 * u, *lh, u); arm(p, x + 70 * u, y + 115 * u, *rh, u)


