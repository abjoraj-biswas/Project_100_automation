"""2D backup helpers for the HORROR channel (used by a scenes.py when a Blender scene falls back to 2D, or for 2D-only
scenes). Same 1280x720 drawing space as engine/scene_helpers.py; feet on FLOOR_Y.

    from engine.kit import *
    from engine.scene_helpers import *          # host(), background(), ... (the horror sets are registered there)
    from engine.horror_scenes import *

    def scene(i, t, dur):
        img, p = canvas()
        background(p, "haunted_hallway", t)                       # dark, matches assets/blender/sets/*.blend
        shadow_figure(p, 980, FLOOR_Y - 40, 300, t)                # faceless silhouette (never a face)
        host(p, "horror_host", 520, t, pose="hold_torch")           # Sam, ~400 px tall, torch in the right hand
        torch_beam(img, 610, 360, 0.15, 520)                       # soft light cone from the torch
        fog(img, t, 0.35); vignette(img)
        dim(img, flicker(t, rate=2))                               # light dips: never more than 3 per second
        return img

Backgrounds: haunted_hallway, abandoned_house_exterior, forest_path, old_bedroom, elevator, basement.
Effects: moon(p, x, y, r), shadow_figure(p, x, feet, height, t), fog(img, t, amount), vignette(img, amount),
torch_beam(img, x, y, angle, length), flicker(t, rate) -> 0..1 level, dim(img, level).
"""
import math, random
from PIL import Image, ImageDraw, ImageFilter
from engine.kit import *

FLOOR_Y = 600
HORROR_SETS = ["haunted_hallway", "abandoned_house_exterior", "forest_path", "old_bedroom", "elevator", "basement"]
MAX_FLICKERS_PER_S = 3                       # photosensitivity limit (engine/review.py measures the video too)
OUT = (16, 18, 28)
MOON_C = (226, 232, 255)
WARM = (255, 196, 130)


# ---------------------------------------------------------------- effects
def moon(p, x, y, r=40, glow=True):
    if glow:
        for k in range(3, 0, -1):
            c = tuple(int(v * (0.18 + 0.06 * (3 - k))) for v in MOON_C)
            p.ell(x, y, r + 14 * k, r + 14 * k, c, ol=None)
    p.ell(x, y, r, r, MOON_C, ol=None)
    p.ell(x - r * 0.3, y - r * 0.2, r * 0.18, r * 0.18, (200, 208, 236), ol=None)
    p.ell(x + r * 0.25, y + r * 0.3, r * 0.12, r * 0.12, (200, 208, 236), ol=None)


def shadow_figure(p, x, feet, height=300, t=0.0, sway=True):
    """A tall, faceless, featureless silhouette (pure dark shape). Never give it a face, eyes or a weapon."""
    hgt = height; s = hgt / 300.0; dx = 3 * s * math.sin(2 * math.pi * 0.15 * t) if sway else 0
    c = (8, 8, 14)
    p.poly([(x - 55 * s + dx, feet), (x - 34 * s + dx, feet - 170 * s), (x - 30 * s + dx, feet - 230 * s),
            (x + 30 * s + dx, feet - 230 * s), (x + 34 * s + dx, feet - 170 * s), (x + 55 * s + dx, feet)], c, ol=None)
    p.ell(x + dx, feet - 262 * s, 26 * s, 34 * s, c, ol=None)
    for side in (-1, 1):
        p.line([(x + side * 30 * s + dx, feet - 220 * s), (x + side * 44 * s + dx, feet - 110 * s)], c, 16 * s)


def _overlay(img, layer, alpha):
    base = img.convert("RGBA"); out = Image.alpha_composite(base, layer if alpha >= 1 else
                                                           Image.blend(Image.new("RGBA", layer.size, (0, 0, 0, 0)), layer, alpha))
    img.paste(out.convert("RGB"))


def fog(img, t=0.0, amount=0.3, color=(120, 134, 170), y0=380):
    """Soft drifting fog bands near the floor (and a light haze above)."""
    w, h = img.size; S = w / W
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    rnd = random.Random(5)
    for k in range(7):
        cx = (rnd.uniform(-100, W + 100) + 22 * t * (1 + 0.3 * k)) % (W + 400) - 200
        cy = rnd.uniform(y0, H - 20); rx, ry = rnd.uniform(220, 380), rnd.uniform(30, 60)
        d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=color + (int(120 * amount),))
    d.rectangle([0, 0, w, h], fill=color + (int(28 * amount),))
    layer = layer.filter(ImageFilter.GaussianBlur(28 * S))
    _overlay(img, layer, 1.0)


def vignette(img, amount=0.55):
    w, h = img.size
    m = Image.new("L", (w // 8, h // 8), 0); d = ImageDraw.Draw(m)
    d.ellipse([-w // 40, -h // 40, w // 8 + w // 40, h // 8 + h // 40], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(w // 80)).resize((w, h))
    dark = Image.new("RGB", (w, h), (0, 0, 0))
    img.paste(Image.composite(img, Image.blend(img, dark, amount), m))


def torch_beam(img, x, y, angle=0.0, length=520, spread=0.28, color=(255, 236, 200), strength=0.32):
    """Soft cone of torch light from (x,y) along angle (radians, 0 = right, positive = down)."""
    w, h = img.size; S = w / W
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    for k in range(5, 0, -1):
        sp = spread * k / 5; a = int(255 * strength * (1.2 - k / 5))
        pts = [(x * S, y * S), ((x + length * math.cos(angle - sp)) * S, (y + length * math.sin(angle - sp)) * S),
               ((x + length * math.cos(angle + sp)) * S, (y + length * math.sin(angle + sp)) * S)]
        d.polygon(pts, fill=color + (a,))
    layer = layer.filter(ImageFilter.GaussianBlur(10 * S))
    _overlay(img, layer, 1.0)


def flicker(t, rate=2.0, seed=0, dip=0.35, dip_len=0.07):
    """Light level (0..1) at time t: steady with short dips. rate = dips per second, capped at MAX_FLICKERS_PER_S;
    the gap between dips is never shorter than 1/rate, so no 1-second window has more than `rate` dips."""
    rate = max(0.0, min(float(rate), MAX_FLICKERS_PER_S))
    if rate <= 0:
        return 1.0
    rnd = random.Random(seed); at = 0.0
    while at <= t:
        at += (1.0 / rate) * rnd.uniform(1.0, 1.3)
        if at <= t < at + dip_len:
            return dip
    return 1.0


def dim(img, level):
    """Darken the whole frame to `level` (1 = unchanged)."""
    if level < 0.999:
        img.paste(Image.blend(Image.new("RGB", img.size, (0, 0, 0)), img, max(0.0, level)))


# ---------------------------------------------------------------- backgrounds (match the Blender sets)
def _floor(p, top, col, line_col, step=None, slant=0):
    p.rect(0, top, W, H, col, ol=None)
    p.line([(0, top), (W, top)], line_col, 3)
    if step:
        for i in range(-300, W + 300, step):
            p.line([(i, top), (i - slant, H)], line_col, 2)


def _door(p, x0, y0, x1, y1, col=(70, 52, 46), open_=0.0):
    p.rect(x0 - 8, y0 - 8, x1 + 8, y1, (48, 38, 36), ol=OUT, w=3)
    if open_ > 0:
        p.rect(x0, y0, x1, y1, (8, 8, 12), ol=None)
        x1 = x1 - (x1 - x0) * open_
    p.rect(x0, y0, x1, y1, col, ol=OUT, w=3)
    p.ell(x1 - 14, (y0 + y1) / 2, 5, 5, (180, 150, 90), ol=None)


def bg_haunted_hallway(p, t, sconce=1.0):
    """Long corridor to a moonlit window: blue-grey walls, doors both sides, red runner, one warm wall sconce."""
    p.rect(0, 0, W, H, (40, 46, 66), ol=None)
    vx, vy = 640, 300                                                           # vanishing point
    p.poly([(0, 0), (W, 0), (vx + 120, vy - 110), (vx - 120, vy - 110)], (30, 32, 44), ol=None)          # ceiling
    p.poly([(0, H), (W, H), (vx + 120, vy + 110), (vx - 120, vy + 110)], (62, 50, 46), ol=None)          # floor
    p.poly([(330, H), (950, H), (vx + 45, vy + 110), (vx - 45, vy + 110)], (100, 36, 44), ol=None)       # runner
    p.poly([(0, 0), (vx - 120, vy - 110), (vx - 120, vy + 110), (0, H)], (48, 56, 80), ol=None)          # left wall
    p.poly([(W, 0), (vx + 120, vy - 110), (vx + 120, vy + 110), (W, H)], (44, 52, 76), ol=None)          # right wall
    p.rect(vx - 120, vy - 110, vx + 120, vy + 110, (34, 38, 56), ol=None)                                # end wall
    p.rect(vx - 34, vy - 70, vx + 34, vy + 20, (130, 156, 214), ol=(40, 34, 36), w=6)                    # window
    p.line([(vx, vy - 70), (vx, vy + 20)], (40, 34, 36), 4)
    for k, (xa, xb) in enumerate(((60, 190), (300, 380), (440, 480))):          # left doors (perspective)
        ya, yb = 120 + k * 60, 640 - k * 100
        p.poly([(xa, ya), (xb, ya + 40 - k * 6), (xb, yb - 20 + k * 6), (xa, yb)], (66, 50, 44), ol=OUT, w=3)
    for k, (xa, xb) in enumerate(((1220, 1090), (980, 900), (840, 800))):
        ya, yb = 120 + k * 60, 640 - k * 100
        p.poly([(xa, ya), (xb, ya + 40 - k * 6), (xb, yb - 20 + k * 6), (xa, yb)], (66, 50, 44), ol=OUT, w=3)
    c = tuple(int(a + (b - a) * sconce) for a, b in zip((90, 80, 70), WARM))
    p.ell(1010, 230, 26, 34, tuple(int(v * 0.35) for v in WARM) if sconce > 0.5 else (30, 30, 36), ol=None)
    p.ell(1010, 230, 14, 18, c, ol=None)


def bg_abandoned_house_exterior(p, t, window=1.0):
    """Night yard: dark sky with a moon, an old two-storey house with one lit window, bare trees, a broken fence."""
    p.rect(0, 0, W, H, (18, 24, 44), ol=None)
    moon(p, 180, 110, 44)
    for k, (sx, sy) in enumerate(((420, 60), (700, 40), (980, 90), (1160, 50), (300, 160))):
        p.star(sx, sy, 4 + 1.5 * math.sin(t * 1.5 + k), (200, 210, 240))
    _floor(p, 470, (30, 40, 38), (24, 32, 30))
    p.poly([(520, 520), (760, 520), (700, 470), (580, 470)], (60, 60, 66), ol=None)                         # path
    p.rect(430, 230, 850, 480, (70, 74, 88), ol=OUT, w=3)                                                    # house
    p.poly([(400, 235), (880, 235), (640, 110)], (38, 38, 50), ol=OUT, w=3)                                  # roof
    p.rect(760, 120, 800, 190, (52, 52, 62), ol=OUT, w=3)                                                    # chimney
    _door(p, 610, 370, 670, 480, (60, 50, 46))
    for k, (x, y, lit) in enumerate(((480, 280, False), (740, 280, True), (480, 380, False), (740, 380, False))):
        col = tuple(int(a + (b - a) * window) for a, b in zip((20, 22, 32), (255, 196, 120))) if lit else (20, 22, 32)
        p.rect(x - 34, y - 34, x + 34, y + 34, col, ol=(52, 52, 62), w=5)
    p.line([(450, 260), (515, 300)], (92, 76, 62), 10)                                                       # boards
    for k in range(14):                                                                                      # fence
        x = 30 + k * 92
        if 520 < x < 760:
            continue
        p.rect(x, 540 - 12 * ((k * 7) % 3), x + 18, 640, (66, 56, 52), ol=OUT, w=2)
    for x, h_ in ((90, 330), (1170, 380)):                                                                   # trees
        p.line([(x, 640), (x + 10, 640 - h_)], (30, 28, 34), 22)
        for a in (-0.9, -0.4, 0.5, 1.0):
            p.line([(x + 6, 640 - h_ * 0.7), (x + 6 + 120 * math.sin(a), 640 - h_ * 0.7 - 90 * math.cos(a))], (30, 28, 34), 8)


def bg_forest_path(p, t, lamp=1.0):
    """Night forest: a pale dirt path winding away between dark pines, a lantern post on the left, moon behind."""
    p.rect(0, 0, W, H, (16, 22, 34), ol=None)
    moon(p, 980, 100, 36)
    _floor(p, 420, (30, 36, 36), (24, 30, 30))
    p.poly([(420, H), (860, H), (680, 420), (610, 420)], (62, 56, 52), ol=None)                               # path
    rnd = random.Random(11)
    for row, (y, sc) in enumerate(((440, 0.6), (520, 0.85), (640, 1.2))):
        for k in range(7):
            x = (k * 210 + row * 90 + rnd.uniform(-30, 30)) % (W + 200) - 100
            if 470 < x < 810 and row > 0:
                continue
            h_ = 300 * sc; col = (22 + row * 4, 36 + row * 4, 40 + row * 4)
            p.rect(x - 8 * sc, y - 60 * sc, x + 8 * sc, y, (40, 34, 34), ol=None)
            for tier in range(3):
                ty = y - 40 * sc - tier * h_ * 0.25
                p.poly([(x - (90 - tier * 22) * sc, ty), (x + (90 - tier * 22) * sc, ty), (x, ty - h_ * 0.38)], col, ol=OUT, w=2)
    p.rect(296, 300, 304, 470, (46, 40, 40), ol=None)                                                         # lantern post
    p.rect(286, 280, 314, 312, tuple(int(a + (b - a) * lamp) for a, b in zip((40, 40, 44), WARM)), ol=OUT, w=3)


def bg_old_bedroom(p, t, candle=1.0):
    """Old bedroom at night: faded wallpaper, moonlit window with curtains, iron bed (right), wardrobe (left),
    nightstand with a candle, a tall old mirror, round rug."""
    p.rect(0, 0, W, H, (62, 60, 80), ol=None)
    _floor(p, 520, (60, 48, 42), (48, 38, 34), step=140, slant=50)
    p.rect(330, 90, 520, 320, (36, 52, 96), ol=(66, 50, 42), w=8)                                             # window
    moon(p, 470, 150, 24, glow=False)
    p.line([(425, 90), (425, 320)], (66, 50, 42), 6)
    for cx in (318, 532):
        p.rect(cx - 24, 76, cx + 24, 340, (64, 44, 54), r=10, ol=OUT, w=3)
    p.rect(40, 200, 220, 560, (66, 50, 42), ol=OUT, w=3); p.line([(130, 210), (130, 550)], (20, 16, 18), 3)    # wardrobe
    p.rect(600, 160, 680, 330, (110, 90, 60), ol=OUT, w=3); p.rect(610, 170, 670, 320, (120, 130, 150), ol=None)  # mirror
    p.rect(760, 440, 850, 540, (66, 50, 42), ol=OUT, w=3)                                                     # nightstand
    p.rect(800, 400, 812, 440, (236, 226, 200), ol=None)
    fl = tuple(int(a + (b - a) * candle) for a, b in zip((60, 60, 70), (255, 200, 110)))
    p.ell(806, 392, 5, 10, fl, ol=None)
    p.rect(900, 300, 912, 560, (40, 40, 46), ol=None); p.rect(1230, 300, 1242, 560, (40, 40, 46), ol=None)     # iron bed
    for k in range(6):
        p.line([(920 + k * 55, 320), (920 + k * 55, 440)], (40, 40, 46), 4)
    p.rect(900, 440, 1250, 520, (140, 140, 150), r=10, ol=OUT, w=3); p.rect(900, 450, 1250, 520, (70, 58, 80), r=10, ol=OUT, w=3)
    p.ell(470, 600, 220, 36, (80, 50, 54), ol=OUT, w=2)


def bg_elevator(p, t, light=1.0):
    """Inside an old lift: brushed-steel walls, closed doors on the left with a button panel and a red floor display,
    a ceiling light panel, handrail on the right."""
    k = 0.35 + 0.65 * light
    c = lambda rgb: tuple(int(v * k) for v in rgb)
    p.rect(0, 0, W, H, c((84, 88, 104)), ol=None)
    p.poly([(0, 0), (W, 0), (1000, 90), (280, 90)], c((48, 50, 60)), ol=None)                                   # ceiling
    p.rect(470, 30, 810, 70, c((220, 230, 255)), ol=None)                                                       # light panel
    p.poly([(0, H), (W, H), (1000, 560), (280, 560)], c((64, 66, 76)), ol=None)                                 # floor
    p.poly([(0, 0), (280, 90), (280, 560), (0, H)], c((110, 116, 132)), ol=None)                                # left wall
    p.poly([(W, 0), (1000, 90), (1000, 560), (W, H)], c((100, 104, 120)), ol=None)                              # right wall
    for xa, xb in ((30, 140), (150, 260)):                                                                      # doors
        p.poly([(xa, 40 + xa * 0.15), (xb, 40 + xb * 0.15), (xb, 650 - xb * 0.3), (xa, 650 - xa * 0.3)], c((130, 136, 150)), ol=OUT, w=2)
    p.rect(200, 40, 260, 66, (255, 60, 50) if light > 0.2 else (60, 20, 20), ol=None)                         # display
    p.line([(1060, 420), (1240, 470)], c((170, 170, 180)), 10)                                                  # handrail


def bg_basement(p, t, bulb=1.0):
    """Basement: grey concrete walls, wooden stairs up on the right, shelves with boxes (left), a boiler, pipes,
    one bare bulb on a wire."""
    k = 0.45 + 0.55 * bulb
    c = lambda rgb: tuple(int(v * k) for v in rgb)
    p.rect(0, 0, W, H, c((70, 74, 84)), ol=None)
    _floor(p, 500, c((56, 58, 64)), c((48, 50, 56)))
    for y in (40, 60):
        p.line([(0, y), (W, y)], c((110, 86, 70)), 10)                                                          # pipes
    for k_ in range(3):                                                                                         # shelves
        y = 250 + k_ * 100; p.rect(60, y, 360, y + 10, c((82, 66, 54)), ol=OUT, w=2)
        for j in range(2):
            p.rect(90 + j * 130 + k_ * 20, y - 60, 160 + j * 130 + k_ * 20, y, c((120, 96, 70)), ol=OUT, w=2)
    for k_ in range(8):                                                                                         # stairs
        x = 900 + k_ * 40; y = 520 - k_ * 50
        p.rect(x, y, x + 200, y + 14, c((82, 66, 54)), ol=OUT, w=2)
    p.rect(1000, 330, 1120, 520, c((66, 70, 78)), r=40, ol=OUT, w=3)                                            # boiler
    p.rect(1040, 470, 1080, 480, (255, 120, 60), ol=None)
    p.line([(640, 0), (640, 150)], (20, 20, 22), 3)                                                             # bulb
    p.ell(640, 166, 14, 18, tuple(int(a + (b - a) * bulb) for a, b in zip((70, 70, 70), (255, 220, 160))), ol=OUT, w=2)


BACKGROUNDS = {"haunted_hallway": bg_haunted_hallway, "abandoned_house_exterior": bg_abandoned_house_exterior,
               "forest_path": bg_forest_path, "old_bedroom": bg_old_bedroom, "elevator": bg_elevator, "basement": bg_basement}
