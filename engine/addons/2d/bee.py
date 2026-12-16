"""Buzzy the bee (2D twin of the 3D stage prop "bee")."""
import math
from engine.kit import *

BEE_YEL = (255, 210, 80); BEE_STRIPE = (80, 66, 90); BEE_WING = (215, 240, 255)


def _band(p, cx, cy, rx, ry, y0, y1, col, n=14):
    """Horizontal band of an ellipse between y0..y1 (offsets from cy), as a polygon without outline."""
    def half(yy):
        return rx * math.sqrt(max(0.0, 1 - (yy / ry) ** 2))
    pts = [(cx - half(y0 + (y1 - y0) * k / n), cy + y0 + (y1 - y0) * k / n) for k in range(n + 1)]
    pts += [(cx + half(y1 - (y1 - y0) * k / n), cy + y1 - (y1 - y0) * k / n) for k in range(n + 1)]
    p.poly(pts, col, ol=None)


def bee(p, x, y, s=1.0, t=0.0, flutter=1.0, eyes="open"):
    """Round friendly bumblebee facing the viewer, (x, y) = body centre, ~150 px wide at s=1 (wings incl.).
    flutter 0..1 scales the wing beat. No stinger."""
    y = y + 6 * s * math.sin(t * 2.6)
    rx, ry = 52 * s, 48 * s
    beat = flutter * 14 * math.sin(t * 11.0)
    for f in (-1, 1):                                                    # wings behind the body
        p.rell(x + f * 50 * s, y - 40 * s - beat * 0.3 * s, 34 * s, 22 * s, f * (-25 - beat), BEE_WING)
    for f in (-1, 1):                                                    # antennae
        p.line([(x + f * 14 * s, y - 42 * s), (x + f * 26 * s, y - 72 * s)], INK, 4)
        p.ell(x + f * 27 * s, y - 75 * s, 7 * s, 7 * s, BEE_STRIPE, w=3)
    p.ell(x, y, rx, ry, BEE_YEL, w=4)
    _band(p, x, y, rx - 2.5, ry - 2.5, 14 * s, 24 * s, BEE_STRIPE)
    _band(p, x, y, rx - 2.5, ry - 2.5, 33 * s, 41 * s, BEE_STRIPE)
    closed = eyes == "closed" or (t % 3.3) < 0.13
    for f in (-1, 1):
        ex, ey = x + f * 17 * s, y - 14 * s
        if closed:
            p.arc(ex, ey, 7 * s, 5 * s, 200, 340, INK, 3)
        else:
            p.ell(ex, ey, 7 * s, 10 * s, INK, ol=None)
            p.ell(ex + 2.5 * s, ey - 4 * s, 2.5 * s, 3 * s, (255, 255, 255), ol=None)
        p.ell(x + f * 32 * s, y + 2 * s, 8 * s, 5 * s, PINK, ol=None)
    p.arc(x, y - 1 * s, 11 * s, 8 * s, 20, 160, INK, 3)
