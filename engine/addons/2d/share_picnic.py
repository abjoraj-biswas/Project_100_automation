"""Sharing picnic: a basket, two plates and four red apples that hop between them."""
import math
from engine.kit import *

APPLE = (236, 64, 70); LEAF = (96, 184, 96); WICKER = (212, 158, 96)
HOST_PLATE = (255, 156, 188); FRIEND_PLATE = (140, 190, 255)
APPLE_SLOTS = [(-30, 0), (30, 0), (-30, -22), (30, -22)]


def share_picnic(p, x, y, s=1.0, t=0.0, bibi_x=330, friend_x=900, start="basket", moves=()):
    """(x, y) = basket bottom centre; plates sit at bibi_x / friend_x. start: basket|bibi|friend|split. moves: (time, apple, place)."""
    def spot(place, i):
        dx, dy = APPLE_SLOTS[i]
        if place == "basket":
            return (x + dx * s, y - 52 * s + dy * 0.7 * s)
        px = bibi_x if place == "bibi" else friend_x
        return (px + dx * s, y - 30 * s + dy * s)

    for px, col in ((bibi_x, HOST_PLATE), (friend_x, FRIEND_PLATE)):
        p.ell(px, y - 16 * s, 82 * s, 24 * s, col, w=4)
        p.ell(px, y - 19 * s, 62 * s, 16 * s, (252, 250, 255), ol=None)
    where = []
    for i in range(4):
        place = ("bibi" if i < 2 else "friend") if start == "split" else start
        pos = spot(place, i)
        for mt, who, to in sorted(moves):
            if who != i or t < mt:
                continue
            k = min(1.0, (t - mt) / 0.9)
            e = k * k * (3 - 2 * k)
            b = spot(to, i)
            pos = (pos[0] + (b[0] - pos[0]) * e, pos[1] + (b[1] - pos[1]) * e - 150 * math.sin(math.pi * k))
        where.append(pos)
    p.poly([(x - 66 * s, y - 46 * s), (x + 66 * s, y - 46 * s), (x + 48 * s, y), (x - 48 * s, y)], WICKER)
    for ax, ay in sorted(where, key=lambda a: a[1]):
        p.ell(ax, ay, 27 * s, 25 * s, APPLE, w=3.5)
        p.line([(ax, ay - 24 * s), (ax + 2 * s, ay - 36 * s)], INK, 4 * s)
        p.rell(ax + 12 * s, ay - 33 * s, 11 * s, 6 * s, -25, LEAF)
        p.ell(ax - 10 * s, ay - 8 * s, 5 * s, 7 * s, (255, 255, 255), ol=None)
