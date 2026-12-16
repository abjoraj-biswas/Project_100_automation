"""Five-senses teaching icons (2D twin of engine/addons/3d/sense.py)."""
import math
from engine.kit import *

SKIN = (255, 208, 170); SKIN_SH = (232, 164, 128); IRIS = (80, 160, 235); LIP = (236, 96, 120)
SENSE_RED = (240, 90, 90); SENSE_GOLD = (255, 206, 60); SENSE_LEAF = (110, 190, 100); TED = (196, 144, 100)
DIGITS = {1: [[(-18, -30), (4, -52), (4, 52)]],
          2: [[(-28, -30), (-14, -50), (14, -50), (28, -30), (22, -8), (-28, 50), (30, 50)]],
          3: [[(-26, -40), (-8, -52), (18, -48), (26, -28), (14, -8), (-6, -2), (16, 6), (28, 26), (18, 46), (-6, 52), (-28, 40)]],
          4: [[(14, 52), (14, -52), (-32, 20), (32, 20)]],
          5: [[(24, -50), (-20, -50), (-24, -4), (0, -12), (22, -4), (30, 20), (18, 44), (-4, 52), (-28, 42)]]}


def sense(p, x, y, s=1.0, t=0.0, item="eye", at=0.2, n=1, count=1, from_n=None, step=0.7):
    """One icon centred at (x, y), ~160 px at s=1. item: eye | ear | nose | tongue | hand | balloon | bell |
    flower | apple | teddy | num (card with digit n) | stars (row of `count` stars, those from from_n pop in)."""
    def pop(start):
        k = max(0.0, min(1.0, (t - start) / 0.4))
        return k * (1 + 0.25 * math.sin(math.pi * k))

    if item == "stars":
        first = count - 1 if from_n is None else from_n
        for i in range(count):
            k = 1.0 if i < first else pop(at + (i - first) * step)
            if k > 0:
                sx = x + (i - (count - 1) / 2) * 76 * s
                p.star(sx, y, 38 * s * k, SENSE_GOLD, -90)
        return
    k = pop(at)
    if k <= 0:
        return
    y += 4 * math.sin(t * 2.0 + x * 0.01)
    u = s * k

    def E(dx, dy, rx, ry, col, ol=INK, w=4):
        p.ell(x + dx * u, y + dy * u, rx * u, ry * u, col, ol=ol, w=w)

    def L(pts, col=INK, w=6):
        p.line([(x + a * u, y + b * u) for a, b in pts], col, w * u)

    if item == "num":
        p.rect(x - 62 * u, y - 80 * u, x + 62 * u, y + 80 * u, (255, 255, 255), r=24 * u)
        for stroke in DIGITS[n]:
            L(stroke, (40, 120, 220), 18)
    elif item == "eye":
        E(0, 0, 84, 56, (255, 255, 255))
        E(0, 0, 38, 38, IRIS)
        E(0, 0, 19, 19, INK, None)
        E(10, -12, 9, 9, (255, 255, 255), None)
        for a, b, c, d in ((-52, -44, -66, -70), (0, -56, 0, -84), (52, -44, 66, -70)):
            L([(a, b), (c, d)], INK, 9)
    elif item == "ear":
        E(0, 0, 56, 80, SKIN)
        L([(-24, -30), (0, -52), (26, -38), (30, -6), (10, 18), (8, 38), (-10, 48)], SKIN_SH, 12)
        E(-8, 6, 13, 18, SKIN_SH, None)
    elif item == "nose":
        L([(-12, -74), (-16, -10)], SKIN_SH, 8)
        L([(12, -74), (16, -10)], SKIN_SH, 8)
        E(-34, 28, 32, 30, SKIN)
        E(34, 28, 32, 30, SKIN)
        E(0, 20, 42, 42, SKIN)
        E(-24, 48, 11, 7, SKIN_SH, None)
        E(24, 48, 11, 7, SKIN_SH, None)
    elif item == "tongue":
        E(0, -6, 84, 48, LIP)
        E(0, -8, 66, 30, MOUTH, None)
        E(0, 32, 38, 52, (255, 140, 160))
        L([(0, 4), (0, 56)], LIP, 5)
    elif item == "hand":
        for a, h in ((-39, -52), (-13, -72), (13, -70), (39, -50)):
            L([(a, 20), (a, h)], INK, 30)
        L([(-30, 40), (-74, 0)], INK, 32)
        E(0, 34, 56, 48, SKIN)
        for a, h in ((-39, -52), (-13, -72), (13, -70), (39, -50)):
            L([(a, 22), (a, h)], SKIN, 22)
        L([(-30, 40), (-74, 0)], SKIN, 24)
    elif item == "balloon":
        L([(0, 56), (-10, 78), (6, 100)], INK, 4)
        E(0, -12, 54, 68, SENSE_RED)
        E(-20, -38, 12, 18, (255, 190, 190), None)
    elif item == "bell":
        sw = 10 * math.sin(t * 6.0)
        E(sw, 52, 16, 16, (230, 150, 50))
        E(0, -66, 13, 13, SENSE_GOLD)
        E(0, -18, 42, 46, SENSE_GOLD)
        p.rect(x - 42 * u, y - 18 * u, x + 42 * u, y + 34 * u, SENSE_GOLD)
        E(0, 36, 66, 16, SENSE_GOLD)
    elif item == "flower":
        L([(0, 20), (0, 92)], SENSE_LEAF, 12)
        E(26, 66, 26, 12, SENSE_LEAF)
        for i in range(5):
            a = math.radians(-90 + 72 * i)
            E(40 * math.cos(a), -16 + 40 * math.sin(a), 30, 30, (255, 140, 180))
        E(0, -16, 26, 26, SENSE_GOLD)
    elif item == "apple":
        L([(0, -40), (8, -76)], (130, 90, 60), 10)
        E(30, -64, 24, 12, SENSE_LEAF)
        E(-22, 6, 46, 54, SENSE_RED)
        E(22, 6, 46, 54, SENSE_RED)
        E(0, 8, 44, 50, SENSE_RED, None)
        E(-32, -14, 10, 16, (255, 190, 190), None)
    elif item == "teddy":
        E(-44, -62, 22, 22, TED)
        E(44, -62, 22, 22, TED)
        E(0, 46, 50, 46, TED)
        E(-36, 78, 22, 18, TED)
        E(36, 78, 22, 18, TED)
        E(0, -28, 52, 46, TED)
        E(0, -14, 26, 19, (240, 214, 180), None)
        E(-19, -40, 6, 8, INK, None)
        E(19, -40, 6, 8, INK, None)
        E(0, -21, 9, 6, INK, None)
        E(0, 50, 28, 28, (240, 214, 180), None)
