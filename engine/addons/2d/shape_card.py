"""Shape-hunt teaching items, 2D twin of the 3D "shape_card" prop."""
import math
from engine.kit import *

_RED = (240, 100, 100); _BLUE = (80, 160, 240); _GREEN = (100, 196, 110); _ORANGE = (250, 160, 70)
_GOLD = (255, 206, 60); _WHITE = (255, 255, 255); _SKY = (170, 220, 255); _WOOD = (190, 130, 90)
_CHEESE = (255, 214, 100); _CRUST = (220, 150, 80)


def shape_card(p, x, y, s=1.0, t=0.0, item='circle', at=0.2, face=True, mark=False, mark_at=1.5, step=0.8):
    """One shape or everyday thing centred at (x, y), ~220 px at s=1. item: circle | square | triangle | rectangle |
    star | clock | window | pizza | door | sticker. mark=True pops a white dot on each side in turn."""
    k = max(0.0, min(1.0, (t - at) / 0.4))
    if k <= 0:
        return
    s *= k * (1 + 0.25 * math.sin(math.pi * k))
    y += 4 * math.sin(t * 2.0 + x)

    def P(px, py):
        return (x + px * s, y + py * s)

    def poly(pts, col, ol=True):
        pts = [P(*q) for q in pts]
        p.poly(pts, col)
        if ol:
            p.line(pts + pts[:2], INK, 5)

    def star(r, inner):
        return [((r if i % 2 == 0 else r * inner) * math.cos(math.radians(-90 + 36 * i)),
                 (r if i % 2 == 0 else r * inner) * math.sin(math.radians(-90 + 36 * i))) for i in range(10)]

    def box(w, h):
        return [(-w, -h), (w, -h), (w, h), (-w, h)]

    def dot(px, py, r, col, ol=None):
        p.ell(*P(px, py), r * s, r * s, col, ol=ol)

    def smile(fy):
        for sx in (-1, 1):
            p.ell(*P(sx * 26, fy - 10), 9 * s, (2 if (t % 3.3) < 0.13 else 12) * s, INK, ol=None)
            dot(sx * 48, fy + 14, 10, PINK)
        p.arc(*P(0, fy + 10), 20 * s, 17 * s, 20, 160, INK, 5 * s)

    shapes = {"square": (box(92, 92), _BLUE, 0), "triangle": ([(0, -104), (112, 88), (-112, 88)], _GREEN, 34),
              "rectangle": (box(66, 112), _ORANGE, 0), "star": (star(118, 0.52), _GOLD, 6)}
    if item == "circle":
        dot(0, 0, 100, _RED, INK)
        if face:
            smile(0)
        if mark:
            dot(0, -100, 19, _WHITE, INK)
    elif item in shapes:
        pts, col, fy = shapes[item]
        poly(pts, col)
        if face:
            smile(fy)
        if mark:
            for i, (a, b) in enumerate(zip(pts, pts[1:] + pts[:1])):
                if t >= mark_at + i * step:
                    dot((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 19, _WHITE, INK)
    elif item == "clock":
        dot(0, 0, 100, _RED, INK)
        dot(0, 0, 80, _WHITE)
        for i in range(12):
            dot(66 * math.cos(math.radians(30 * i)), 66 * math.sin(math.radians(30 * i)), 5, INK)
        p.line([P(0, -52), P(0, 0), P(36, 16)], INK, 9 * s)
        dot(0, 0, 11, _GOLD)
    elif item == "window":
        poly(box(94, 94), _WHITE)
        poly(box(76, 76), _SKY)
        dot(-36, -34, 17, _WHITE)
        dot(-18, -40, 15, _WHITE)
        p.line([P(0, -76), P(0, 76)], _WHITE, 12 * s)
        p.line([P(-76, 0), P(76, 0)], _WHITE, 12 * s)
    elif item == "pizza":
        poly([(-100, -80), (100, -80), (0, 104)], _CHEESE)
        p.line([P(-94, -86), P(94, -86)], _CRUST, 30 * s)
        for px, py, r in ((-38, -38, 17), (34, -34, 17), (-2, 18, 17), (2, 60, 11)):
            dot(px, py, r, _RED)
    elif item == "door":
        poly(box(66, 112), _WOOD)
        for dy in (-54, 46):
            poly([(-42, dy - 38), (42, dy - 38), (42, dy + 38), (-42, dy + 38)], (214, 158, 112))
        dot(46, 0, 11, _GOLD, INK)
    elif item == "sticker":
        poly(star(122, 0.56), _WHITE)
        poly(star(88, 0.52), _GOLD, False)
        smile(6)
