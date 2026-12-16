"""Button, a little toy robot friend (2D twin of the 3D "toy_robot")."""
import math
from engine.kit import *

R_MINT = (140, 218, 204); R_BLUE = (128, 176, 238); R_FACE = (250, 248, 240)
R_PINK = (255, 140, 170); R_YELLOW = (255, 214, 80); R_MANGO = (255, 180, 36)


def toy_robot(p, x, y, s=1.0, t=0.0, mode="idle"):
    """Round toy robot standing on y, centred on x (~220 px tall at s=1). mode: idle | wave | shy | look | sniff | lick | chew | happy | dance (2D: like happy)."""
    if mode == "dance":
        mode = "happy"
    if mode == "happy":
        y -= 20 * s * abs(math.sin(t * 5))
    for d in (-1, 1):
        p.rect(x + d * 22 * s - 11 * s, y - 38 * s, x + d * 22 * s + 11 * s, y - 8 * s, R_BLUE, r=6 * s)
        p.ell(x + d * 25 * s, y - 9 * s, 22 * s, 11 * s, R_BLUE)
    p.rect(x - 45 * s, y - 105 * s, x + 45 * s, y - 32 * s, R_MINT, r=20 * s)
    p.ell(x, y - 66 * s, 13 * s, 13 * s, R_YELLOW, w=3)
    hy = y - 152 * s + 2 * s * math.sin(t * 2.4)
    p.line([(x, hy - 45 * s), (x, hy - 72 * s)], INK, 5 * s)
    p.ell(x, hy - 76 * s, 12 * s, 12 * s, R_PINK)
    for d in (-1, 1):
        p.ell(x + d * 58 * s, hy, 10 * s, 18 * s, R_YELLOW)
    p.rect(x - 57 * s, hy - 47 * s, x + 57 * s, hy + 45 * s, R_MINT, r=30 * s)
    p.rect(x - 44 * s, hy - 33 * s, x + 44 * s, hy + 33 * s, R_FACE, r=20 * s)
    blink = (t % 3.1) < 0.13
    for d in (-1, 1):
        ex = x + d * 21 * s
        if blink:
            p.arc(ex, hy - 8 * s, 8 * s, 5 * s, 20, 160, INK, 3.5 * s)
        else:
            p.ell(ex, hy - 8 * s, 8 * s, 11 * s, INK, ol=None)
            p.ell(ex + 3 * s, hy - 12 * s, 3 * s, 3 * s, (255, 255, 255), ol=None)
        p.ell(x + d * 31 * s, hy + 12 * s, 8 * s, 5 * s, R_PINK, ol=None)
    if mode == "chew":
        p.ell(x, hy + 17 * s, 9 * s, (3 + 7 * abs(math.sin(t * 7))) * s, INK, ol=None)
    elif mode == "happy":
        p.ell(x, hy + 18 * s, 13 * s, 10 * s, INK, ol=None)
    else:
        p.arc(x, hy + 10 * s, 12 * s, 9 * s, 20, 160, INK, 3.5 * s)
    if mode == "lick":
        p.ell(x, hy + 25 * s, 8 * s, 9 * s, R_PINK, w=2.5)
    hands = {-1: (x - 66 * s, y - 52 * s), 1: (x + 66 * s, y - 52 * s)}
    if mode == "wave":
        hands[1] = (x + (80 + 10 * math.sin(t * 7)) * s, y - 140 * s)
    elif mode == "shy":
        hands = {d: (x + d * 50 * s, hy + 26 * s) for d in (-1, 1)}
    elif mode in ("sniff", "lick"):
        hands[-1] = (x - 38 * s, hy + 40 * s)
    elif mode == "happy":
        hands = {d: (x + d * 80 * s, y - 150 * s) for d in (-1, 1)}
    for d in (-1, 1):
        p.line([(x + d * 44 * s, y - 90 * s), hands[d]], R_BLUE, 15 * s)
        p.ell(*hands[d], 14 * s, 14 * s, R_YELLOW)
    if mode in ("sniff", "lick"):
        cx, cy = x - 24 * s, hy + 30 * s
        p.rect(cx - 14 * s, cy - 14 * s, cx + 14 * s, cy + 14 * s, R_MANGO, r=6 * s)
