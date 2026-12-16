"""2D twin of the "sock_card" prop: a big blue number over matching pairs of socks."""
import math
from engine.kit import *

NUM_BLUE = (40, 140, 230)
PAIR_COLS = [(240, 90, 110), (255, 150, 50), (90, 185, 100), (150, 110, 220), (255, 120, 180)]

# strokes of each digit in a box x -1..1, y -1.5..1.5
STROKES = {
    "0": [[(-1, -1), (-.5, -1.5), (.5, -1.5), (1, -1), (1, 1), (.5, 1.5), (-.5, 1.5), (-1, 1), (-1, -1)]],
    "1": [[(-.7, -.8), (.1, -1.5), (.1, 1.5)]],
    "2": [[(-1, -.9), (-.4, -1.5), (.5, -1.5), (1, -1), (1, -.4), (-1, 1.5), (1, 1.5)]],
    "4": [[(.4, 1.5), (.4, -1.5), (-1, .6), (1, .6)]],
    "6": [[(.7, -1.5), (-.4, -.8), (-1, .4), (-.7, 1.3), (0, 1.5), (.7, 1.3), (1, .7), (.7, .1), (0, -.1), (-1, .4)]],
    "8": [[(0, -1.5), (.8, -1.1), (.7, -.4), (0, 0), (-.9, .5), (-.8, 1.2), (0, 1.5), (.8, 1.2), (.9, .5), (0, 0),
           (-.7, -.4), (-.8, -1.1), (0, -1.5)]],
    "?": [[(-.9, -.8), (-.5, -1.5), (.5, -1.5), (1, -.9), (.8, -.2), (0, .3), (0, .7)], [(0, 1.45), (0, 1.5)]],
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


def sock_card(p, x, y, s=1.0, t=0.0, n=2, at=0.3, step=0.5, digit=True, ask=False, mode="card"):
    """(x, y) = centre of the card, ~430 px wide at s=1. n socks as pairs; mode "line" shows 2 4 6 8 10."""
    bob = 4 * s * math.sin(t * 1.7)
    if at <= 1.0 or t >= at - 0.3:
        p.rect(x - 225 * s, y - 185 * s, x + 225 * s, y + 195 * s, (255, 252, 244), r=30 * s)
    if mode == "line":
        spots = [(-140, -70), (0, -70), (140, -70), (-80, 80), (90, 80)]
        for i, (dx, dy) in enumerate(spots):
            if t >= at + i * step:
                _number(p, x + dx * s, y + dy * s + bob, str(2 * (i + 1)), 24 * s, PAIR_COLS[i])
        return
    pairs = n // 2
    show = ask or digit
    if show and t >= at:
        _number(p, x, y - 100 * s + bob, "?" if ask else str(n), 44 * s, NUM_BLUE)
    for i in range(pairs):
        if t < at + i * step:
            continue
        row, j = divmod(i, 3)
        count = min(3, pairs - row * 3)
        k = 0.7 if show else 1.1
        px = x + (j - (count - 1) / 2) * (145 if show else 190) * s
        py = y + ((0 if show else -70) + row * 105) * s + bob
        for dx in (-30, 24):
            sock(p, px + dx * k * s, py, k * s, PAIR_COLS[i])
