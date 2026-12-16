"""2D twin of the "rainbow_card" prop: a white card with a rainbow of n stripes, colour name, number and item."""
import math
from engine.kit import *

RB_STRIPES = [(235, 50, 60), (255, 135, 20), (255, 215, 20), (60, 175, 75), (40, 125, 235), (145, 80, 200)]


def _item(p, x, y, kind):
    if kind in ("apple", "orange"):
        p.ell(x, y, 40, 38, RB_STRIPES[0 if kind == "apple" else 1], w=4)
        p.line([(x, y - 36), (x + 5, y - 52)], (140, 95, 65), 5)
        p.rell(x + 20, y - 46, 15, 8, -25, RB_STRIPES[3])
    elif kind == "sun":
        for j in range(8):
            a = 2 * math.pi * j / 8
            p.line([(x + 38 * math.cos(a), y + 38 * math.sin(a)), (x + 52 * math.cos(a), y + 52 * math.sin(a))],
                   (255, 190, 20), 9)
        p.ell(x, y, 30, 30, RB_STRIPES[2], w=4)
    elif kind == "leaf":
        p.rell(x, y, 55, 30, -20, RB_STRIPES[3])
        p.line([(x - 62, y + 24), (x + 30, y - 11)], (140, 95, 65), 5)
    elif kind == "balloon":
        p.ell(x, y - 8, 32, 40, RB_STRIPES[4], w=4)
        p.line([(x, y + 32), (x + 8, y + 54)], INK, 3)
    elif kind == "grapes":
        p.line([(x, y - 30), (x + 4, y - 50)], (140, 95, 65), 5)
        for gx, gy in ((-30, -20), (0, -20), (30, -20), (-15, 6), (15, 6), (0, 32)):
            p.ell(x + gx, y + gy, 18, 18, RB_STRIPES[5], w=3)


def rainbow_card(p, x, y, s=1.0, t=0.0, n=6, new=False, word=None, color=None, item=None, digit=False, mark=0,
                 pulse_ats=(), at=0.3, img=None):
    """(x, y) = centre of the card, 440 x 500 px (fixed size). Pass img to draw the word and number (needs ctext)."""
    color = color or n
    y += 3 * math.sin(t * 1.7)
    p.rect(x - 220, y - 250, x + 220, y + 250, (255, 255, 255), r=30)
    base, big, th = y + 65, 195, 23
    for k in range(n):
        r = big - k * th - th / 2
        if k < len(pulse_ats) and pulse_ats[k] <= t < pulse_ats[k] + 0.7:
            r += 10 * math.sin(math.pi * (t - pulse_ats[k]) / 0.7)
        sweep = min(1.0, max(0.0, (t - at) / 1.1)) if new and k == n - 1 else 1.0
        if sweep > 0:
            p.arc(x, base, r, r, 180, 180 + 180 * sweep, RB_STRIPES[k], th)
    if word and img is not None and t >= at + 0.5:
        ctext(img, x, y - 235, word, size=70, fill=RB_STRIPES[color - 1], outline=(INK, 3))
    if digit and img is not None and t >= at:
        ctext(img, x - 90 if item else x, y + 100, str(color), size=110, fill=RB_STRIPES[color - 1], outline=(INK, 3))
    if item and t >= at + 1.4:
        _item(p, x + 70 if digit else x, y + 165, item)
    if mark:
        mx = x - (big - (mark - 0.5) * th)
        top = base + 8 + 5 * math.sin(t * 4)
        p.line([(mx, top + 20), (mx, top + 55)], INK, 12)
        p.poly([(mx - 20, top + 28), (mx + 20, top + 28), (mx, top)], INK)
