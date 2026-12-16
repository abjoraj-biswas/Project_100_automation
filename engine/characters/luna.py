"""Luna the Sleepy Bear: host of the bedtime-stories channel. Do not restyle: change poses through parameters only.

luna(p, x, y, s, t, eyes=sleepy|open|happy|closed, mouth=smile|oh|talk|yawn|hum,
     arms={"left":(x,y), "right":(x,y)}, blanket="hug"|"left"|"right"|None, body=True, breathe=True)
  -> x,y is the head centre; s=1 is ~430px tall (cap tip to feet).
Look: soft cream bear cub, round ears, sleepy half-closed eyes, rosy cheeks, light-blue nightcap drooping
to the right with a yellow star pompom, holding a small pale-yellow star-shaped blanket.
"""
import math
from engine.kit import *

CREAM = (250, 236, 212); CREAM_SH = (234, 212, 180); MUZZLE = (255, 248, 236); EAR_IN = (246, 198, 180)
NOSE = (112, 78, 74); CHEEK = (255, 158, 160); CAP = (164, 212, 246); CAP_SH = (136, 188, 232)
CAP_BAND = (236, 246, 255); POM = (255, 212, 84); BLANKET = (255, 232, 158); STITCH = (232, 186, 104)
LUNA_MOUTH = (150, 60, 80); LUNA_TONGUE = (255, 140, 150)


def star_blanket(p, cx, cy, r, rot=-90, s=1.0):
    """Luna's small soft star-shaped blanket (rounded star with a stitched inner star)."""
    pts = star_pts(cx, cy, r, inner=0.56, rot=rot)
    p.d.polygon([(x * SS, y * SS) for x, y in pts], fill=BLANKET)
    p.line(pts + [pts[0]], INK, 4 * max(0.7, s))
    inner = star_pts(cx, cy, r * 0.68, inner=0.56, rot=rot)
    for k in range(10):
        a, b = inner[k], inner[(k + 1) % 10]
        for f in (0.2, 0.6):
            p.line([(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f),
                    (a[0] + (b[0] - a[0]) * (f + 0.22), a[1] + (b[1] - a[1]) * (f + 0.22))], STITCH, 3 * max(0.7, s))


def paw_arm(p, sx, sy, hx, hy, s):
    p.line([(sx, sy), (hx, hy)], INK, 42 * s)
    p.line([(sx, sy), (hx, hy)], CREAM, 34 * s)
    p.ell(hx, hy, 22 * s, 22 * s, CREAM, w=4 * max(0.7, s))


def luna(p, x, y, s=1.0, t=0.0, eyes="sleepy", mouth="smile", arms=None, blanket="hug", body=True, breathe=True):
    u = s
    br = math.sin(t * 1.3) if breathe else 0.0          # slow breathing
    w4 = 4 * max(0.7, u)
    arms = arms or {}
    shL, shR = (x - 66 * u, y + 100 * u), (x + 66 * u, y + 100 * u)
    if blanket == "hug":
        dl, dr = (x - 42 * u, y + 150 * u), (x + 42 * u, y + 150 * u)
    else:
        dl, dr = (x - 108 * u, y + 190 * u), (x + 108 * u, y + 190 * u)
    lh = arms.get("left", dl); rh = arms.get("right", dr)
    if body:
        # feet
        for side in (-1, 1):
            p.ell(x + side * 50 * u, y + 242 * u, 38 * u, 22 * u, CREAM, w=w4)
            p.ell(x + side * 50 * u, y + 244 * u, 16 * u, 10 * u, EAR_IN, ol=None)
        # body (breathes a little)
        p.ell(x, y + 150 * u, (94 + 2 * br) * u, (100 + 1.5 * br) * u, CREAM, w=w4)
        p.ell(x, y + 168 * u, 60 * u, 64 * u, MUZZLE, ol=None)
        if blanket != "hug":
            paw_arm(p, *shL, *lh, u); paw_arm(p, *shR, *rh, u)
            if blanket in ("left", "right"):
                hx, hy = lh if blanket == "left" else rh
                sway = 4 * math.sin(t * 0.9)
                star_blanket(p, hx + sway * 0.3, hy + 58 * u, 56 * u, rot=-90 + sway, s=u)
                p.ell(hx, hy, 22 * u, 22 * u, CREAM, w=w4)
        else:
            star_blanket(p, x, y + 158 * u, 74 * u, rot=-90 + 2 * br, s=u)
            paw_arm(p, *shL, *lh, u); paw_arm(p, *shR, *rh, u)
    # ears
    for side in (-1, 1):
        p.ell(x + side * 76 * u, y - 62 * u, 32 * u, 32 * u, CREAM, w=w4)
        p.ell(x + side * 76 * u, y - 60 * u, 17 * u, 17 * u, EAR_IN, ol=None)
    # head
    p.ell(x, y, 104 * u, 92 * u, CREAM, w=w4)
    p.ell(x, y + 34 * u, 46 * u, 32 * u, MUZZLE, ol=None)
    for side in (-1, 1):
        p.ell(x + side * 64 * u, y + 30 * u, 18 * u, 11 * u, CHEEK, ol=None)
    # eyes
    for side in (-1, 1):
        ex, ey = x + side * 38 * u, y - 4 * u
        if eyes == "open":
            p.ell(ex, ey, 14 * u, 17 * u, INK, ol=None)
            p.ell(ex + 5 * u, ey - 6 * u, 5 * u, 5.5 * u, (255, 255, 255), ol=None)
        elif eyes == "sleepy":   # half-closed: lower half of the eye under a soft lid line
            p.d.chord([(ex - 14 * u) * SS, (ey - 15 * u) * SS, (ex + 14 * u) * SS, (ey + 15 * u) * SS], 0, 180, fill=INK)
            p.ell(ex + 5 * u, ey + 5 * u, 3.5 * u, 3.5 * u, (255, 255, 255), ol=None)
            p.line([(ex - 17 * u, ey - 1 * u), (ex + 17 * u, ey - 1 * u)], INK, 5 * u)
        elif eyes == "happy":
            p.arc(ex, ey + 6 * u, 14 * u, 12 * u, 200, 340, INK, 5 * u)
        else:  # closed / asleep
            p.arc(ex, ey - 4 * u, 14 * u, 10 * u, 20, 160, INK, 5 * u)
    # nose
    p.ell(x, y + 22 * u, 13 * u, 9 * u, NOSE, ol=None)
    p.ell(x - 4 * u, y + 19 * u, 4 * u, 2.5 * u, (170, 130, 124), ol=None)
    my = y + 40 * u
    if mouth == "smile":
        p.arc(x - 10 * u, my - 4 * u, 10 * u, 9 * u, 10, 170, INK, 4 * u)
        p.arc(x + 10 * u, my - 4 * u, 10 * u, 9 * u, 10, 170, INK, 4 * u)
    elif mouth == "hum":
        p.line([(x, y + 30 * u), (x, my - 2 * u)], INK, 3.5 * u)
        p.ell(x, my + 4 * u, 6 * u, 5 * u, LUNA_MOUTH, w=3 * u)
    elif mouth in ("oh", "talk"):
        p.line([(x, y + 30 * u), (x, my - 4 * u)], INK, 3.5 * u)
        rx, ry = (9, 9) if mouth == "oh" else (14, 10)
        p.ell(x, my + 6 * u, rx * u, ry * u, LUNA_MOUTH, w=3 * u)
    elif mouth == "yawn":
        p.line([(x, y + 30 * u), (x, my - 4 * u)], INK, 3.5 * u)
        p.ell(x, my + 14 * u, 18 * u, 22 * u, LUNA_MOUTH, w=3.5 * u)
        p.ell(x, my + 26 * u, 11 * u, 8 * u, LUNA_TONGUE, ol=None)
    # nightcap: band + soft cone drooping to the right + star pompom
    sway = 3 * math.sin(t * 0.8)
    tipx, tipy = x + 138 * u + sway * u, y - 104 * u + sway * 0.5 * u
    cone = [(x - 80 * u, y - 60 * u), (x - 62 * u, y - 112 * u), (x - 22 * u, y - 150 * u), (x + 34 * u, y - 164 * u),
            (x + 92 * u, y - 150 * u), (tipx, tipy), (x + 76 * u, y - 108 * u), (x + 80 * u, y - 60 * u)]
    p.poly(cone, CAP, w=w4)
    p.line([(x - 10 * u, y - 130 * u), (x + 40 * u, y - 140 * u), (x + 96 * u, y - 128 * u)], CAP_SH, 6 * u)
    p.rect(x - 88 * u, y - 82 * u, x + 88 * u, y - 52 * u, CAP_BAND, r=14 * u, w=w4)
    for k in range(-3, 4):
        p.ell(x + k * 24 * u, y - 67 * u, 4 * u, 4 * u, CAP, ol=None)
    p.poly(star_pts(tipx, tipy + 6 * u, 26 * u, inner=0.5, rot=-90 + sway * 3), POM, w=3.5 * max(0.7, u))
    if body and blanket == "hug":
        for hx, hy in (lh, rh):
            p.ell(hx, hy, 22 * u, 22 * u, CREAM, w=w4)


def luna_in_bed(p, x, y, s=1.0, t=0.0, eyes="closed", mouth="smile", quilt_top=None, quilt_col=(126, 120, 196)):
    """Luna lying in bed: head on the pillow at (x,y), a quilt from quilt_top down with her star blanket on top."""
    u = s
    br = math.sin(t * 1.1)
    luna(p, x, y, s, t, eyes=eyes, mouth=mouth, body=False)
    qt = (quilt_top if quilt_top is not None else y + 80 * u) - 3 * br * u
    p.rect(x - 230 * u, qt, x + 300 * u, qt + 240 * u, quilt_col, r=30 * u, w=4)
    for k in range(1, 5):
        p.line([(x - 230 * u + k * 106 * u, qt + 14 * u), (x - 230 * u + k * 106 * u, qt + 230 * u)],
               tuple(max(0, c - 18) for c in quilt_col), 5 * u)
    star_blanket(p, x + 20 * u, qt + 30 * u + 2 * br * u, 52 * u, rot=-80, s=u)
    for side in (-1, 1):  # paws resting on top of the quilt
        p.ell(x + side * 70 * u, qt + 8 * u, 22 * u, 18 * u, CREAM, w=4 * max(0.7, u))
