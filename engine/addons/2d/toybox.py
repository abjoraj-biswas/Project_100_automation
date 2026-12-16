"""Toy box with a hinged lid: the 2D twin of engine/addons/3d/toybox.py."""
from engine.kit import *

BOXW = (180, 150, 235)
BOXIN = (110, 88, 160)
BOXLID = (255, 170, 90)
BOXSTAR = (255, 220, 80)


def toybox(p, x, y, s=1.0, t=0.0, open_k=0.0, emblem="star", contents="none"):
    """Purple toy box standing on y, centred on x (~220 px wide at s=1). open_k 0 = closed, 1 = open.
    emblem: star | square | heart | circle | none. contents (seen rising out when open): cake | gift | toys | key | none."""
    top = y - 120 * s
    if open_k > 0.3 and contents != "none":
        from engine import kit   # the picture helper of the story_item add-on
        kit.ADDONS_2D["story_item"]._picture(p, {"gift": "square", "toys": "circle"}.get(contents, contents),
                                             x, top - 60 * s - 40 * s * open_k, 55 * s)
    if open_k > 0.5:
        p.rect(x - 115 * s, top - 125 * s, x + 115 * s, top - 18 * s, BOXLID, r=18 * s)
        p.rect(x - 105 * s, top - 22 * s, x + 105 * s, top + 8 * s, BOXIN, r=6 * s)
    p.rect(x - 110 * s, top, x + 110 * s, y, BOXW, r=14 * s)
    if emblem == "star":
        p.star(x, y - 58 * s, 38 * s, BOXSTAR)
    elif emblem == "square":
        p.rect(x - 30 * s, y - 88 * s, x + 30 * s, y - 28 * s, BOXSTAR, r=5)
    elif emblem in ("circle", "round"):
        p.ell(x, y - 58 * s, 32 * s, 32 * s, BOXSTAR)
    elif emblem == "heart":
        p.ell(x - 14 * s, y - 68 * s, 18 * s, 17 * s, BOXSTAR, ol=None); p.ell(x + 14 * s, y - 68 * s, 18 * s, 17 * s, BOXSTAR, ol=None)
        p.poly([(x - 31 * s, y - 62 * s), (x + 31 * s, y - 62 * s), (x, y - 28 * s)], BOXSTAR, ol=None)
    if open_k <= 0.5:
        p.rect(x - 120 * s, top - 34 * s, x + 120 * s, top + 4 * s, BOXLID, r=14 * s)
        p.ell(x, top - 4 * s, 15 * s, 13 * s, BOXSTAR, w=3)
