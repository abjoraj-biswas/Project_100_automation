"""2D twin of the "day_card" prop: big coloured day names on a white card, seven dots showing the place in the week."""
import math
from engine.kit import *

DAY_NAMES = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"]
DAY_COLS = [(225, 60, 80), (232, 120, 20), (190, 135, 0), (50, 150, 70), (30, 120, 220), (135, 85, 200),
            (220, 65, 145)]

# letter strokes in a box x 0..4, y 0..6
GLYPHS = {
    "A": [[(0, 6), (2, 0), (4, 6)], [(.8, 4), (3.2, 4)]],
    "D": [[(0, 0), (0, 6), (2, 6), (4, 4.5), (4, 1.5), (2, 0), (0, 0)]],
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "F": [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3, 3)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(2, 0), (2, 6)], [(1, 0), (3, 0)], [(1, 6), (3, 6)]],
    "M": [[(0, 6), (0, 0), (2, 3), (4, 0), (4, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [[(1, 0), (3, 0), (4, 1.5), (4, 4.5), (3, 6), (1, 6), (0, 4.5), (0, 1.5), (1, 0)]],
    "R": [[(0, 6), (0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3)], [(2, 3), (4, 6)]],
    "S": [[(4, 1), (3, 0), (1, 0), (0, 1), (0, 2), (1, 3), (3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "U": [[(0, 0), (0, 4.5), (1, 6), (3, 6), (4, 4.5), (4, 0)]],
    "W": [[(0, 0), (1, 6), (2, 2.5), (3, 6), (4, 0)]],
    "Y": [[(0, 0), (2, 3), (4, 0)], [(2, 3), (2, 6)]],
    "?": [[(0, 1.2), (1, 0), (3, 0), (4, 1), (4, 2), (2, 3.4), (2, 4.2)], [(2, 5.8), (2, 6)]],
}


def _word(p, cx, cy, word, h, col, maxw):
    u = min(h / 6.0, maxw / (len(word) * 5.4))
    left = cx - (len(word) * 5.4 - 1.4) * u / 2
    w = max(5.0, 1.0 * u)
    for i, ch in enumerate(word):
        for stroke in GLYPHS[ch]:
            pts = [(left + (i * 5.4 + a) * u, cy + (b - 3) * u) for a, b in stroke]
            p.line(pts, col, w)
            for px, py in pts:
                p.ell(px, py, w / 2, w / 2, col, ol=None)


def day_card(p, x, y, s=1.0, t=0.0, words=("MONDAY",), ats=(), dots=(), mode="card"):
    """(x, y) = centre of the card, ~520 px wide at s=1. words pop in at "ats"; mode "week" lists all seven days."""
    week = mode == "week"
    names = DAY_NAMES if week else list(words)
    bob = 3 * s * math.sin(t * 1.7)
    y += bob
    w, h = (360 * s, 500 * s) if week else (520 * s, 310 * s)
    p.rect(x - w / 2 - 16, y - h / 2 - 16, x + w / 2 + 16, y + h / 2 + 16, (120, 190, 240), r=34)
    p.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, (255, 253, 246), r=24)
    for i, word in enumerate(names):
        at = ats[i] if i < len(ats) else 0.3 + 0.8 * i
        if t < at:
            continue
        col = DAY_COLS[DAY_NAMES.index(word)] if word in DAY_NAMES else (30, 120, 220)
        if week:
            _word(p, x, y + (i - 3) * 66 * s, word, 40 * s, col, w - 40 * s)
        elif len(names) == 1:
            _word(p, x, y - 30 * s, word, (170 if word == "?" else 100) * s, col, w - 50 * s)
        else:
            _word(p, x, y - 85 * s + i * 112 * s, word, 80 * s, col, w - 50 * s)
    if not week:
        for d in range(7):
            on = (d + 1) in dots
            r = (23 if on else 15) * s
            p.ell(x + (d - 3) * 62 * s, y + 112 * s, r, r, DAY_COLS[d] if on else (205, 205, 218), w=3)
