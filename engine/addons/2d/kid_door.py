"""2D twin of the "kid_door" prop: a bright round-topped storybook door in a white frame, round window, golden knob,
a little heart sign. (x, y) = bottom centre; s=1 is ~330 px tall. knock=True gives a small shake (taps at 0.45, 0.8,
1.15 s); open_at (s) swings it open onto a warm glow."""
import math
from engine.kit import *

COLS = {"blue": (110, 170, 240), "red": (235, 105, 110), "yellow": (250, 205, 90), "green": (120, 200, 140),
        "lilac": (185, 150, 230)}


def kid_door(p, x, y, s=1.0, t=0.0, color="blue", knock=False, open_at=None):
    w, h = 175 * s, 330 * s
    sh = 0.0
    if knock:
        sh = 3 * s * sum(max(0.0, 1.0 - abs(t - tt) / 0.08) for tt in (0.45, 0.8, 1.15))
    o = 0.0 if open_at is None else max(0.0, min(1.0, (t - open_at) / 0.8))
    top = y - h + w / 2
    for rr, col_, ol in ((w / 2 + 14 * s, (250, 244, 232), INK), (w / 2, (255, 220, 150), None)):   # frame, warm inside
        p.ell(x, top, rr, rr, col_, ol=ol)
        p.rect(x - rr, top, x + rr, y, col_, ol=ol)
        p.rect(x - rr + 4, top - 8, x + rr - 4, top + 8, col_, w=0)
    if o >= 1.0:
        return
    ww = w * (1 - 0.85 * o)                       # opening: the leaf narrows towards its hinge (right edge)
    cx = x + w / 2 - ww / 2 + sh
    col = COLS.get(color, COLS["blue"])
    p.ell(cx, top, ww / 2, w / 2, col)
    p.rect(cx - ww / 2, top, cx + ww / 2, y, col)
    p.rect(cx - ww / 2 + 4, top - 8, cx + ww / 2 - 4, top + 8, col, w=0)
    p.ell(cx, y - h + w / 2 + 4 * s, 26 * s * (ww / w), 26 * s, (190, 230, 255), w=3)             # round window
    heart(p, cx, y - h * 0.62, 14 * s * (ww / w + 0.2), (255, 130, 170))
    p.ell(cx - ww / 2 + 22 * s * (ww / w), y - h * 0.4, 9 * s, 9 * s, (255, 200, 70), w=3)         # knob
