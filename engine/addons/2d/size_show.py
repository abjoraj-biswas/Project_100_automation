"""2D twin of the 3D "size_show" prop: cute things shown large or tiny, with the word and a count."""
import math
from engine.kit import *

SZ_ELE = (150, 180, 228); SZ_MOUSE = (190, 184, 202); SZ_TEDDY = (202, 138, 84); SZ_TAN = (246, 214, 170)
SZ_BALLOONS = [(240, 80, 90), (60, 150, 232), (255, 200, 40), (100, 190, 100), (255, 150, 180)]


def _eyes(p, x, y, s):
    for d in (-1, 1):
        p.ell(x + d * 13 * s, y, 4 * s, 6 * s, INK, ol=None)
        p.ell(x + d * 22 * s, y + 11 * s, 6 * s, 4 * s, PINK, ol=None)


def size_show(p, x, y, s=1.0, t=0.0, item='apple', color=0, img=None, word=None, at=0.0):
    """One thing standing on (x, y), ~100 px tall at s=1 (big ~3, small ~1). word (with img) is written at (x, y)."""
    k = max(0.0, min(1.0, (t - at) / 0.4))
    if k <= 0:
        return
    if word:
        half = 24 * len(word) + 24
        p.rect(x - half, y - 12, x + half, y + 84, (255, 255, 255), r=20)
        ctext(img, x, y, word, size=64)
        return
    s = s * (k + 0.12 * math.sin(math.pi * k))
    y = y + 3 * math.sin(t * 2.0 + x)

    def e(dx, dy, rx, ry, col, w=3):
        p.ell(x + dx * s, y + dy * s, rx * s, ry * s, col, w=w)

    if item == "elephant":
        for d in (-1, 1):
            e(d * 24, -16, 13, 18, SZ_ELE)
            e(d * 40, -66, 27, 32, SZ_ELE)
            e(d * 44, -66, 16, 21, PINK, 0)
        e(0, -40, 42, 32, SZ_ELE)
        e(0, -68, 32, 30, SZ_ELE)
        p.line([(x, y - 58 * s), (x, y - 36 * s), (x + 17 * s, y - 28 * s)], SZ_ELE, 14 * s)
        _eyes(p, x, y - 76 * s, s)
    elif item == "mouse":
        p.line([(x + 18 * s, y - 14 * s), (x + 50 * s, y - 10 * s), (x + 60 * s, y - 35 * s)], PINK, 5 * s)
        for d in (-1, 1):
            e(d * 27, -84, 22, 22, SZ_MOUSE)
            e(d * 27, -84, 13, 13, PINK, 0)
            e(d * 16, -6, 12, 7, PINK)
        e(0, -30, 27, 28, SZ_MOUSE)
        e(0, -60, 30, 26, SZ_MOUSE)
        _eyes(p, x, y - 66 * s, s)
        e(0, -52, 6, 5, PINK)
    elif item == "balloon":
        p.line([(x, y - 30 * s), (x + 7 * s, y - 14 * s), (x - 3 * s, y)], INK, 2.5)
        e(0, -70, 35, 42, SZ_BALLOONS[color % 5])
        e(-15, -86, 7, 11, (255, 255, 255), 0)
    elif item == "apple":
        p.line([(x, y - 78 * s), (x + 5 * s, y - 98 * s)], (140, 95, 65), 7 * s)
        e(0, -42, 46, 42, (240, 80, 90), 4)
        e(19, -92, 16, 8, (100, 190, 100))
        e(-22, -56, 8, 12, (255, 255, 255), 0)
    else:   # teddy
        for d in (-1, 1):
            e(d * 22, -91, 14, 14, SZ_TEDDY)
            e(d * 29, -38, 12, 19, SZ_TEDDY)
            e(d * 20, -11, 15, 12, SZ_TEDDY)
        e(0, -32, 28, 28, SZ_TEDDY)
        e(0, -32, 17, 18, SZ_TAN, 0)
        e(0, -70, 31, 27, SZ_TEDDY)
        e(0, -61, 15, 11, SZ_TAN, 0)
        e(0, -65, 5, 4, INK, 0)
        _eyes(p, x, y - 77 * s, s)
