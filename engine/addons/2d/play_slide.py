"""Playground slide: the 2D twin of engine/addons/3d/play_slide.py (riders are drawn by the scene)."""
from engine.kit import *

SLIDE_CHUTE = (255, 206, 90)
SLIDE_RAIL = (240, 120, 130)
SLIDE_FRAME = (110, 170, 235)


def play_slide(p, x, y, s=1.0, t=0.0):
    """Little slide, ladder foot at (x, y), ladder left and chute down to the right; ~430 px wide at s=1,
    platform 200 px up (deck x+40..x+110), chute ends at (x+380, y-40)."""
    top = y - 200 * s
    for a, b in (((x, y), (x + 50 * s, top - 50 * s)), ((x + 110 * s, y), (x + 110 * s, top - 50 * s)),
                 ((x + 390 * s, y), (x + 390 * s, y - 35 * s))):
        p.line([a, b], INK, 18 * s)
        p.line([a, b], SLIDE_FRAME, 11 * s)
    for j in range(1, 5):
        u = j / 5.0
        p.line([(x + 50 * u * s - 14 * s, y - 250 * u * s), (x + 50 * u * s + 20 * s, y - 250 * u * s)], SLIDE_RAIL, 10 * s)
    p.rect(x + 36 * s, top, x + 120 * s, top + 20 * s, SLIDE_FRAME, r=6 * s)
    pts = [(x + 110 * s, top), (x + 350 * s, y - 45 * s), (x + 430 * s, y - 45 * s)]
    p.line(pts, INK, 36 * s)
    p.line(pts, SLIDE_CHUTE, 28 * s)
    p.line([(x + 50 * s, top - 50 * s), (x + 110 * s, top - 50 * s)], SLIDE_RAIL, 12 * s)
