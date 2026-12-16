"""Doctor-visit items (2D twin of the 3D "checkup" prop)."""
import math
from engine.kit import *

CK_GREEN = (80, 190, 120); CK_GOLD = (255, 205, 60); CK_PINK = (250, 105, 145); CK_BLUE = (175, 222, 255)


def checkup(p, x, y, s=1.0, t=0.0, item="sign"):
    """item: sign (centre x,y) | chart (bottom centre) | heart (centre) | breath (face centre) | sticker (centre)."""
    if item == "sign":
        p.rect(x - 75 * s, y - 55 * s, x + 75 * s, y + 55 * s, (255, 255, 255), r=18 * s)
        p.rect(x - 13 * s, y - 40 * s, x + 13 * s, y + 40 * s, CK_GREEN, r=5 * s)
        p.rect(x - 40 * s, y - 13 * s, x + 40 * s, y + 13 * s, CK_GREEN, r=5 * s)
    elif item == "chart":
        p.rect(x - 28 * s, y - 440 * s, x + 28 * s, y, (255, 226, 150), r=10 * s)
        for k in range(10):
            yy = y - (40 + 40 * k) * s
            p.line([(x + (0 if k % 2 else -14) * s, yy), (x + 26 * s, yy)], INK, 3 * s)
        top = y - (345 + 45 * min(1.0, max(0.0, t - 3.2))) * s
        p.rect(x - 10 * s, top, x + 90 * s, top + 16 * s, CK_GREEN, r=6 * s)
    elif item == "heart":
        heart(p, x, y, (48 + 10 * max(0.0, math.sin(t * 7)) ** 2) * s, CK_PINK)
    elif item == "breath":
        for k in range(6):
            ph = (t * 0.6 + k / 6.0) % 1.0
            d = -1 if k % 2 else 1
            r = (6 + 16 * math.sin(math.pi * ph)) * s
            p.ell(x + d * (70 + 150 * ph) * s, y + 12 * s * math.sin(ph * 6), r, r, CK_BLUE, w=3)
    else:
        p.poly([(x + (34 if k % 2 == 0 else 16) * s * math.sin(k * math.pi / 5), y - (34 if k % 2 == 0 else 16) * s * math.cos(k * math.pi / 5)) for k in range(10)], CK_GOLD)
