"""Ready-made building blocks for a 2D scenes.py (the 2D backup of a Blender video, or a 2D video).
All coordinates are in 1280x720 drawing space; the engine scales frames to the 1080p output.

    from engine.kit import *
    from engine.scene_helpers import *

    def scene(i, t, dur):
        img, p = canvas()
        background(p, "garden", t)                                   # same place as the Blender set
        if i == 1:
            host(p, "bibi", 560, t, pose="wave")                     # feet on FLOOR_Y, ~380 px tall
            duck(p, 820, FLOOR_Y, 1.0, t, wing=flap(t))              # any kit prop or add-on
        return img

Backgrounds: bathroom, garden, classroom, pond, bedroom, beach, kitchen, park, bakery, library, rainy_street, farm
(= the kid Blender sets).
"""
import math
from engine.kit import *

FLOOR_Y = 600                      # where feet stand in every background (captions start at CAPTION_TOP = 610)
SETS = ["bathroom", "garden", "classroom", "pond", "bedroom", "beach", "kitchen", "park", "bakery", "library", "rainy_street", "farm",
        "haunted_hallway", "abandoned_house_exterior", "forest_path", "old_bedroom", "elevator", "basement"]  # last 6: horror


# ---------------------------------------------------------------- motion
def ease(k):
    """0..1 -> 0..1 smooth start and stop."""
    k = min(1.0, max(0.0, k)); return k * k * (3 - 2 * k)


def slide(t, t0, t1, a, b):
    """Value moving from a (at t0) to b (at t1), eased; holds before/after. E.g. x = slide(t, 0, 2.4, 1100, 800)."""
    return a + (b - a) * ease((t - t0) / max(1e-6, t1 - t0))


def bob(t, amp=4.0, hz=0.7, ph=0.0):
    """Gentle up/down offset in px (add to y)."""
    return amp * math.sin(2 * math.pi * hz * t + ph)


def hop(t, h=40.0, rate=1.5):
    """Hop height in px (>= 0): subtract from y. rate = hops per second."""
    return h * abs(math.sin(math.pi * rate * t))


def wave(t, amp=1.0, hz=2.0):
    """-amp..amp, for waving paws / wings."""
    return amp * math.sin(2 * math.pi * hz * t)


def flap(t, hz=2.5):
    """0..1 wing lift (e.g. duck(wing=flap(t)))."""
    return 0.5 + 0.5 * math.sin(2 * math.pi * hz * t)


def blink(t, open_eyes="open"):
    """Eyes value that blinks every 3.3 s: blink(t) -> "open" or "closed"."""
    return "closed" if (t % 3.3) < 0.13 else open_eyes


# ---------------------------------------------------------------- hosts
# host module -> (top, bottom) of the drawing relative to the head centre at s=1 (measured)
HOST_BOX = {"bibi": (-223, 300), "hoot": (-126, 289), "pip": (-146, 274), "luna": (-164, 264), "tilly": (-151, 288),
            "horror_host": (-78, 330)}
POSES = ["idle", "wave", "cheer", "point", "point_left", "show_paws", "hold", "think", "hug", "shrug",
         "hold_torch", "gasp", "freeze", "look_around"]


def _host_fn(name):
    import importlib
    return getattr(importlib.import_module(f"engine.characters.{name}"), name)


def pose_arms(pose, x, feet, height, t=0.0):
    """Hand positions for a pose of a host centred on x, standing on feet, `height` px tall -> arms dict or None."""
    H_, m = height, feet - 0.42 * height                        # m ~ chest height
    sh = 0.012 * H_ * math.sin(2 * math.pi * 3 * t)              # little shake
    if pose == "wave":
        return {"right": (x + 0.33 * H_, m - 0.30 * H_ + 0.03 * H_ * math.sin(2 * math.pi * 2 * t))}
    if pose == "cheer":
        b = 0.02 * H_ * math.sin(2 * math.pi * 2.4 * t)
        return {"left": (x - 0.30 * H_, m - 0.33 * H_ + b), "right": (x + 0.30 * H_, m - 0.33 * H_ - b)}
    if pose == "point":
        return {"right": (x + 0.38 * H_, m - 0.06 * H_)}
    if pose == "point_left":
        return {"left": (x - 0.38 * H_, m - 0.06 * H_)}
    if pose == "show_paws":
        return {"left": (x - 0.14 * H_, m - 0.10 * H_ + sh), "right": (x + 0.14 * H_, m - 0.10 * H_ - sh), "front": True}
    if pose == "hold":
        return {"left": (x - 0.11 * H_, m + 0.04 * H_), "right": (x + 0.11 * H_, m + 0.04 * H_), "front": True}
    if pose == "think":
        return {"right": (x + 0.09 * H_, m - 0.02 * H_), "front": True}
    if pose == "hug":
        return {"left": (x - 0.06 * H_, m + 0.08 * H_), "right": (x + 0.06 * H_, m + 0.08 * H_), "front": True}
    if pose == "hold_torch":   # horror: torch held out forward-right at chest height
        return {"right": (x + 0.30 * H_, m - 0.02 * H_ + sh * 0.3)}
    if pose == "gasp":         # hands up to the chest
        return {"left": (x - 0.06 * H_, m - 0.06 * H_), "right": (x + 0.07 * H_, m - 0.04 * H_), "front": True}
    if pose == "freeze":       # stiff, torch low and forward, tiny tremble
        return {"right": (x + 0.22 * H_ + sh * 0.4, m + 0.12 * H_), "left": (x - 0.17 * H_, m + 0.20 * H_)}
    if pose == "look_around":  # torch swinging slowly side to side
        return {"right": (x + 0.30 * H_ * math.cos(0.6 * math.sin(2 * math.pi * 0.2 * t)), m - 0.02 * H_)}
    if pose == "shrug":
        return {"left": (x - 0.30 * H_, m - 0.04 * H_), "right": (x + 0.30 * H_, m - 0.04 * H_)}
    return None                                                 # idle: the host's own resting arms


def host(p, name, x, t, feet=FLOOR_Y, height=380, pose="idle", arms=None, eyes=None, lift=0.0, **kw):
    """Draw a channel host (bibi | hoot | pip | luna | tilly | horror_host) standing on `feet` at x, `height` px tall.
    pose: idle | wave | cheer | point | point_left | show_paws | hold | think | hug | shrug (or pass arms= yourself).
    eyes defaults to a blink; lift raises the whole host (hops). Extra keywords go to the host function
    (mouth=..., ears=..., look=..., blanket=..., binoculars=...; see engine/API.md).
    Returns dict(head=(x, y), s=scale, hands=arms dict) so props can be placed at the paws."""
    top, bottom = HOST_BOX[name]
    s = height / (bottom - top)
    hy = feet - bottom * s - lift
    a = arms if arms is not None else pose_arms(pose, x, feet - lift, height, t)
    default_eyes = "sleepy" if name == "luna" else "open"
    e = eyes or blink(t, default_eyes)
    if name == "luna" and e == "closed" and eyes is None and default_eyes == "sleepy":
        e = "sleepy"                                             # Luna's eyes are already half-closed
    _host_fn(name)(p, x, hy, s, t, eyes=e, arms=a, **kw)
    return {"head": (x, hy), "s": s, "hands": a or {}}


def place(p, name, x, y, s=1.0, t=0.0, **kw):
    """Draw any add-on (or kit prop with the same (p, x, y, s, t) signature) by name: place(p, "duck", 820, FLOOR_Y)."""
    import engine.kit as K
    return getattr(K, name)(p, x, y, s=s, t=t, **kw)


# ---------------------------------------------------------------- backgrounds (match assets/blender/sets/*.blend)
HORROR_BG = {"haunted_hallway", "abandoned_house_exterior", "forest_path", "old_bedroom", "elevator", "basement"}
def background(p, set_name, t, **kw):
    """Draw one of the sets: bathroom | garden | classroom | pond | bedroom | beach | kitchen | park | bakery | library | rainy_street | farm, or a horror set (engine/horror_scenes.py):
    haunted_hallway | abandoned_house_exterior | forest_path | old_bedroom | elevator | basement."""
    if set_name in HORROR_BG:
        import engine.horror_scenes as HS
        return HS.BACKGROUNDS[set_name](p, t, **kw)
    return {"bathroom": bg_bathroom, "garden": bg_garden, "classroom": bg_classroom, "pond": bg_pond,
            "bedroom": bg_bedroom, "beach": bg_beach, "kitchen": bg_kitchen, "park": bg_park,
            "bakery": bg_bakery, "library": bg_library, "rainy_street": bg_rainy_street, "farm": bg_farm}[set_name](p, t, **kw)


def _floor(p, top, col, line_col, step=None, slant=0):
    p.rect(0, top, W, H, col, ol=None)
    p.line([(0, top), (W, top)], line_col, 4)
    if step:
        for i in range(-200, W + 200, step):
            p.line([(i, top), (i - slant, H)], line_col, 3)


def _clouds(p, t, pts=((230, 95), (640, 60), (980, 120))):
    for cx, cy in pts:
        dx = 12 * math.sin(t * 0.5 + cx)
        p.ell(cx + dx, cy, 70, 26, (255, 255, 255), ol=None); p.ell(cx + dx + 35, cy - 16, 42, 26, (255, 255, 255), ol=None)


def _rug(p, cx, cy, rx, ry, col, inner=None):
    p.ell(cx, cy, rx, ry, col, ol=None)
    if inner:
        p.ell(cx, cy, rx * 0.72, ry * 0.68, inner, ol=None)


def bg_bathroom(p, t, towel_on_rail=True):
    """Tiled light-blue bathroom: round mirror, white vanity with basin/tap/soap/cup (right), towel rail (left), pink rug."""
    bathroom(p, t=t)
    _floor(p, 540, (238, 236, 246), (222, 218, 236), step=110, slant=-60)
    p.rect(0, 528, W, 546, (255, 255, 255), w=3)                                  # skirting
    p.ell(880, 150, 98, 98, (226, 236, 244), w=8); p.ell(880, 150, 80, 80, (214, 240, 252), ol=None)   # mirror
    p.line([(830, 110), (860, 80)], (255, 255, 255), 8)
    p.rect(730, 330, 1060, 540, (255, 255, 255), r=10, w=4)                       # vanity
    p.line([(895, 360), (895, 530)], (210, 216, 228), 3)
    for kx in (870, 920):
        p.ell(kx, 440, 6, 6, (120, 170, 220), ol=None)
    p.rect(720, 316, 1070, 336, (250, 250, 255), r=6, w=4)                        # top
    p.ell(880, 318, 90, 12, (214, 236, 246), w=3)                                 # basin
    p.rect(874, 270, 886, 318, (196, 204, 214), r=4, w=3); p.rect(856, 268, 890, 280, (196, 204, 214), r=5, w=3)
    p.rect(772, 262, 806, 316, (255, 150, 200), r=10, w=3); p.rect(784, 246, 794, 262, (255, 255, 255), w=2.5)   # soap
    p.rect(980, 276, 1012, 316, (255, 200, 90), r=6, w=3)                         # cup + brush
    p.line([(1000, 276), (1012, 236)], (120, 180, 240), 5)
    if towel_on_rail:
        p.line([(180, 205), (330, 205)], (190, 200, 210), 8)
        towel(p, 205, 210, 305, 360)
    _rug(p, 520, 600, 190, 34, (255, 182, 206))


def bg_garden(p, t, mud=True, sky=None):
    """Sunny garden (kit.garden): sun, clouds, white fence, bushes, flowers; brown mud patch on the right (mud=False hides it).
    sky=(r,g,b) repaints the sky (e.g. (190, 206, 226) for a rainy day; add rain(p, t) / rain_cloud(...) yourself)."""
    garden(p, t)
    if sky:
        p.rect(0, 0, W, 330, sky, ol=None)
    for bx, by, r in [(140, 470, 70), (420, 474, 60), (900, 470, 75), (1160, 472, 62)]:   # bushes along the fence
        p.ell(bx, by, r * 1.3, r * 0.75, (120, 196, 100), w=4); p.ell(bx - r * 0.4, by - r * 0.35, r * 0.5, r * 0.3, (150, 214, 126), ol=None)
    if mud:
        p.ell(1000, 590, 150, 26, MUD, w=4); p.ell(970, 584, 50, 7, (175, 130, 95), ol=None)


def bg_classroom(p, t):
    """Classroom: green chalkboard (chalk sun, triangle, square, 3 dots), bunting, bookshelf (left), desk with apple,
    books and globe (right), round rainbow rug."""
    p.rect(0, 0, W, H, (255, 240, 214), ol=None)
    p.rect(0, 380, W, 520, (200, 232, 210), ol=None); p.line([(0, 380), (W, 380)], (255, 255, 255), 8)   # dado
    _floor(p, 520, (236, 200, 150), (218, 180, 130), step=170, slant=50)
    for k in range(17):                                                           # bunting
        x0 = k * 80; c = [(255, 140, 140), (255, 205, 90), (130, 205, 130), (120, 175, 240), (200, 155, 240)][k % 5]
        p.poly([(x0, 18 + 6 * math.sin(k)), (x0 + 60, 18 + 6 * math.sin(k + 1)), (x0 + 30, 64)], c, w=3)
    p.line([(0, 18), (W, 18)], INK, 3)
    p.rect(450, 80, 830, 290, (170, 122, 86), r=12, w=4); p.rect(466, 96, 814, 274, (62, 120, 92), r=6, w=3)   # board
    sun_c = (255, 240, 170)
    p.ell(540, 160, 26, 26, (62, 120, 92), ol=sun_c, w=4)
    for a in range(8):
        r = math.radians(a * 45); p.line([(540 + 34 * math.cos(r), 160 + 34 * math.sin(r)), (540 + 46 * math.cos(r), 160 + 46 * math.sin(r))], sun_c, 4)
    p.poly([(640, 125), (600, 195), (680, 195)], (62, 120, 92), ol=(255, 255, 255), w=4)
    p.rect(718, 130, 778, 190, (62, 120, 92), ol=(255, 255, 255), w=4)
    for k in range(3):
        p.ell(510 + k * 30, 240, 6, 6, (255, 255, 255), ol=None)
    p.rect(40, 170, 250, 540, WOOD, r=8, w=4)                                     # bookshelf
    for sy in (290, 410):
        p.rect(50, sy, 240, sy + 12, (190, 136, 92), w=3)
    for row, by in enumerate((290, 410, 528)):
        for k in range(6):
            c = BLOCK_COLS[(k + row) % 5]; p.rect(58 + k * 30, by - 90 + (k % 2) * 8, 82 + k * 30, by, c, r=4, w=2.5)
    p.rect(940, 400, 1220, 420, WOOD, r=6, w=4)                                   # desk
    for lx in (960, 1196):
        p.rect(lx - 8, 420, lx + 8, 560, (190, 136, 92), w=3)
    p.ell(990, 384, 18, 17, (240, 80, 80), w=3); p.line([(990, 368), (994, 356)], (120, 90, 60), 3)   # apple
    p.rect(1050, 372, 1130, 400, (200, 155, 240), r=4, w=3); p.rect(1056, 356, 1124, 374, (120, 175, 240), r=4, w=3)
    p.ell(1175, 340, 34, 34, (120, 175, 240), w=3); p.ell(1165, 332, 14, 18, (130, 205, 130), ol=None)   # globe
    p.rect(1170, 374, 1180, 400, (190, 136, 92), w=2)
    for k, c in enumerate([(255, 214, 120), (255, 160, 170), (150, 200, 240)]):   # rug
        p.ell(640, 610, 300 - k * 70, 48 - k * 11, c, ol=None)


def bg_pond(p, t):
    """Farm pond: sky, sun, round trees, red barn (left), white fence, grass, blue pond with lily pads and stones."""
    p.rect(0, 0, W, H, (176, 222, 255), ol=None)
    sun(p, 900, 70, t, r=38); _clouds(p, t, ((180, 90), (560, 60)))
    for x, s in [(60, 1.5), (1010, 1.4), (1140, 1.7)]:
        round_tree(p, x, 420, s)
    p.rect(150, 230, 330, 420, (220, 70, 70), w=4)                                # barn
    p.poly([(135, 236), (240, 160), (345, 236)], (180, 60, 60), w=4)
    p.rect(205, 320, 275, 420, (250, 250, 250), w=3); p.line([(205, 320), (275, 420)], (220, 70, 70), 4); p.line([(275, 320), (205, 420)], (220, 70, 70), 4)
    p.ell(240, 210, 12, 12, (255, 255, 255), w=3)
    for fx in range(-20, W + 40, 70):                                             # fence
        p.rect(fx, 360, fx + 36, 460, (255, 255, 255), r=10, w=3.5)
    p.rect(-10, 392, W + 10, 408, (255, 255, 255), w=3.5)
    p.rect(-10, 450, W + 10, H + 10, (140, 214, 120), ol=None); p.line([(-10, 450), (W + 10, 450)], (110, 186, 95), 5)
    p.ell(760, 590, 330, 52, (130, 200, 245), ol=(150, 150, 160), w=10)            # pond with stone rim
    p.ell(700, 580, 120, 14, (180, 225, 255), ol=None)
    for lx, ly in [(620, 590), (800, 600), (930, 585)]:
        p.ell(lx, ly, 28, 9, (110, 190, 110), w=2.5)
    p.ell(805, 594, 8, 6, (255, 170, 200), ol=None)
    for k, fx in enumerate([60, 330, 1180]):
        flower(p, fx, 600 - (k % 2) * 30, 0.8, [(255, 140, 170), (255, 210, 80), (190, 150, 255)][k % 3], 4 * math.sin(t * 2 + k))


def bg_bedroom(p, t, lamp_on=1.0):
    """Night bedroom: lavender wall, window with moon and stars (curtains), pink bed (right), nightstand with lamp, rug."""
    p.rect(0, 0, W, H, (156, 150, 206), ol=None)
    for k, (sx, sy) in enumerate([(120, 90), (720, 60), (1180, 120), (330, 250)]):    # wall stars
        p.star(sx, sy, 9, (255, 226, 130), rot=10 * math.sin(t + k))
    _floor(p, 540, (204, 140, 110), (184, 122, 96), step=150, slant=40)
    p.rect(330, 70, 600, 300, (40, 50, 110), r=6, w=8)                             # window
    p.line([(465, 70), (465, 300)], (240, 236, 250), 8); p.line([(330, 185), (600, 185)], (240, 236, 250), 8)
    p.ell(540, 130, 30, 30, (255, 240, 170), ol=None); p.ell(556, 120, 26, 26, (40, 50, 110), ol=None)   # moon
    for k, (sx, sy) in enumerate([(370, 110), (420, 240), (520, 250), (570, 210), (390, 160)]):
        p.star(sx, sy, 6 + 2 * math.sin(t * 2 + k), (255, 240, 170))
    p.line([(300, 60), (630, 60)], (120, 100, 160), 8)
    for cx in (300, 600):
        p.rect(cx - 22, 56, cx + 22, 320, (186, 150, 216), r=10, w=4)
    p.rect(700, 430, 820, 545, (176, 130, 104), r=10, w=4); p.rect(712, 470, 808, 505, (196, 150, 120), r=6, w=3)   # nightstand
    p.rect(752, 380, 768, 430, (210, 200, 230), r=4, w=3)
    p.poly([(728, 384), (742, 340), (778, 340), (792, 384)], lerp_col((150, 140, 190), LAMP, lamp_on), w=4)
    p.rect(860, 300, 1010, 520, (236, 160, 186), r=18, w=4)                       # headboard
    p.rect(880, 430, 1240, 560, (240, 182, 204), r=14, w=4)                       # bed
    p.rect(900, 410, 1240, 520, (126, 120, 196), r=14, w=4)                       # quilt
    for k in range(3):
        p.line([(960 + k * 90, 414), (960 + k * 90, 516)], (110, 104, 176), 4)
    p.rect(900, 396, 1000, 436, (255, 255, 255), r=16, w=3)                       # pillow
    _rug(p, 470, 610, 230, 36, (170, 160, 220), (190, 182, 232))


def bg_beach(p, t):
    """Sunny beach: sea with waves, sand, palm tree (left), rocks (right), red bucket and spade."""
    sea(p, t, top=400)
    p.rect(0, 470, W, H, (246, 226, 176), ol=None)                                 # sand
    p.ell(640, 470, 760, 26, (236, 210, 156), ol=None)
    for k in range(5):
        xx = 180 + k * 240 + 20 * math.sin(t * 0.8 + k)
        p.ell(xx, 474, 60, 8, (255, 255, 255), ol=None)
    tx0, ty0 = 170, 600                                                           # palm
    pts = [(tx0 + 40 * k / 6 + 25 * math.sin(k / 6 * 2.5), ty0 - 380 * k / 6) for k in range(7)]
    p.line(pts, INK, 40); p.line(pts, (190, 140, 96), 30)
    cx, cy = pts[-1]
    for a in (-160, -120, -60, -20, 20, 200):
        r = math.radians(a + 4 * math.sin(t * 1.2)); ex, ey = cx + 150 * math.cos(r), cy + 70 * math.sin(r) + 40
        p.rell((cx + ex) / 2, (cy + ey) / 2, 80, 22, math.degrees(math.atan2(ey - cy, ex - cx)), (110, 190, 100), w=4)
    p.ell(cx - 12, cy + 14, 13, 13, (150, 100, 70), w=3); p.ell(cx + 12, cy + 16, 13, 13, (150, 100, 70), w=3)
    for rx, ry, r in [(1080, 520, 70), (1170, 530, 54)]:                           # rocks
        p.ell(rx, ry, r * 1.3, r * 0.8, (176, 196, 214), w=4); p.ell(rx - r * 0.4, ry - r * 0.3, r * 0.4, r * 0.2, (206, 222, 236), ol=None)
    p.rect(930, 560, 990, 610, (240, 80, 80), r=8, w=4); p.arc(960, 562, 30, 22, 180, 360, INK, 4)   # bucket
    p.line([(1000, 600), (1030, 520)], (255, 200, 90), 6)
    for sx, sy in [(400, 640), (760, 660)]:
        p.star(sx, sy, 12, (255, 170, 120))


def bg_kitchen(p, t, jar=True):
    """Kitchen (3D set "kitchen"): peach wall, mint cabinets + worktop with a cookie jar and fruit bowl (left), window,
    round table with a yellow dotted cloth (centre right), white fridge (right), tiled floor. jar=False hides the jar."""
    kitchen(p, t)
    _floor(p, 560, (250, 236, 210), (226, 204, 176), step=120, slant=-40)
    p.rect(0, 380, 560, 410, (250, 246, 236), w=4)                                # worktop
    for k in range(4):                                                            # low cabinets
        x0 = 10 + k * 137; p.rect(x0, 410, x0 + 130, 560, (140, 206, 190), r=6, w=4)
        p.ell(x0 + 105, 450, 7, 7, (255, 200, 90), ol=None)
    if jar:
        p.rect(110, 300, 190, 380, (190, 230, 245), r=12, w=4); p.rect(104, 290, 196, 306, (240, 120, 130), r=6, w=3)
        for k in range(3):
            p.ell(132 + k * 18, 352 - k * 10, 14, 14, (214, 160, 96), w=2)
    p.ell(330, 372, 60, 16, (120, 175, 240), w=4)                                 # fruit bowl
    for dx in (-22, 22):
        p.ell(330 + dx, 352, 20, 19, (232, 70, 70), w=3)
    p.rect(1050, 150, 1250, 590, (250, 250, 255), r=26, w=5)                      # fridge
    p.line([(1050, 330), (1250, 330)], (200, 210, 225), 4)
    for y0, y1 in ((200, 290), (370, 470)):
        p.rect(1070, y0, 1084, y1, (200, 210, 225), r=6, w=2)
    p.star(1180, 230, 18, (200, 155, 240)); p.star(1210, 400, 16, (255, 200, 90))
    p.ell(780, 470, 190, 36, (214, 164, 112), w=4); p.ell(780, 462, 170, 26, (255, 214, 120), ol=None)   # table
    for k in range(6):
        p.ell(680 + k * 40, 462 + 6 * math.sin(k), 7, 4, (255, 255, 255), ol=None)
    p.rect(768, 500, 792, 600, (214, 164, 112), w=3)


def bg_park(p, t):
    """Park (3D set "park"): sunny sky, round trees, slide (left), swings (right), bench, winding path, sandbox."""
    p.rect(0, 0, W, H, (170, 222, 255), ol=None)
    sun(p, 330, 90, t, r=40); _clouds(p, t, ((620, 80), (900, 110)))
    p.ell(300, 520, 520, 150, (132, 206, 120), ol=None); p.ell(1000, 530, 560, 170, (118, 194, 108), ol=None)
    for x, s in [(120, 1.6), (560, 1.3), (1150, 1.7)]:
        round_tree(p, x, 470, s)
    p.rect(0, 470, W, H, (140, 214, 120), ol=None); p.line([(0, 470), (W, 470)], (110, 186, 95), 5)
    p.poly([(600, 470), (680, 470), (760, H), (520, H)], (236, 214, 170), ol=None)   # path
    p.rect(520, 440, 760, 456, (200, 140, 96), r=4, w=3); p.rect(520, 404, 760, 420, (200, 140, 96), r=4, w=3)   # bench
    for bx in (540, 740):
        p.rect(bx - 5, 456, bx + 5, 490, (110, 170, 235), w=2)
    place(p, "play_slide", 60, FLOOR_Y, 0.9, t)
    p.line([(900, 600), (950, 300), (1000, 600)], (110, 170, 235), 10); p.line([(1160, 600), (1210, 300), (1260, 600)], (110, 170, 235), 10)
    p.line([(950, 300), (1210, 300)], (240, 120, 130), 10)                        # swings
    for k, sx in enumerate((1020, 1130)):
        sw = 10 * math.sin(t * 1.4 + k)
        p.line([(sx - 22, 302), (sx - 22 + sw, 500)], INK, 3); p.line([(sx + 22, 302), (sx + 22 + sw, 500)], INK, 3)
        p.rect(sx - 34 + sw, 496, sx + 34 + sw, 508, (240, 120, 130), r=4, w=3)
    p.rect(860, 620, 1100, 668, (255, 170, 120), r=8, w=4); p.rect(872, 628, 1088, 660, (246, 224, 172), ol=None)   # sandbox
    for k, fx in enumerate([40, 470, 820]):
        flower(p, fx, 640 - (k % 2) * 20, 0.7, (255, 140, 170), 4 * math.sin(t * 2 + k))


def bg_bakery(p, t):
    """Bakery (3D set "bakery"): pink wall, striped awning, bread shelves (right), counter with cupcakes and a cake (left), oven."""
    p.rect(0, 0, W, H, (255, 222, 230), ol=None)
    for k in range(17):
        p.rect(k * 80, 0, k * 80 + 80, 36, (240, 120, 140) if k % 2 else (255, 240, 200), ol=None)
    _floor(p, 540, (240, 226, 206), (220, 200, 176), step=110, slant=-50)
    for y in (120, 230, 340):
        p.rect(660, y, 1140, y + 14, (196, 140, 96), r=4, w=3)
        for k in range(5):
            p.ell(710 + k * 95, y - 16, 38, 20, (220, 160, 90), w=3)
    p.rect(40, 360, 600, 540, (255, 250, 240), r=10, w=4); p.rect(40, 410, 600, 432, (240, 120, 140), ol=None)
    for k in range(4):
        x = 100 + k * 90; p.rect(x - 24, 326, x + 24, 360, (140, 200, 240), w=3); p.ell(x, 320, 30, 20, (255, 200, 220), w=3)
        p.ell(x, 300, 7, 7, (230, 60, 70), ol=None)
    p.rect(450, 300, 560, 360, (255, 200, 220), r=8, w=3); p.ell(505, 290, 9, 9, (230, 60, 70), ol=None)
    p.rect(1120, 380, 1270, 560, (200, 120, 90), r=24, w=4); p.ell(1195, 470, 48, 36, (255, 190, 110), ol=None)


def bg_library(p, t):
    """Library (3D set "library"): mint wall, three tall colourful bookcases, blue/yellow rug, armchair (right), table + globe (left)."""
    p.rect(0, 0, W, H, (214, 232, 214), ol=None)
    _floor(p, 540, (236, 206, 160), (218, 180, 130), step=170, slant=50)
    cols = [(240, 110, 110), (255, 200, 90), (120, 175, 240), (130, 205, 130), (200, 155, 240), (255, 160, 190)]
    for b, x0 in enumerate((60, 470, 880)):
        p.rect(x0, 70, x0 + 330, 540, (170, 118, 80), r=8, w=4)
        for r_, y in enumerate((170, 280, 390, 500)):
            p.rect(x0 + 10, y, x0 + 320, y + 10, (150, 100, 66), ol=None)
            for j in range(9):
                p.rect(x0 + 18 + j * 33, y - 80 + (j % 3) * 8, x0 + 44 + j * 33, y, cols[(j + r_ + b) % 6], r=3, w=2)
    p.ell(560, 640, 330, 52, (150, 190, 240), ol=None); p.ell(560, 640, 220, 32, (255, 214, 120), ol=None)
    p.rect(1010, 440, 1230, 580, (240, 130, 120), r=30, w=4); p.rect(1010, 360, 1230, 470, (240, 130, 120), r=30, w=4)
    p.rect(60, 470, 300, 488, (170, 118, 80), r=4, w=3); p.rect(80, 488, 96, 590, (170, 118, 80), w=2); p.rect(264, 488, 280, 590, (170, 118, 80), w=2)
    p.ell(240, 430, 34, 34, (110, 180, 240), w=3); p.ell(230, 424, 14, 16, (130, 205, 110), ol=None)


def bg_rainy_street(p, t, rain_on=True):
    """Rainy street (3D set "rainy_street"): soft grey-blue sky, a row of bright houses with lit windows, street lamps,
    pavement with puddles, gentle rain (rain_on=False stops it)."""
    p.rect(0, 0, W, H, (196, 214, 236), ol=None)
    _clouds(p, t, ((200, 60), (640, 40), (1060, 70)))
    for i, (x, c) in enumerate(zip((0, 260, 520, 780, 1040), ((255, 196, 170), (170, 214, 240), (255, 226, 150), (190, 226, 180), (220, 190, 240)))):
        top = 150 + 30 * (i % 2)
        p.rect(x + 6, top, x + 250, 470, c, w=4); p.poly([(x - 4, top), (x + 128, top - 70), (x + 260, top)], (110, 120, 160), w=4)
        p.rect(x + 100, 380, x + 156, 470, (150, 100, 80), w=3)
        for wx in (x + 40, x + 176):
            p.rect(wx, 250, wx + 46, 300, (255, 240, 190), w=3)
    _floor(p, 470, (214, 216, 226), (190, 194, 208), step=120, slant=-40)
    for lx in (230, 1000):
        p.rect(lx - 5, 230, lx + 5, 600, (90, 110, 150), w=2); p.ell(lx, 222, 18, 20, (255, 236, 170), w=3)
    for px_, py, r in ((420, 640, 120), (980, 600, 90)):
        p.ell(px_, py, r, r * 0.18, (170, 205, 240), w=3)
    if rain_on:
        rain(p, t, y1=600, n=50)


def bg_farm(p, t):
    """Farm (3D set "farm"): sunny sky, green hills, big red barn (left), wooden fence, hay bales, water trough, crop rows."""
    p.rect(0, 0, W, H, (176, 222, 255), ol=None)
    sun(p, 960, 80, t, r=38); _clouds(p, t, ((300, 70), (700, 100)))
    p.ell(300, 470, 560, 140, (132, 206, 120), ol=None); p.ell(1050, 480, 520, 160, (118, 194, 108), ol=None)
    for k in range(5):
        p.rect(700, 330 + k * 22, 1280, 340 + k * 22, (120, 190, 90), ol=None)
    round_tree(p, 1180, 420, 1.6)
    p.rect(80, 180, 420, 460, (222, 92, 84), w=4); p.poly([(60, 186), (250, 80), (440, 186)], (150, 80, 80), w=4)
    p.rect(190, 300, 310, 460, (255, 250, 240), w=3); p.line([(190, 300), (310, 460)], (222, 92, 84), 4); p.line([(310, 300), (190, 460)], (222, 92, 84), 4)
    p.rect(-10, 450, W + 10, H + 10, (150, 214, 110), ol=None); p.line([(-10, 450), (W + 10, 450)], (110, 186, 95), 5)
    for fx in range(-20, W + 40, 90):
        p.rect(fx, 400, fx + 14, 480, (200, 150, 100), w=2)
    for fy in (420, 455):
        p.rect(-10, fy, W + 10, fy + 10, (200, 150, 100), w=2)
    for hx in (820, 940):
        p.ell(hx, 520, 70, 60, (240, 206, 110), w=4); p.ell(hx - 30, 520, 30, 50, (226, 186, 90), ol=None)
    p.rect(470, 540, 640, 590, (150, 160, 180), r=8, w=4); p.rect(480, 540, 630, 552, (130, 200, 240), ol=None)
