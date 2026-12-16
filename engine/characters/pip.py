"""Pip the Duckling: host of the nursery-rhymes-songs channel. Do not restyle: change poses through parameters only.

pip(p, x, y, s, t, eyes=open|happy|closed|wink, mouth=smile|open|oh, arms={"left":(x,y), "right":(x,y), "front":bool},
    look=(dx,dy) pupil offset -1..1, hop=pixels lifted off the ground)  -> x,y is the head centre;
s=1 is ~400px tall incl. cap and feet (cap top ~y-145, feet ~y+275).
Look: small round bright-yellow duckling, orange beak and feet, big black eyes with white shine,
a little red sailor cap (red dome, white band, red pompom), stubby wings used like hands.
"""
import math
from engine.kit import *

DUCK = (255, 218, 64); DUCK_SH = (246, 192, 40); DUCK_LT = (255, 236, 130)
BILL = (255, 150, 50); BILL_SH = (232, 118, 30); CAP = (226, 64, 70); CAP_SH = (196, 44, 56)
BAND = (255, 255, 255); CHEEK_P = (255, 170, 140); BILL_MOUTH = (170, 60, 70)


def wing(p, sx, sy, hx, hy, s):
    """Stubby wing from the shoulder (sx,sy) to the wing tip / 'hand' at (hx,hy)."""
    ang = math.degrees(math.atan2(hy - sy, hx - sx))
    ln = math.hypot(hx - sx, hy - sy)
    p.rell((sx + hx) / 2, (sy + hy) / 2, ln / 2 + 22 * s, 34 * s, ang, DUCK_SH)
    a = math.radians(ang)
    for k in (-1, 0, 1):  # three soft feather tips
        b = math.radians(ang + k * 38)
        p.ell(hx + 10 * s * math.cos(b), hy + 10 * s * math.sin(b), 15 * s, 15 * s, DUCK_SH, w=3.5)
    p.ell(hx - 8 * s * math.cos(a), hy - 8 * s * math.sin(a), 18 * s, 18 * s, DUCK_SH, ol=None)


def foot(p, fx, fy, s, side):
    p.line([(fx, fy - 30 * s), (fx, fy - 4 * s)], INK, 13 * s); p.line([(fx, fy - 30 * s), (fx, fy - 4 * s)], BILL, 7 * s)
    pts = [(fx - 30 * s, fy + 10 * s), (fx - 18 * s, fy - 6 * s), (fx, fy - 10 * s), (fx + 18 * s, fy - 6 * s),
           (fx + 30 * s, fy + 10 * s), (fx + 15 * s, fy + 5 * s), (fx, fy + 12 * s), (fx - 15 * s, fy + 5 * s)]
    p.poly(pts, BILL, w=3.5)


def cap(p, x, y, s, tilt=-8):
    """Little red sailor cap sitting on the head (x,y = head centre)."""
    cx, cy = x + 8 * s, y - 82 * s
    a = math.radians(tilt)
    def rot(px, py):
        return (cx + px * math.cos(a) - py * math.sin(a), cy + px * math.sin(a) + py * math.cos(a))
    dome = [rot(62 * s * math.cos(math.radians(k)), -48 * s * math.sin(math.radians(k))) for k in range(0, 181, 10)]
    p.poly(dome, CAP, w=4)
    band = [rot(-66 * s, 0), rot(66 * s, 0), rot(66 * s, 16 * s), rot(-66 * s, 16 * s)]
    p.poly(band, BAND, w=4)
    tx, ty = rot(0, -50 * s)
    p.ell(tx, ty, 14 * s, 14 * s, CAP_SH, w=3.5)
    # two short ribbon tails at the back side
    rx, ry = rot(58 * s, 12 * s)
    for k, dy in enumerate((22, 34)):
        p.poly([(rx, ry), (rx + (16 + 6 * k) * s, ry + dy * s), (rx + (4 + 6 * k) * s, ry + (dy + 4) * s)], CAP_SH, w=3)


def pip(p, x, y, s=1.0, t=0.0, eyes="open", mouth="smile", arms=None, look=(0, 0), hop=0.0, cap_on=True):
    u = s
    gy = y  # feet stay on the ground; body lifts by hop
    y = y - hop
    arms = arms or {}
    lh = arms.get("left", (x - 120 * u, y + 175 * u)); rh = arms.get("right", (x + 120 * u, y + 175 * u))
    shL, shR = (x - 80 * u, y + 118 * u), (x + 80 * u, y + 118 * u)
    if not arms.get("front"):
        wing(p, *shL, *lh, u); wing(p, *shR, *rh, u)
    # body
    p.ell(x, y + 160 * u, 112 * u, 92 * u, DUCK)
    p.ell(x, y + 182 * u, 66 * u, 52 * u, DUCK_LT, ol=None)  # soft tummy
    for side in (-1, 1):  # feet in front of the body bottom
        foot(p, x + side * 46 * u, gy + 262 * u - hop * 0.9, u, side)
    # head
    p.ell(x, y, 100 * u, 92 * u, DUCK)
    for dx, ang in ((-8, -20), (6, 15)):  # little fluff tuft peeking out
        p.rell(x + dx * u - 50 * u, y - 82 * u, 7 * u, 18 * u, ang, DUCK, w=3)
    if cap_on:
        cap(p, x, y, u)
    # cheeks
    for side in (-1, 1):
        p.ell(x + side * 66 * u, y + 28 * u, 17 * u, 11 * u, CHEEK_P, ol=None)
    # eyes
    lx, ly = look
    for side in (-1, 1):
        ex, ey = x + side * 38 * u, y - 8 * u
        e = eyes
        if eyes == "wink":
            e = "open" if side == -1 else "happy"
        if e == "open":
            p.ell(ex + lx * 4 * u, ey + ly * 4 * u, 17 * u, 22 * u, INK, ol=None)
            p.ell(ex + lx * 4 * u + 6 * u, ey + ly * 4 * u - 8 * u, 6.5 * u, 7.5 * u, (255, 255, 255), ol=None)
            p.ell(ex + lx * 4 * u - 5 * u, ey + ly * 4 * u + 8 * u, 3 * u, 3 * u, (255, 255, 255), ol=None)
        elif e == "happy":
            p.arc(ex, ey + 6 * u, 16 * u, 14 * u, 200, 340, INK, 5 * u)
        else:  # closed
            p.arc(ex, ey - 4 * u, 16 * u, 11 * u, 20, 160, INK, 5 * u)
    # beak
    by = y + 34 * u
    if mouth == "smile":
        p.ell(x, by, 42 * u, 17 * u, BILL, w=4)
        p.arc(x, by - 8 * u, 30 * u, 14 * u, 25, 155, BILL_SH, 4 * u)
        p.ell(x - 10 * u, by - 6 * u, 3 * u, 2.5 * u, BILL_SH, ol=None); p.ell(x + 10 * u, by - 6 * u, 3 * u, 2.5 * u, BILL_SH, ol=None)
    else:
        gap = 18 if mouth == "open" else 10
        rx = 34 if mouth == "open" else 22
        p.ell(x, by + (gap / 2 + 6) * u, rx * u, (gap / 2 + 10) * u, BILL_MOUTH, w=4)       # open mouth
        p.ell(x, by + (gap + 10) * u, (rx + 2) * u, 10 * u, BILL, w=4)                     # lower beak
        p.ell(x, by - 2 * u, 42 * u, 15 * u, BILL, w=4)                                    # upper beak
        p.ell(x - 10 * u, by - 7 * u, 3 * u, 2.5 * u, BILL_SH, ol=None); p.ell(x + 10 * u, by - 7 * u, 3 * u, 2.5 * u, BILL_SH, ol=None)
    if arms.get("front"):
        wing(p, *shL, *lh, u); wing(p, *shR, *rh, u)


def beat_hop(t, beat=0.36, h=10):
    """Small hop on every music beat."""
    return h * abs(math.sin(math.pi * t / beat))
