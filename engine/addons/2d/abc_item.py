"""Big teaching items for letter lessons (2D twin of the 3D stage prop "abc_item").
The letter itself is text: draw it in scenes.py with ctext(img, ...)."""
import math
from engine.kit import *

AB_RED = (240, 90, 100); AB_PINK = (255, 120, 160); AB_YEL = (255, 206, 70); AB_BLUE = (40, 140, 230)
AB_GLASS = (180, 225, 255); AB_GREEN = (110, 196, 110); AB_BROWN = (150, 104, 70); AB_COVER = (120, 170, 240)
AB_GREY = (150, 150, 170); AB_WHITE = (255, 255, 255); AB_TYRE = (80, 70, 95)


def abc_item(p, x, y, s=1.0, t=0.0, item="ball", at=0.3, roll=True):
    """One big item centred at (x, y), ~220 px tall/wide at s=1. item: ball | balloon | book | bus | apple.
    Pops in at `at` s (the bus rolls in from the left instead) and floats gently."""
    u = max(0.0, min(1.0, (t - at) / 0.6))
    u = u * u * (3 - 2 * u)
    if item != "bus":
        s = s * max(0.02, u * (1 + 0.12 * math.sin(math.pi * u)))
    y = y + 6 * math.sin(t * 1.6)
    if item == "ball":
        r = 105 * s
        p.ell(x, y, r, r, AB_RED, w=4)
        p.ell(x, y, r * 0.3, r - 2, AB_YEL, ol=None)
        p.rect(x - r + 6, y - r * 0.16, x + r - 6, y + r * 0.16, AB_WHITE, r=int(r * 0.16))
        p.ell(x, y, r * 0.22, r * 0.22, AB_BLUE, w=3)
        p.ell(x - r * 0.45, y - r * 0.5, r * 0.14, r * 0.09, AB_WHITE, ol=None)
    elif item == "balloon":
        rx, ry = 85 * s, 105 * s
        p.line([(x, y + ry + 12 * s), (x + 10 * s * math.sin(t * 2), y + ry + 70 * s), (x - 6 * s, y + ry + 130 * s)],
               INK, 3)
        p.poly([(x, y + ry - 4 * s), (x - 12 * s, y + ry + 14 * s), (x + 12 * s, y + ry + 14 * s)], AB_PINK)
        p.ell(x, y, rx, ry, AB_PINK, w=4)
        p.rell(x - rx * 0.4, y - ry * 0.4, rx * 0.15, ry * 0.25, -20, AB_WHITE)
    elif item == "book":
        w, h = 150 * s, 100 * s
        p.rect(x - w - 10 * s, y - h - 8 * s, x + w + 10 * s, y + h + 14 * s, AB_COVER, r=int(14 * s))
        for f in (-1, 1):
            p.poly([(x, y - h + 6 * s), (x + f * w, y - h), (x + f * w, y + h), (x, y + h + 8 * s)], AB_WHITE)
            for j in range(4):
                yy = y - h * 0.45 + j * 0.3 * h
                p.line([(x + f * w * 0.18, yy), (x + f * w * 0.8, yy)], AB_GREY, 5)
        p.line([(x, y - h + 6 * s), (x, y + h + 8 * s)], INK, 4)
        heart(p, x + w * 0.5, y - h * 0.72, 12 * s, AB_RED)
    elif item == "bus":
        k = max(0.0, min(1.0, (t - at) / 1.8))
        k = k * k * (3 - 2 * k)
        x = x - (900 * (1 - k) if roll else 0)
        jig = 2 * abs(math.sin(t * 9)) * (1 if k < 1 else 0.3)
        w, h = 175 * s, 85 * s
        yy = y - jig
        p.rect(x - w, yy - h, x + w, yy + h, AB_YEL, r=int(26 * s))
        for j in range(4):
            wx = x - w + 30 * s + j * 82 * s
            p.rect(wx, yy - h + 18 * s, wx + 62 * s, yy - h + 72 * s, AB_GLASS, r=int(10 * s))
        p.rect(x - w + 4, yy + 8 * s, x + w - 4, yy + 22 * s, AB_RED, ol=None)
        p.ell(x + w - 14 * s, yy + 50 * s, 10 * s, 10 * s, AB_WHITE, w=3)
        spin = (1 - k) * 900 / max(1.0, 38 * s)
        for wx in (x - w * 0.58, x + w * 0.58):
            p.ell(wx, yy + h, 38 * s, 38 * s, AB_TYRE, w=4)
            p.ell(wx, yy + h, 15 * s, 15 * s, AB_WHITE, w=3)
            a = spin + t * (0 if k >= 1 else 6)
            p.line([(wx + 15 * s * math.cos(a), yy + h + 15 * s * math.sin(a)),
                    (wx - 15 * s * math.cos(a), yy + h - 15 * s * math.sin(a))], INK, 3)
    else:   # apple
        r = 90 * s
        p.line([(x, y - r * 0.85), (x + 6 * s, y - r * 1.25)], AB_BROWN, int(10 * s) or 1)
        p.rell(x + 34 * s, y - r * 1.12, 26 * s, 13 * s, -25, AB_GREEN)
        p.ell(x - r * 0.32, y, r * 0.72, r * 0.95, AB_RED, w=4)
        p.ell(x + r * 0.32, y, r * 0.72, r * 0.95, AB_RED, w=4)
        p.ell(x, y + 2, r * 0.6, r * 0.9, AB_RED, ol=None)
        p.rell(x - r * 0.5, y - r * 0.35, r * 0.1, r * 0.2, -20, AB_WHITE)
