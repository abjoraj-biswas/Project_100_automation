"""Doctor Bruno the bear (2D twin of the 3D "doctor" prop)."""
import math
from engine.kit import *

DOC_FUR = (196, 146, 104); DOC_MUZ = (244, 218, 186); DOC_COAT = (250, 250, 255); DOC_TEAL = (60, 170, 180)


def doctor(p, x, y, s=1.0, t=0.0, move="idle", target=None):
    """Friendly bear doctor standing on y, centred on x (~330 px tall at s=1). move: idle | wave | ear | listen.
    target = (x, y) on the patient that the ear light / stethoscope reaches to."""
    hy = y - 230 * s + 3 * s * math.sin(t * 2.2)
    for d in (-1, 1):
        p.ell(x + d * 36 * s, y - 16 * s, 34 * s, 18 * s, DOC_FUR)
    p.ell(x, y - 95 * s, 72 * s, 85 * s, DOC_COAT)
    p.ell(x, y - 140 * s, 20 * s, 32 * s, DOC_TEAL, ol=None)

    def arm(a, b):
        p.line([a, b], INK, 38 * s)
        p.line([a, b], DOC_COAT, 30 * s)
        p.ell(b[0], b[1], 21 * s, 21 * s, DOC_FUR)

    arm((x + 52 * s, y - 135 * s), (x + 88 * s, y - 70 * s))
    left = (x - 52 * s, y - 135 * s)
    if move == "wave":
        arm(left, (x - 105 * s + 14 * s * math.sin(t * 7), y - 215 * s))
    elif target and move in ("ear", "listen"):
        tx, ty = target
        paw = (tx + 50 * s, ty + 8 * s)
        arm(left, paw)
        p.line([paw, (tx, ty)], DOC_TEAL, 9 * s)
        r = (17 + 2 * math.sin(t * 5)) * s
        p.ell(tx, ty, r, r, (255, 232, 130) if move == "ear" else (205, 215, 230))
    else:
        arm(left, (x - 88 * s, y - 70 * s))
    p.line([(x - 40 * s, y - 165 * s), (x, y - 108 * s), (x + 40 * s, y - 165 * s)], DOC_TEAL, 8 * s)
    p.ell(x, y - 105 * s, 15 * s, 15 * s, (205, 215, 230))
    for d in (-1, 1):
        p.ell(x + d * 54 * s, hy - 52 * s, 26 * s, 26 * s, DOC_FUR)
        p.ell(x + d * 54 * s, hy - 52 * s, 13 * s, 13 * s, PINK, ol=None)
    p.ell(x, hy, 74 * s, 66 * s, DOC_FUR)
    for d in (-1, 1):
        if (t % 3.3) < 0.13:
            p.arc(x + d * 27 * s, hy - 10 * s, 10 * s, 7 * s, 20, 160, INK, 4 * s)
        else:
            p.ell(x + d * 27 * s, hy - 10 * s, 9 * s, 12 * s, INK, ol=None)
            p.ell(x + d * 27 * s - 3 * s, hy - 14 * s, 3 * s, 4 * s, (255, 255, 255), ol=None)
        p.ell(x + d * 48 * s, hy + 14 * s, 11 * s, 7 * s, PINK, ol=None)
    p.ell(x, hy + 24 * s, 34 * s, 25 * s, DOC_MUZ, w=3)
    p.ell(x, hy + 14 * s, 13 * s, 9 * s, INK, ol=None)
    p.arc(x, hy + 28 * s, 14 * s, 10 * s, 20, 160, INK, 4 * s)
