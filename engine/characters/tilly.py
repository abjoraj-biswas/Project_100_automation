"""Tilly the Explorer Turtle: host of the animal-nature-facts channel. Do not restyle: change poses through parameters only.

tilly(p, x, y, s, t, eyes=open|happy|closed|wink, mouth=smile|open|oh|grin, arms={"left":(x,y), "right":(x,y), "front":bool},
      look=(dx,dy) pupil offset -1..1, hop=pixels lifted, binoculars="chest"|"eyes"|None, hat=True)
-> x,y is the head centre; s=1 is ~430px tall (hat top ~y-150, feet ~y+280).
Look: small green turtle standing upright, rounded teal shell with a lighter hexagon pattern peeking out
around the body, cream belly plates, big friendly eyes, beige safari hat with a brown band,
little dark-teal binoculars on a strap around the neck.
"""
import math
from engine.kit import *

SKIN = (150, 210, 120); SKIN_SH = (120, 186, 98); SKIN_LT = (186, 230, 156)
SHELL = (70, 180, 175); SHELL_LT = (130, 214, 204); SHELL_DK = (50, 150, 148)
BELLY = (255, 238, 186); BELLY_SH = (236, 214, 156)
HAT = (232, 210, 160); HAT_SH = (210, 184, 128); BAND = (150, 104, 70)
BINO = (60, 110, 120); BINO_LT = (150, 210, 230); STRAP = (150, 104, 70); CHEEK_T = (255, 170, 150)


def hexagon(p, cx, cy, r, fill, ol=SHELL_DK, w=3):
    pts = [(cx + r * math.cos(math.radians(30 + 60 * k)), cy + r * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
    p.poly(pts, fill, ol=ol, w=w)


def limb(p, sx, sy, hx, hy, s):
    """Stubby turtle arm from shoulder (sx,sy) to the round hand at (hx,hy)."""
    p.line([(sx, sy), (hx, hy)], INK, 36 * s)
    p.line([(sx, sy), (hx, hy)], SKIN, 28 * s)
    p.ell(hx, hy, 19 * s, 19 * s, SKIN, w=3.5)
    a = math.atan2(hy - sy, hx - sx)
    for k in (-0.6, 0, 0.6):  # three tiny claws as dots
        p.ell(hx + 14 * s * math.cos(a + k), hy + 14 * s * math.sin(a + k), 3 * s, 3 * s, SKIN_SH, ol=None)


def binos(p, cx, cy, s, ang=0):
    """Little binoculars centred at (cx,cy)."""
    for side in (-1, 1):
        bx = cx + side * 17 * s
        p.rect(bx - 13 * s, cy - 18 * s, bx + 13 * s, cy + 18 * s, BINO, r=8 * s, w=3.5)
        p.ell(bx, cy + 15 * s, 10 * s, 6 * s, BINO_LT, w=2.5)
    p.rect(cx - 6 * s, cy - 8 * s, cx + 6 * s, cy + 6 * s, BINO, r=3 * s, w=3)


def safari_hat(p, x, y, s, tilt=-6):
    a = math.radians(tilt)
    cx, cy = x + 4 * s, y - 78 * s
    rot = lambda px, py: (cx + px * math.cos(a) - py * math.sin(a), cy + px * math.sin(a) + py * math.cos(a))
    brim = [rot(118 * s * math.cos(math.radians(k)), 24 * s * math.sin(math.radians(k))) for k in range(0, 360, 10)]
    p.poly(brim, HAT_SH, w=4)
    dome = [rot(78 * s * math.cos(math.radians(k)), -66 * s * math.sin(math.radians(k))) for k in range(0, 181, 10)]
    p.poly(dome, HAT, w=4)
    band = [rot(-78 * s, -2 * s), rot(78 * s, -2 * s), rot(76 * s, -18 * s), rot(-76 * s, -18 * s)]
    p.poly(band, BAND, w=3.5)
    bx, by = rot(0, -66 * s)
    p.ell(bx, by, 9 * s, 7 * s, HAT_SH, w=3)


def tilly(p, x, y, s=1.0, t=0.0, eyes="open", mouth="smile", arms=None, look=(0, 0), hop=0.0,
          binoculars="chest", hat=True):
    u = s
    gy = y
    y = y - hop
    arms = arms or {}
    lh = arms.get("left", (x - 128 * u, y + 200 * u)); rh = arms.get("right", (x + 128 * u, y + 200 * u))
    shL, shR = (x - 82 * u, y + 120 * u), (x + 82 * u, y + 120 * u)
    # shell (behind the body): rounded teal dome with a hexagon rim pattern
    p.ell(x, y + 168 * u, 128 * u, 120 * u, SHELL, w=4)
    for k in range(14):
        a = math.radians(-200 + k * (220 / 13))
        hx, hy = x + 108 * u * math.cos(a), y + 168 * u + 100 * u * math.sin(a)
        hexagon(p, hx, hy, 17 * u, SHELL_LT, w=2.5)
    # legs and feet
    for side in (-1, 1):
        fx = x + side * 52 * u; fy = gy + 268 * u - hop * 0.9
        p.rect(fx - 22 * u, fy - 50 * u, fx + 22 * u, fy, SKIN, r=14 * u, w=4)
        p.ell(fx + side * 6 * u, fy, 32 * u, 14 * u, SKIN, w=4)
    if not arms.get("front"):
        limb(p, *shL, *lh, u); limb(p, *shR, *rh, u)
    # belly plates
    p.ell(x, y + 172 * u, 88 * u, 96 * u, BELLY, w=4)
    p.line([(x - 76 * u, y + 140 * u), (x + 76 * u, y + 140 * u)], BELLY_SH, 4 * u)
    p.line([(x - 84 * u, y + 196 * u), (x + 84 * u, y + 196 * u)], BELLY_SH, 4 * u)
    p.line([(x, y + 82 * u), (x, y + 262 * u)], BELLY_SH, 4 * u)
    # neck
    p.rect(x - 34 * u, y + 60 * u, x + 34 * u, y + 104 * u, SKIN, r=14 * u, w=4)
    # head
    p.ell(x, y, 98 * u, 88 * u, SKIN)
    p.ell(x - 40 * u, y - 44 * u, 16 * u, 10 * u, SKIN_LT, ol=None)
    # binocular strap + binoculars
    if binoculars == "chest":
        p.arc(x, y + 86 * u, 50 * u, 46 * u, 10, 170, STRAP, 5 * u)
        binos(p, x, y + 142 * u, u)
    # cheeks
    for side in (-1, 1):
        p.ell(x + side * 64 * u, y + 30 * u, 16 * u, 10 * u, CHEEK_T, ol=None)
    # eyes
    lx, ly = look
    if binoculars != "eyes":
        for side in (-1, 1):
            ex, ey = x + side * 36 * u, y - 4 * u
            e = eyes
            if eyes == "wink":
                e = "open" if side == -1 else "happy"
            if e == "open":
                p.ell(ex, ey, 22 * u, 25 * u, (255, 255, 255), w=3.5)
                px, py = ex + lx * 6 * u, ey + 3 * u + ly * 6 * u
                p.ell(px, py, 14 * u, 17 * u, INK, ol=None)
                p.ell(px + 5 * u, py - 7 * u, 5.5 * u, 6.5 * u, (255, 255, 255), ol=None)
            elif e == "happy":
                p.arc(ex, ey + 6 * u, 16 * u, 14 * u, 200, 340, INK, 5 * u)
            else:
                p.arc(ex, ey - 2 * u, 16 * u, 11 * u, 20, 160, INK, 5 * u)
    # nostrils
    p.ell(x - 8 * u, y + 18 * u, 3 * u, 2.5 * u, SKIN_SH, ol=None); p.ell(x + 8 * u, y + 18 * u, 3 * u, 2.5 * u, SKIN_SH, ol=None)
    my = y + 36 * u
    if mouth == "smile":
        p.arc(x, my - 6 * u, 30 * u, 18 * u, 20, 160, INK, 4.5 * u)
    elif mouth == "grin":
        p.d.chord([(x - 40 * u) * SS, (my - 22 * u) * SS, (x + 40 * u) * SS, (my + 26 * u) * SS], 0, 180,
                  fill=(170, 70, 80), outline=INK, width=int(4 * SS))
        p.ell(x, my + 16 * u, 16 * u, 6 * u, (255, 130, 150), ol=None)
    else:
        rx, ry = (24, 20) if mouth == "open" else (12, 12)
        p.ell(x, my + 4 * u, rx * u, ry * u, (170, 70, 80), w=4)
        if mouth == "open":
            p.ell(x, my + 14 * u, 12 * u, 6 * u, (255, 130, 150), ol=None)
    if hat:
        safari_hat(p, x, y, u)
    if binoculars == "eyes":  # looking through the binoculars
        p.arc(x, y + 50 * u, 54 * u, 40 * u, 10, 170, STRAP, 5 * u)
        binos(p, x, y - 4 * u, 1.7 * u)
    if arms.get("front"):
        limb(p, *shL, *lh, u); limb(p, *shR, *rh, u)


def waddle(t, h=6):
    """Gentle bob for walking/idle."""
    return h * abs(math.sin(t * 2.6))
