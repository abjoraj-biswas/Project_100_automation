"""2D twin of the "count_card" prop: a big blue number with that many things in rows of five under it."""
import math
from engine.kit import *

NUM_BLUE = (40, 140, 230)
LINE_COLS = [(240, 90, 100), (255, 150, 60), (90, 185, 100), (40, 140, 230), (160, 110, 220)]

# strokes of each digit in a box x -1..1, y -1.5..1.5
STROKES = {
    "0": [[(-1, -1), (-.5, -1.5), (.5, -1.5), (1, -1), (1, 1), (.5, 1.5), (-.5, 1.5), (-1, 1), (-1, -1)]],
    "1": [[(-.7, -.8), (.1, -1.5), (.1, 1.5)]],
    "2": [[(-1, -.9), (-.4, -1.5), (.5, -1.5), (1, -1), (1, -.4), (-1, 1.5), (1, 1.5)]],
    "3": [[(-.9, -1.5), (.8, -1.5), (0, -.2), (.7, 0), (1, .6), (.8, 1.2), (.2, 1.5), (-.9, 1.2)]],
    "4": [[(.4, 1.5), (.4, -1.5), (-1, .6), (1, .6)]],
    "5": [[(.9, -1.5), (-.8, -1.5), (-.9, -.1), (.3, -.3), (1, .3), (.9, 1.1), (.2, 1.5), (-.9, 1.3)]],
    "6": [[(.7, -1.5), (-.4, -.8), (-1, .4), (-.7, 1.3), (0, 1.5), (.7, 1.3), (1, .7), (.7, .1), (0, -.1), (-1, .4)]],
    "7": [[(-1, -1.5), (1, -1.5), (-.2, 1.5)]],
    "8": [[(0, -1.5), (.8, -1.1), (.7, -.4), (0, 0), (-.9, .5), (-.8, 1.2), (0, 1.5), (.8, 1.2), (.9, .5), (0, 0),
           (-.7, -.4), (-.8, -1.1), (0, -1.5)]],
    "9": [[(1, -.4), (0, .1), (-.7, -.1), (-1, -.7), (-.7, -1.3), (0, -1.5), (.7, -1.3), (1, -.4), (.4, .8), (-.7, 1.5)]],
}


def _number(p, cx, cy, text, u, col):
    for i, ch in enumerate(text):
        ox = cx + (i - (len(text) - 1) / 2) * 2.8 * u
        for stroke in STROKES[ch]:
            pts = [(ox + a * u, cy + b * u) for a, b in stroke]
            for color, w in ((INK, 0.62 * u + 6), (col, 0.62 * u)):
                p.line(pts, color, w)
                for px, py in pts:
                    p.ell(px, py, w / 2, w / 2, color, ol=None)


def _thing(p, x, y, r, kind):
    if kind == "star":
        p.star(x, y, r * 1.2, (255, 200, 40))
    elif kind == "heart":
        heart(p, x, y, r, (255, 105, 160))
    elif kind == "apple":
        p.ell(x, y, r, r * 0.95, (240, 80, 90), w=3)
        p.line([(x, y - r), (x + r * 0.15, y - r * 1.4)], (140, 95, 65), 4)
    elif kind == "balloon":
        p.ell(x, y - r * 0.1, r * 0.85, r, (40, 140, 230), w=3)
        p.line([(x, y + r * 0.9), (x + 3, y + r * 1.5)], INK, 2)
    elif kind == "flower":
        for j in range(5):
            a = 2 * math.pi * j / 5
            p.ell(x + r * 0.6 * math.sin(a), y - r * 0.6 * math.cos(a), r * 0.5, r * 0.5, (255, 105, 160), w=3)
        p.ell(x, y, r * 0.45, r * 0.45, (255, 200, 40), w=3)
    elif kind == "duck":
        p.ell(x - r * 0.1, y + r * 0.2, r, r * 0.7, (255, 205, 50), w=3)
        p.ell(x + r * 0.55, y - r * 0.45, r * 0.5, r * 0.5, (255, 205, 50), w=3)
        p.ell(x + r * 1.1, y - r * 0.4, r * 0.3, r * 0.14, (255, 140, 50), w=2)
        p.ell(x + r * 0.65, y - r * 0.55, r * 0.09, r * 0.11, INK)
    elif kind == "cookie":
        p.ell(x, y, r, r, (214, 150, 86), w=3)
        for cx, cy in ((-0.35, -0.3), (0.4, -0.2), (0.0, 0.4), (-0.45, 0.25), (0.45, 0.4)):
            p.ell(x + cx * r, y + cy * r, r * 0.13, r * 0.13, (110, 70, 50))
    elif kind == "block":
        p.rect(x - r * 0.85, y - r * 0.85, x + r * 0.85, y + r * 0.85, (90, 150, 235), w=3)
    elif kind == "fish":
        p.ell(x, y, r, r * 0.65, (255, 140, 50), w=3)
        p.poly([(x - r * 0.8, y), (x - r * 1.45, y - r * 0.55), (x - r * 1.45, y + r * 0.55)], (255, 140, 50), w=3)
        p.ell(x + r * 0.5, y - r * 0.15, r * 0.12, r * 0.12, INK)
    else:   # ball
        p.ell(x, y, r, r, (255, 140, 50), w=3)
        p.rect(x - r * 0.9, y - r * 0.2, x + r * 0.9, y + r * 0.2, (255, 255, 255))


def count_card(p, x, y, s=1.0, t=0.0, n=1, thing="apple", at=0.3, step=0.3, digit=True, mode="card"):
    """(x, y) = centre of the card, ~440 px wide at s=1. mode "line" shows the numbers 1..10 in two rows."""
    bob = 4 * s * math.sin(t * 1.7)
    if mode == "line":
        for i in range(10):
            if t >= at + i * step:
                _number(p, x + (i % 5 - 2) * 105 * s, y - 70 * s + (i // 5) * 150 * s + bob, str(i + 1),
                        22 * s, LINE_COLS[i % 5])
        return
    if digit and t >= at:
        _number(p, x, y - 90 * s + bob, str(n), 50 * s, NUM_BLUE)
    for i in range(n):
        if t >= at + i * step:
            row, j = divmod(i, 5)
            count = min(5, n - row * 5)
            top = 55 if digit else -40
            _thing(p, x + (j - (count - 1) / 2) * 88 * s, y + (top + row * 85) * s + bob, 32 * s, thing)
