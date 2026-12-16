"""Shared drawing kit: canvas constants, palette, the Pen (2x supersampled vector drawing) and reusable props.

Every scene is drawn at W*SS x H*SS and downscaled by the engine, so always draw in 1x coordinates through Pen.
"""
import math
from PIL import Image, ImageDraw, ImageFont

W, H, SS, FPS = 1280, 720, 2, 24      # W, H = drawing coordinate space (scenes, hosts, props); never change
OUT_W, OUT_H = 1920, 1080              # output video resolution (1080p); frames are scaled to this
FONT = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
CAPTION_TOP = 610  # keep faces and key action above this y: the caption box lives below it


def canvas(color=(255, 255, 255)):
    img = Image.new("RGB", (W * SS, H * SS), color)
    return img, Pen(img)


def font(size):
    return ImageFont.truetype(FONT, int(size * SS))


def text(img, x, y, s, size=40, fill=None):
    ImageDraw.Draw(img).text((x * SS, y * SS), s, font=font(size), fill=fill or INK)


# ---------- palette ----------
INK = (58, 46, 74); FUR = (246, 241, 252); FUR_SH = (226, 216, 242); PINK = (255, 168, 196)
PJ = (106, 164, 222); PJ_DOT = (236, 245, 255); TOOTH = (255, 255, 255); MOUTH = (150, 50, 80)
TONGUE = (255, 120, 150); BRUSH = (255, 120, 90); BRISTLE = (120, 220, 235); PASTE = (140, 235, 200)


class Pen:
    def __init__(self, img):
        self.d = ImageDraw.Draw(img)

    def ell(self, cx, cy, rx, ry, fill, ol=INK, w=4):
        self.d.ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], fill=fill,
                       outline=ol, width=int(w * SS) if ol else 0)

    def rell(self, cx, cy, rx, ry, ang, fill, ol=INK, w=4):
        a = math.radians(ang); pts = []
        for i in range(48):
            t = 2 * math.pi * i / 48; x, y = rx * math.cos(t), ry * math.sin(t)
            pts.append(((cx + x * math.cos(a) - y * math.sin(a)) * SS, (cy + x * math.sin(a) + y * math.cos(a)) * SS))
        self.d.polygon(pts, fill=fill, outline=ol, width=int(w * SS) if ol else 0)

    def rect(self, x0, y0, x1, y1, fill, r=0, ol=INK, w=4):
        self.d.rounded_rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], radius=r * SS, fill=fill,
                                 outline=ol, width=int(w * SS) if ol else 0)

    def line(self, pts, fill=INK, w=4):
        self.d.line([(x * SS, y * SS) for x, y in pts], fill=fill, width=int(w * SS), joint="curve")
        for x, y in (pts[0], pts[-1]):
            self.d.ellipse([(x - w / 2) * SS, (y - w / 2) * SS, (x + w / 2) * SS, (y + w / 2) * SS], fill=fill)

    def poly(self, pts, fill, ol=INK, w=4):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill, outline=ol, width=int(w * SS) if ol else 0)

    def arc(self, cx, cy, rx, ry, a0, a1, fill=INK, w=4):
        self.d.arc([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], a0, a1, fill=fill, width=int(w * SS))

    def star(self, cx, cy, r, fill, rot=0):
        pts = []
        for i in range(8):
            rr = r if i % 2 == 0 else r * 0.32
            a = math.radians(rot + i * 45)
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        self.poly(pts, fill, ol=None)



# ---------- props ----------
def toothbrush(p, hx, hy, tx, ty, s, paste=False):
    """Handle from the hand (hx,hy) to the brush head at (tx,ty)."""
    p.line([(hx, hy), (tx, ty)], INK, 15 * s); p.line([(hx, hy), (tx, ty)], BRUSH, 9 * s)
    ang = math.degrees(math.atan2(ty - hy, tx - hx))
    p.rell(tx, ty, 20 * s, 9 * s, ang, BRISTLE, w=3)
    if paste:
        a = math.radians(ang - 90)
        p.ell(tx + 11 * s * math.cos(a), ty + 11 * s * math.sin(a), 7 * s, 6 * s, PASTE, w=2.5)


# ---------- backgrounds ----------
def sun(p, cx, cy, t, r=46):
    for i in range(12):
        a = math.radians(i * 30 + t * 20)
        p.line([(cx + (r + 10) * math.cos(a), cy + (r + 10) * math.sin(a)),
                (cx + (r + 28) * math.cos(a), cy + (r + 28) * math.sin(a))], (255, 196, 60), 7)
    p.ell(cx, cy, r, r, (255, 214, 80), ol=(240, 170, 40), w=4)
    p.ell(cx - 14, cy - 6, 5, 6, INK, ol=None); p.ell(cx + 14, cy - 6, 5, 6, INK, ol=None)
    p.arc(cx, cy + 6, 16, 12, 20, 160, INK, 4)


def bedroom(p, night, t):
    wall = (255, 236, 200) if not night else (90, 92, 160)
    p.rect(0, 0, W, H, wall, ol=None)
    p.rect(0, 560, W, H, (230, 190, 140) if not night else (70, 66, 120), ol=None)
    for i in range(0, W, 160):  # floor boards
        p.line([(i, 560), (i, H)], (215, 172, 122) if not night else (60, 56, 105), 3)
    # window
    sky = (150, 210, 255) if not night else (30, 40, 95)
    p.rect(860, 90, 1160, 340, sky, r=18, w=8)
    if not night:
        sun(p, 1060, 170, t)
        p.ell(940, 270, 50, 22, (255, 255, 255), ol=None); p.ell(975, 255, 34, 22, (255, 255, 255), ol=None)
    else:
        p.ell(1070, 170, 42, 42, (255, 240, 170), ol=None); p.ell(1092, 158, 36, 36, sky, ol=None)
        for k, (sx, sy) in enumerate([(910, 140), (960, 250), (1120, 280), (1010, 125), (900, 300)]):
            p.star(sx, sy, 10 + 3 * math.sin(t * 3 + k), (255, 240, 170), rot=t * 10)
    p.line([(1010, 90), (1010, 340)], INK, 8); p.line([(860, 215), (1160, 215)], INK, 8)
    # curtains
    p.rect(830, 70, 880, 370, (255, 140, 160), r=12, w=4); p.rect(1140, 70, 1190, 370, (255, 140, 160), r=12, w=4)


def bed(p):
    p.rect(150, 300, 200, 600, (190, 120, 80), r=12)  # headboard post
    p.rect(160, 330, 700, 560, (210, 140, 95), r=20)
    p.rect(180, 380, 330, 450, (255, 255, 255), r=26)  # pillow


def blanket(p, top):
    p.rect(250, top, 720, 575, (255, 196, 90), r=30, w=5)
    for k in range(4):
        p.line([(300 + k * 110, top + 20), (300 + k * 110, 560)], (245, 170, 70), 6)


def bathroom(p, mirror=False, t=0):
    p.rect(0, 0, W, H, (196, 234, 244), ol=None)
    for yy in range(0, 560, 70):
        p.line([(0, yy), (W, yy)], (176, 220, 234), 3)
    for xx in range(0, W, 70):
        p.line([(xx, 0), (xx, 560)], (176, 220, 234), 3)
    if mirror:
        p.ell(640, 260, 250, 250, (210, 245, 255), w=14)
        p.line([(470, 150), (520, 100)], (255, 255, 255), 10); p.line([(470, 200), (560, 110)], (255, 255, 255), 8)


def counter(p, faucet_water=False, t=0):
    p.rect(-20, 500, W + 20, H + 20, (255, 255, 255), w=6)
    p.ell(840, 520, 150, 34, (205, 230, 240), w=5)  # basin
    p.rect(820, 430, 860, 500, (190, 200, 210), r=8, w=4)  # faucet
    p.rect(820, 430, 920, 455, (190, 200, 210), r=10, w=4)
    if faucet_water:
        for k in range(5):
            yy = 465 + ((t * 160 + k * 14) % 60)
            p.ell(905, yy, 7, 9, (110, 190, 250), ol=None)
    p.rect(1060, 410, 1120, 500, (255, 200, 90), r=10, w=4)  # cup on counter (right)




# ---------- more props (added for kids-cartoon video2: washing hands) ----------
MUD = (150, 104, 70); WATER = (110, 190, 250); SOAP = (255, 150, 200)


def garden(p, t):
    """Sunny garden: sky, sun, clouds, fence, grass with flowers. Ground starts at y=470."""
    p.rect(0, 0, W, H, (170, 222, 255), ol=None)
    sun(p, 1130, 110, t)
    for cx, cy in [(220, 110), (640, 70)]:
        dx = 12 * math.sin(t * 0.5 + cx)
        p.ell(cx + dx, cy, 70, 28, (255, 255, 255), ol=None); p.ell(cx + dx + 35, cy - 18, 42, 28, (255, 255, 255), ol=None)
    for fx in range(-20, W + 40, 90):  # fence
        p.rect(fx, 330, fx + 50, 480, (255, 246, 230), r=14, w=4)
    p.rect(-10, 370, W + 10, 392, (255, 246, 230), w=4)
    p.rect(-10, 470, W + 10, H + 10, (140, 214, 120), ol=None)
    p.line([(-10, 470), (W + 10, 470)], (110, 186, 95), 5)
    for k, fx in enumerate([90, 300, 1000, 1190, 820]):
        fy = 545 + (k % 2) * 30; sway = 4 * math.sin(t * 2 + k)
        p.line([(fx, fy), (fx + sway, fy - 50)], (90, 170, 80), 6)
        col = [(255, 140, 170), (255, 210, 80), (190, 150, 255)][k % 3]
        for a in range(5):
            r = math.radians(a * 72 + t * 15)
            p.ell(fx + sway + 13 * math.cos(r), fy - 50 + 13 * math.sin(r), 10, 10, col, w=2.5)
        p.ell(fx + sway, fy - 50, 8, 8, (255, 230, 120), w=2.5)


def puddle(p, cx, cy):
    p.ell(cx, cy, 120, 30, MUD, w=4)
    p.ell(cx - 30, cy - 6, 40, 9, (175, 130, 95), ol=None)


def mud_on(p, hx, hy, s=1.0, amount=1.0):
    """Brown mud splotches on a paw at (hx,hy). amount 0..1 fades them out."""
    if amount <= 0:
        return
    k = amount
    for dx, dy, r in [(-6, 4, 9), (7, -5, 7), (2, 9, 6)]:
        p.ell(hx + dx * s, hy + dy * s, r * s * k, r * s * k * 0.85, MUD, ol=None)


def bubble(p, x, y, r):
    p.ell(x, y, r, r, (255, 255, 255), ol=(160, 210, 240), w=3)
    p.ell(x - r * 0.35, y - r * 0.35, r * 0.22, r * 0.22, (200, 235, 255), ol=None)


def sink(p, cx, tap_on=0.0):
    """Counter top at y=500 with a basin centred at cx and a tap on its right (handle at cx+120, 395).
    Draw after the character so the counter hides the feet. tap_on rotates the handle (0..1)."""
    p.rect(-20, 500, W + 20, H + 20, (255, 255, 255), w=6)
    p.ell(cx, 522, 160, 36, (205, 230, 240), w=5)
    p.rect(cx + 104, 410, cx + 136, 505, (190, 200, 210), r=8, w=4)       # post
    p.rect(cx + 30, 410, cx + 136, 434, (190, 200, 210), r=10, w=4)       # spout
    p.rect(cx + 28, 428, cx + 52, 446, (190, 200, 210), r=6, w=4)
    a = math.radians(-90 + 40 * tap_on)
    p.line([(cx + 120, 405), (cx + 120 + 34 * math.cos(a + math.pi / 2), 405 + 34 * math.sin(a + math.pi / 2))], INK, 14)
    p.line([(cx + 120, 405), (cx + 120 + 34 * math.cos(a + math.pi / 2), 405 + 34 * math.sin(a + math.pi / 2))], (120, 180, 230), 8)
    p.ell(cx + 120, 405, 12, 12, (120, 180, 230), w=3)


def tap_water(p, cx, t, top=448, bottom=515):
    """Falling water drops from the spout of sink(cx) down to the basin. Draw last (over the hands)."""
    for k in range(7):
        yy = top + ((t * 190 + k * (bottom - top) / 7) % (bottom - top))
        p.ell(cx + 40 + 3 * math.sin(k), yy, 7, 10, WATER, ol=None)


def soap_pump(p, x, base, press=0.0, facing=-1):
    """Pump bottle standing on a surface at y=base, nozzle pointing left (facing=-1) or right (1).
    press 0..1 pushes the top down. Nozzle tip is at (x + 50*facing, base - 150 + 14*press)."""
    p.rect(x - 34, base - 110, x + 34, base, SOAP, r=16, w=4)
    p.ell(x, base - 60, 18, 18, (255, 255, 255), ol=None)
    p.ell(x - 7, base - 60, 6, 6, SOAP, ol=None); p.ell(x + 8, base - 62, 5, 5, SOAP, ol=None)
    top = base - 110 - 34 + 14 * press
    p.rect(x - 8, top, x + 8, base - 110, (255, 255, 255), w=3)
    x0, x1 = (x - 50, x + 14) if facing < 0 else (x - 14, x + 50)
    p.rect(x0, top - 12, x1, top + 4, (255, 255, 255), r=6, w=3)


def towel(p, x0, y0, x1, y1, col=(255, 200, 90)):
    p.rect(x0, y0, x1, y1, col, r=14, w=4)
    for k in (0.2, 0.8):
        yy = y0 + (y1 - y0) * k
        p.line([(x0 + 8, yy), (x1 - 8, yy)], (255, 255, 255), 6)


def carrot(p, x, y, s=1.0, ang=0):
    p.rell(x, y, 16 * s, 46 * s, ang, (255, 150, 60))
    a = math.radians(ang)
    tx, ty = x + 50 * s * math.sin(a), y - 50 * s * math.cos(a)
    for d in (-22, 0, 22):
        p.rell(tx + d * 0.4 * s, ty, 7 * s, 20 * s, ang + d, (100, 190, 90), w=3)
    for k in (-18, 0, 16):
        px, py = x - k * s * math.sin(a), y + k * s * math.cos(a)
        p.line([(px - 7 * s * math.cos(a), py - 7 * s * math.sin(a)), (px, py)], (220, 110, 40), 3)


# ---------- more props (added for kids-cartoon video3: tidying toys) ----------
BLOCK_COLS = [(255, 130, 130), (255, 205, 90), (130, 205, 130), (120, 175, 240), (200, 155, 240)]
TEDDY = (200, 146, 102); TEDDY_LT = (240, 210, 172); WOOD = (214, 160, 110)


def playroom(p, t):
    """Sunny playroom: mint wall with soft dots, window with sun (top-left), wooden floor from y=480, round rug."""
    p.rect(0, 0, W, H, (214, 240, 226), ol=None)
    for r, yy in enumerate(range(50, 470, 105)):
        for xx in range(40, W + 60, 130):
            p.ell(xx + (65 if r % 2 else 0), yy, 9, 9, (234, 249, 240), ol=None)
    p.rect(0, 480, W, H, (230, 190, 140), ol=None)
    for i in range(80, W + 200, 170):
        p.line([(i, 480), (i - 60, H)], (215, 172, 122), 3)
    p.line([(0, 480), (W, 480)], (200, 156, 110), 5)
    p.ell(640, 615, 430, 72, (255, 205, 220), w=4)
    p.ell(640, 615, 330, 50, (255, 226, 236), ol=None)
    p.rect(90, 70, 400, 280, (150, 210, 255), r=18, w=8)
    sun(p, 315, 150, t, r=34)
    dx = 10 * math.sin(t * 0.6)
    p.ell(160 + dx, 235, 40, 16, (255, 255, 255), ol=None); p.ell(185 + dx, 222, 26, 16, (255, 255, 255), ol=None)
    p.line([(245, 70), (245, 280)], INK, 8); p.line([(90, 175), (400, 175)], INK, 8)


def shelf(p, x0, y0, x1, y1, boards):
    """Low wooden shelf: back panel x0..x1, y0..y1, board tops at each y in boards."""
    p.rect(x0, y0, x1, y1, (244, 214, 170), r=8, w=5)
    for yy in boards:
        p.rect(x0 - 8, yy, x1 + 8, yy + 16, WOOD, r=5, w=4)
    p.rect(x0 - 14, y0 - 6, x0 + 6, y1 + 10, WOOD, r=5, w=4)
    p.rect(x1 - 6, y0 - 6, x1 + 14, y1 + 10, WOOD, r=5, w=4)


def toy_box_back(p, x0, y0, x1):
    """Open lid + inside of a toy box whose top edge is y0. Draw contents next, then toy_box_front."""
    p.poly([(x0 + 6, y0), (x1 - 6, y0), (x1 + 16, y0 - 72), (x0 - 16, y0 - 72)], (255, 176, 110))
    p.rect(x0 + 8, y0 - 14, x1 - 8, y0 + 12, (196, 112, 76), r=8, w=3)


def toy_box_front(p, x0, y0, x1, y1):
    p.rect(x0, y0, x1, y1, (255, 140, 96), r=14, w=5)
    p.rect(x0 + 14, y0 + 14, x1 - 14, y1 - 14, (255, 168, 120), r=10, ol=None)
    p.star((x0 + x1) / 2, (y0 + y1) / 2, 30, (255, 232, 120), rot=-90)


def block(p, x, y, sz, col, ang=0):
    """Toy block centred at (x,y), side sz, rotated ang degrees."""
    def sq(h):
        a = math.radians(ang)
        return [(x + dx * math.cos(a) - dy * math.sin(a), y + dx * math.sin(a) + dy * math.cos(a))
                for dx, dy in [(-h, -h), (h, -h), (h, h), (-h, h)]]
    p.poly(sq(sz / 2), col)
    p.poly(sq(sz * 0.27), tuple(min(255, c + 45) for c in col), ol=None)


def ball(p, x, y, r, rot=0):
    p.ell(x, y, r, r, (255, 112, 125), ol=None)
    p.rell(x, y, r * 0.98, r * 0.34, rot, (255, 224, 100), ol=None)
    p.ell(x, y, r, r, None)
    p.ell(x - r * 0.38, y - r * 0.4, r * 0.18, r * 0.14, (255, 255, 255), ol=None)


def book(p, x, y, col, ang=0, w=30, h=86):
    """Book seen from the spine, centred at (x,y); ang=0 stands upright, ~90 lies flat."""
    a = math.radians(ang)
    rot = lambda dx, dy: (x + dx * math.cos(a) - dy * math.sin(a), y + dx * math.sin(a) + dy * math.cos(a))
    p.poly([rot(-w / 2, -h / 2), rot(w / 2, -h / 2), rot(w / 2, h / 2), rot(-w / 2, h / 2)], col)
    for k in (-0.3, 0.3):
        p.line([rot(-w / 2 + 6, h * k), rot(w / 2 - 6, h * k)], (255, 255, 255), 4)


def teddy(p, x, y, s=1.0, eyes="open", wave=None):
    """Sitting teddy bear, (x,y) = head centre, ~110*s px tall. wave: None or -1..1 to raise and wave the right arm."""
    u = s
    for side in (-1, 1):
        p.ell(x + side * 28 * u, y + 96 * u, 20 * u, 16 * u, TEDDY)
        p.ell(x + side * 28 * u, y + 98 * u, 10 * u, 8 * u, TEDDY_LT, ol=None)
    p.ell(x, y + 58 * u, 42 * u, 44 * u, TEDDY)
    p.ell(x, y + 64 * u, 24 * u, 26 * u, TEDDY_LT, ol=None)
    p.rell(x - 42 * u, y + 56 * u, 13 * u, 21 * u, 20, TEDDY)
    if wave is None:
        p.rell(x + 42 * u, y + 56 * u, 13 * u, 21 * u, -20, TEDDY)
    else:
        p.rell(x + 50 * u, y + 22 * u, 13 * u, 22 * u, -150 + 22 * wave, TEDDY)
    for side in (-1, 1):
        p.ell(x + side * 30 * u, y - 30 * u, 15 * u, 15 * u, TEDDY)
        p.ell(x + side * 30 * u, y - 30 * u, 7 * u, 7 * u, TEDDY_LT, ol=None)
    p.ell(x, y, 40 * u, 36 * u, TEDDY)
    p.ell(x, y + 13 * u, 16 * u, 12 * u, TEDDY_LT, w=3)
    p.ell(x, y + 7 * u, 6 * u, 4.5 * u, INK, ol=None)
    p.arc(x, y + 13 * u, 7 * u, 6 * u, 20, 160, INK, 3)
    for side in (-1, 1):
        if eyes == "happy":
            p.arc(x + side * 15 * u, y - 4 * u, 6 * u, 5 * u, 200, 340, INK, 3)
        else:
            p.ell(x + side * 15 * u, y - 6 * u, 5 * u, 5.5 * u, INK, ol=None)


def heart(p, x, y, r, col=(255, 120, 160)):
    p.ell(x - r * 0.5, y, r * 0.55, r * 0.55, col, ol=None)
    p.ell(x + r * 0.5, y, r * 0.55, r * 0.55, col, ol=None)
    p.poly([(x - r * 1.03, y + r * 0.12), (x + r * 1.03, y + r * 0.12), (x, y + r * 1.15)], col, ol=None)


# ---------- more props (added for kids-cartoon video4: trying new food) ----------
BROC = (112, 192, 92); BROC_LT = (150, 215, 120); STEM = (180, 225, 130); SPOON = (205, 212, 225)


def kitchen(p, t):
    """Warm kitchen: peach wall, tiled band, wall cabinets (top-left), window with sun (top-right), floor from y=560."""
    p.rect(0, 0, W, H, (255, 236, 214), ol=None)
    for xx in range(0, W, 64):  # tile band behind the table
        for yy in (300, 364):
            p.rect(xx + 3, yy + 3, xx + 61, yy + 61, (255, 246, 232), r=8, w=2)
    p.rect(0, 560, W, H, (230, 190, 140), ol=None)
    p.line([(0, 560), (W, 560)], (200, 156, 110), 5)
    for k, x0 in enumerate((60, 230)):  # cabinets
        p.rect(x0, 50, x0 + 150, 230, (170, 215, 200), r=14, w=5)
        p.ell(x0 + (125 if k == 0 else 25), 140, 9, 9, (255, 214, 120), w=3)
    p.rect(900, 70, 1180, 270, (150, 210, 255), r=18, w=8)
    sun(p, 1100, 140, t, r=34)
    dx = 10 * math.sin(t * 0.6)
    p.ell(960 + dx, 225, 40, 16, (255, 255, 255), ol=None); p.ell(985 + dx, 212, 26, 16, (255, 255, 255), ol=None)
    p.line([(1040, 70), (1040, 270)], INK, 8); p.line([(900, 170), (1180, 170)], INK, 8)
    p.rect(890, 266, 1190, 284, (214, 160, 110), r=6, w=4)  # sill


def table(p, top):
    """Table with a yellow, white-dotted tablecloth whose top edge is y=top (covers everything below)."""
    p.rect(60, top, W - 60, H + 20, (255, 214, 120), r=16, w=5)
    for r, yy in enumerate(range(int(top) + 40, H + 20, 60)):
        for xx in range(110 + (40 if r % 2 else 0), W - 80, 80):
            p.ell(xx, yy, 8, 8, (255, 240, 200), ol=None)
    p.rect(60, top, W - 60, top + 18, (255, 196, 90), r=8, w=5)


def plate(p, x, y, rx=130):
    p.ell(x, y, rx, rx * 0.26, (255, 255, 255), w=4)
    p.ell(x, y, rx * 0.68, rx * 0.15, (232, 242, 250), ol=None)


def floret(p, x, y, s=1.0):
    """One small broccoli floret, (x,y) = centre of the green top."""
    p.rect(x - 6 * s, y, x + 6 * s, y + 22 * s, STEM, r=4 * s, w=3)
    for dx, dy, r in [(-12, 2, 12), (12, 2, 12), (0, -8, 15)]:
        p.ell(x + dx * s, y + dy * s, r * s, r * s, BROC, w=3)
    p.ell(x - 4 * s, y - 12 * s, 4 * s, 4 * s, BROC_LT, ol=None)


def broccoli(p, x, y, s=1.0, sway=0.0):
    """Broccoli 'tree' standing on its stem: (x,y) = bottom of the stem, ~150*s tall. sway tilts the top a little."""
    tx = x + sway * 8 * s
    p.poly([(x - 16 * s, y), (x + 16 * s, y), (tx + 10 * s, y - 60 * s), (tx - 10 * s, y - 60 * s)], STEM)
    for side in (-1, 1):
        p.line([(tx, y - 52 * s), (tx + side * 34 * s, y - 82 * s)], INK, 15 * s)
        p.line([(tx, y - 52 * s), (tx + side * 34 * s, y - 82 * s)], STEM, 9 * s)
    for dx, dy, r in [(-46, -92, 28), (46, -92, 28), (-24, -118, 30), (24, -118, 30), (0, -92, 30), (0, -140, 26)]:
        p.ell(tx + dx * s, y + dy * s, r * s, r * s, BROC, w=4)
    for dx, dy in [(-30, -126), (14, -146), (36, -100), (-50, -98)]:
        p.ell(tx + dx * s, y + dy * s, 6 * s, 6 * s, BROC_LT, ol=None)


def spoon(p, hx, hy, tx, ty, s=1.0, food=None):
    """Child's spoon from the hand (hx,hy) to the bowl centre (tx,ty). food: None or size of a floret in the bowl."""
    p.line([(hx, hy), (tx, ty)], INK, 15 * s); p.line([(hx, hy), (tx, ty)], SPOON, 9 * s)
    ang = math.degrees(math.atan2(ty - hy, tx - hx))
    p.rell(tx, ty, 26 * s, 17 * s, ang, SPOON, w=3.5)
    if food:
        floret(p, tx, ty - 10 * s, food)


def thought_bubble(p, x, y, rx, ry, tail_to, col=(255, 255, 255)):
    """Cloud-ish thought bubble centred at (x,y) with two small dots trailing toward tail_to=(x,y)."""
    p.ell(x, y, rx, ry, col, w=4)
    for k, r in ((0.45, 13), (0.75, 8)):
        p.ell(x + (tail_to[0] - x) * k, y + ry * 0.6 + (tail_to[1] - y - ry * 0.6) * k, r, r, col, w=3)


def arrow_up(p, x, y_base, h, col=(90, 200, 120), w=50):
    """Thick friendly up arrow standing on y_base, h tall (head included)."""
    if h <= 10:
        return
    head = min(h, w * 1.2)
    p.rect(x - w * 0.32, y_base - h + head * 0.9, x + w * 0.32, y_base, col, r=10)
    p.poly([(x, y_base - h), (x + w, y_base - h + head), (x - w, y_base - h + head)], col)


# ---------- more props (added for kids-education video1: shapes) ----------
SHAPE_COLS = {"circle": (255, 124, 136), "square": (100, 170, 240), "triangle": (110, 200, 120),
              "rectangle": (180, 140, 235), "star": (255, 205, 70)}


def ctext(img, cx, y, s, size=80, fill=None, outline=None):
    """Text centred horizontally on cx with its top at y. outline: optional (colour, px) halo for contrast."""
    d = ImageDraw.Draw(img); f = font(size)
    x0, y0, x1, y1 = d.textbbox((0, 0), s, font=f)
    pos = (cx * SS - (x1 - x0) / 2 - x0, y * SS - y0)
    if outline:
        d.text(pos, s, font=f, fill=fill or INK, stroke_width=int(outline[1] * SS), stroke_fill=outline[0])
    else:
        d.text(pos, s, font=f, fill=fill or INK)


def classroom(p, t):
    """Soft classroom: pale yellow wall with dots, bookshelf (top-left), potted plant (right), floor from y=520."""
    p.rect(0, 0, W, H, (255, 246, 214), ol=None)
    for r, yy in enumerate(range(40, 500, 110)):
        for xx in range(30, W + 60, 140):
            p.ell(xx + (70 if r % 2 else 0), yy, 8, 8, (255, 252, 236), ol=None)
    p.rect(0, 520, W, H, (230, 196, 150), ol=None)
    for i in range(60, W + 200, 180):
        p.line([(i, 520), (i - 50, H)], (214, 176, 128), 3)
    p.line([(0, 520), (W, 520)], (200, 160, 112), 5)
    # small bookshelf on the wall (top-left)
    p.rect(40, 150, 250, 166, WOOD, r=5, w=4)
    for k, col in enumerate([(255, 140, 140), (120, 175, 240), (130, 205, 130), (255, 205, 90)]):
        p.rect(56 + k * 40, 70 + (k % 2) * 10, 88 + k * 40, 150, col, r=5, w=3)
    # potted plant (right corner)
    sway = 3 * math.sin(t * 1.5)
    for a, ln in ((-30, 80), (0, 100), (30, 80)):
        r = math.radians(a - 90)
        tx, ty = 1185 + sway + ln * math.cos(r), 440 + ln * math.sin(r)
        p.rell((1185 + tx) / 2, (440 + ty) / 2, 15, ln / 2, a, (120, 200, 110), w=3)
    p.poly([(1145, 440), (1225, 440), (1212, 525), (1158, 525)], (255, 160, 110))


def reg_poly(n, cx, cy, r, rot=-90):
    return [(cx + r * math.cos(math.radians(rot + k * 360 / n)), cy + r * math.sin(math.radians(rot + k * 360 / n)))
            for k in range(n)]


def star_pts(cx, cy, r, inner=0.45, rot=-90):
    return [(cx + (r if k % 2 == 0 else r * inner) * math.cos(math.radians(rot + k * 36)),
             cy + (r if k % 2 == 0 else r * inner) * math.sin(math.radians(rot + k * 36))) for k in range(10)]


def shape_pts(kind, cx, cy, r):
    """Outline points of a teaching shape of 'radius' r (circle returns None)."""
    if kind == "square":
        return [(cx - r * 0.8, cy - r * 0.8), (cx + r * 0.8, cy - r * 0.8), (cx + r * 0.8, cy + r * 0.8), (cx - r * 0.8, cy + r * 0.8)]
    if kind == "rectangle":
        return [(cx - r * 1.2, cy - r * 0.62), (cx + r * 1.2, cy - r * 0.62), (cx + r * 1.2, cy + r * 0.62), (cx - r * 1.2, cy + r * 0.62)]
    if kind == "triangle":
        return [(cx, cy - r), (cx + r * 0.98, cy + r * 0.72), (cx - r * 0.98, cy + r * 0.72)]
    if kind == "star":
        return star_pts(cx, cy, r)
    return None


def big_shape(p, kind, cx, cy, r, col=None, w=8, face=False):
    """A friendly flat teaching shape. face=True adds a small smile."""
    col = col or SHAPE_COLS[kind]
    lt = tuple(min(255, c + 50) for c in col)
    if kind == "circle":
        p.ell(cx, cy, r, r, col, w=w)
        p.ell(cx - r * 0.42, cy - r * 0.42, r * 0.16, r * 0.12, lt, ol=None)
    else:
        pts = shape_pts(kind, cx, cy, r)
        p.d.polygon([(x * SS, y * SS) for x, y in pts], fill=col)
        p.line(pts + [pts[0]], INK, w)
        p.ell(cx - r * 0.38, cy - r * 0.3, r * 0.12, r * 0.09, lt, ol=None)
    if face:
        fy = cy + (r * 0.12 if kind == "triangle" else 0)
        sc = r / 170
        for side in (-1, 1):
            p.ell(cx + side * 26 * sc, fy - 6 * sc, 7 * sc, 9 * sc, INK, ol=None)
        p.arc(cx, fy + 8 * sc, 18 * sc, 14 * sc, 20, 160, INK, 5 * sc)


def glow_side(p, a, b, col=(255, 255, 255), w=18):
    """Bright highlight laid over one side a->b of a shape (for counting sides)."""
    p.line([a, b], INK, w + 8); p.line([a, b], col, w)


def door(p, x0, y0, x1, y1, col=(170, 120, 90)):
    p.rect(x0, y0, x1, y1, col, r=6, w=5)
    p.rect(x0 + 16, y0 + 18, x1 - 16, (y0 + y1) / 2 - 10, tuple(min(255, c + 30) for c in col), r=6, w=3)
    p.rect(x0 + 16, (y0 + y1) / 2 + 10, x1 - 16, y1 - 18, tuple(min(255, c + 30) for c in col), r=6, w=3)
    p.ell(x1 - 18, (y0 + y1) / 2, 7, 7, (255, 214, 120), w=3)


def sea(p, t, top=430):
    """Calm sea from y=top with soft waves, sky above with the sun."""
    p.rect(0, 0, W, H, (186, 228, 255), ol=None)
    sun(p, 1130, 110, t, r=40)
    for cx, cy in [(200, 100), (620, 70)]:
        dx = 12 * math.sin(t * 0.5 + cx)
        p.ell(cx + dx, cy, 70, 26, (255, 255, 255), ol=None); p.ell(cx + dx + 35, cy - 16, 40, 26, (255, 255, 255), ol=None)
    p.rect(0, top, W, H, (110, 186, 240), ol=None)
    for r in range(4):
        yy = top + 20 + r * 50
        for xx in range(-40, W + 80, 120):
            ox = xx + 30 * math.sin(t * 1.2 + r) + (60 if r % 2 else 0)
            p.arc(ox, yy, 30, 10, 200, 340, (160, 214, 250), 5)


def sailboat(p, cx, base, t, s=1.0, sail=(255, 255, 255)):
    """Little sailboat with ONE triangle sail; hull bottom at y=base, rocking gently. Returns sail points."""
    rock = 3 * math.sin(t * 1.6); bob = 4 * math.sin(t * 1.6)
    by = base + bob
    hull = [(cx - 170 * s, by - 70 * s), (cx + 170 * s, by - 70 * s), (cx + 120 * s, by), (cx - 120 * s, by)]
    mx = cx + rock
    p.rect(mx - 7 * s, by - 340 * s, mx + 7 * s, by - 66 * s, WOOD, r=4, w=4)
    sp = [(mx + 12 * s, by - 330 * s), (mx + 12 * s, by - 90 * s), (mx + 170 * s, by - 90 * s)]
    p.poly(sp, sail, w=6)
    p.poly([(mx, by - 340 * s), (mx - 50 * s, by - 325 * s), (mx, by - 310 * s)], (255, 124, 136), w=3)
    p.poly(hull, (255, 150, 90), w=6)
    p.line([(cx - 150 * s, by - 50 * s), (cx + 150 * s, by - 50 * s)], (255, 214, 120), 8 * s)
    return sp


# ---------- sky / night props ----------
def lerp_col(a, b, k):
    k = max(0.0, min(1.0, k))
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def soft_sky(p, top, bottom, bands=12):
    """Vertical gradient sky from colour `top` to colour `bottom` in flat bands."""
    for k in range(bands):
        p.rect(0, H * k / bands, W, H * (k + 1) / bands + 1, lerp_col(top, bottom, k / (bands - 1)), ol=None)


def twinkle_dots(p, t, n=26, seed=3, ymax=420, col=(255, 246, 190)):
    """Small friendly background stars that gently grow and shrink (no flashing)."""
    for k in range(n):
        x = (k * 397 + seed * 131) % W; y = 30 + (k * 211 + seed * 57) % ymax
        r = 5 + 3 * (0.5 + 0.5 * math.sin(t * 2.2 + k * 1.7))
        p.star(x, y, r * 1.6, col, rot=45)


def hill(p, top=520, col=(132, 206, 120), col2=(110, 186, 104)):
    """Rounded grassy hill across the bottom, highest at x=W/2 (y=top)."""
    p.ell(W / 2, top + 420, 900, 420, col, ol=INK, w=4)
    for x, y in [(330, top + 70), (900, top + 60), (620, top + 40), (1100, top + 120), (160, top + 130)]:
        p.arc(x, y, 14, 8, 200, 340, col2, 4); p.arc(x + 20, y + 4, 14, 8, 200, 340, col2, 4)


def hill_y(x, top=520):
    """Surface height of hill(top) at x, for standing characters on it."""
    dx = min(abs(x - W / 2), 899)
    return top + 420 - 420 * math.sqrt(1 - (dx / 900) ** 2)


def star_face(p, cx, cy, r, t=0.0, eyes="open", glow=True, rot=-90):
    """Big friendly five-point star with a smiling face and a soft breathing glow."""
    if glow:
        g = 1 + 0.06 * math.sin(t * 2.4)
        for k, col in enumerate([(255, 250, 210), (255, 242, 170)]):
            p.ell(cx, cy, r * (1.45 - 0.18 * k) * g, r * (1.45 - 0.18 * k) * g, col, ol=None)
    p.poly(star_pts(cx, cy, r, inner=0.52, rot=rot), (255, 214, 70), w=5)
    p.poly(star_pts(cx, cy - r * 0.04, r * 0.7, inner=0.52, rot=rot), (255, 228, 110), ol=None)
    ex = r * 0.17
    for side in (-1, 1):
        if eyes == "open" or (eyes == "wink" and side == -1):
            p.ell(cx + side * ex, cy - r * 0.05, r * 0.06, r * 0.08, INK, ol=None)
            p.ell(cx + side * ex + r * 0.02, cy - r * 0.08, r * 0.022, r * 0.026, (255, 255, 255), ol=None)
        else:
            p.arc(cx + side * ex, cy - r * 0.02, r * 0.07, r * 0.06, 200, 340, INK, max(3, r * 0.025))
    p.arc(cx, cy + r * 0.08, r * 0.13, r * 0.1, 15, 165, INK, max(3, r * 0.03))
    for side in (-1, 1):
        p.ell(cx + side * r * 0.3, cy + r * 0.1, r * 0.07, r * 0.045, (255, 160, 120), ol=None)


def diamond_gem(p, cx, cy, r, t=0.0):
    """Sparkly pale-blue gem (classic diamond cut), rounded and friendly."""
    top = [(cx - r, cy - r * 0.25), (cx - r * 0.55, cy - r * 0.7), (cx + r * 0.55, cy - r * 0.7), (cx + r, cy - r * 0.25)]
    p.poly(top + [(cx, cy + r)], (170, 225, 255), w=5)
    p.poly([(cx - r * 0.55, cy - r * 0.7), (cx - r * 0.25, cy - r * 0.25), (cx + r * 0.25, cy - r * 0.25),
            (cx + r * 0.55, cy - r * 0.7)], (215, 242, 255), w=3)
    p.line([(cx - r, cy - r * 0.25), (cx + r, cy - r * 0.25)], INK, 3)
    p.line([(cx - r * 0.25, cy - r * 0.25), (cx, cy + r)], INK, 3); p.line([(cx + r * 0.25, cy - r * 0.25), (cx, cy + r)], INK, 3)
    for k, (dx, dy) in enumerate([(-0.9, -0.95), (1.05, -0.6), (0.8, 0.7)]):
        sr = r * (0.18 + 0.07 * math.sin(t * 3 + k * 2))
        p.star(cx + dx * r, cy + dy * r, sr, (255, 255, 255), rot=45 * k)


# ---------- more props (added for animal-nature-facts video1: elephants) ----------
SAV_GRASS = (222, 204, 120); SAV_GRASS_DK = (196, 176, 96); SAV_LEAF = (120, 184, 96)


def acacia(p, x, base, s=1.0, t=0.0):
    """Flat-topped acacia tree standing on y=base at x."""
    p.poly([(x - 14 * s, base), (x + 14 * s, base), (x + 8 * s, base - 150 * s), (x - 8 * s, base - 150 * s)], (170, 120, 80))
    for side in (-1, 1):
        p.line([(x, base - 120 * s), (x + side * 70 * s, base - 190 * s)], INK, 18 * s)
        p.line([(x, base - 120 * s), (x + side * 70 * s, base - 190 * s)], (170, 120, 80), 11 * s)
    sway = 3 * math.sin(t * 0.8)
    for dx, dy, rx, ry in [(-80, -200, 90, 32), (70, -205, 95, 34), (0, -225, 110, 36)]:
        p.ell(x + (dx + sway) * s, base + dy * s, rx * s, ry * s, SAV_LEAF, w=4)


def grass_tuft(p, x, y, s=1.0, t=0.0, col=SAV_GRASS_DK):
    sway = 3 * math.sin(t * 2 + x)
    for k in (-1, 0, 1):
        p.line([(x + k * 8 * s, y), (x + k * 16 * s + sway, y - (26 - 6 * abs(k)) * s)], col, 5 * s)


def savanna(p, t, top=470, evening=False):
    """African savanna: warm sky with the sun, far hills, an acacia (left), golden grass from y=top."""
    if evening:
        soft_sky(p, (255, 196, 150), (255, 232, 190))
        p.ell(1080, 300, 70, 70, (255, 214, 120), ol=(240, 170, 60), w=4)
    else:
        soft_sky(p, (150, 210, 250), (215, 238, 250))
        sun(p, 1130, 100, t, r=40)
        for cx, cy in [(300, 90), (720, 60)]:
            dx = 12 * math.sin(t * 0.5 + cx)
            p.ell(cx + dx, cy, 70, 26, (255, 255, 255), ol=None); p.ell(cx + dx + 35, cy - 16, 40, 26, (255, 255, 255), ol=None)
    hillc = (196, 206, 140) if not evening else (214, 184, 140)
    p.ell(260, top + 30, 420, 90, hillc, ol=None); p.ell(980, top + 40, 480, 100, hillc, ol=None)
    acacia(p, 120, top + 10, 0.9, t)
    p.rect(-10, top, W + 10, H + 10, SAV_GRASS if not evening else (232, 196, 120), ol=None)
    p.line([(-10, top), (W + 10, top)], SAV_GRASS_DK, 5)
    for k, gx in enumerate(range(60, W, 150)):
        grass_tuft(p, gx + (k % 3) * 25, top + 40 + (k % 2) * 70, 1.0, t)


# ---------- more props (added for kids-cartoon video5: watering the flowers) ----------
CAN = (110, 190, 240); CAN_TRIM = (255, 200, 90)


def watering_can(p, hx, hy, s=1.0, tilt=0.0, facing=1, t=0.0):
    """Watering can held by its top handle at the paw (hx,hy). facing=+1 spout points right, -1 left.
    tilt (deg) tips the spout down; >20 sprinkles drops (animated by t). Returns the sprinkler tip (x,y)."""
    a = math.radians(tilt) * facing

    def P(x, y):  # local (spout along +x*facing) -> screen, rotated about the handle
        x *= facing
        return (hx + (x * math.cos(a) - y * math.sin(a)) * s, hy + (x * math.sin(a) + y * math.cos(a)) * s)
    p.line([P(30, 70), P(92, 30)], INK, 16 * s); p.line([P(30, 70), P(92, 30)], CAN, 9 * s)  # spout
    rx, ry = P(98, 26)
    p.rell(rx, ry, 9 * s, 15 * s, math.degrees(a) + 30 * facing, CAN_TRIM, w=3)  # sprinkler rose
    hc = P(0, 22)
    p.arc(hc[0], hc[1], 30 * s, 26 * s, 180, 360, INK, 11 * s); p.arc(hc[0], hc[1], 30 * s, 26 * s, 180, 360, CAN_TRIM, 6 * s)
    p.poly([P(-38, 22), P(38, 22), P(34, 92), P(-34, 92)], CAN, w=4)
    p.line([P(-37, 32), P(37, 32)], CAN_TRIM, 6 * s)
    if tilt > 20:
        for k in range(8):
            st = (t * 1.5 + k / 8) % 1
            dx = facing * (14 + 30 * st + 6 * ((k % 3) - 1)) * s
            p.ell(rx + dx, ry + 12 * s + 150 * st * st * s + 30 * st * s, 4 * s, 6 * s, WATER, ol=None)
    return rx, ry


def water_drop(p, x, y, r, col=None):
    """Friendly water-drop icon centred at (x,y) (the 'needs water' idea)."""
    col = col or WATER
    p.poly([(x, y - r * 1.9), (x + r * 0.8, y - r * 0.6), (x - r * 0.8, y - r * 0.6)], col, ol=None)
    p.ell(x, y, r, r, col, ol=None)
    p.arc(x, y, r, r, -25, 205, INK, 4)
    p.line([(x - r * 0.9, y - r * 0.42), (x, y - r * 1.9), (x + r * 0.9, y - r * 0.42)], INK, 4)
    p.ell(x - r * 0.38, y - r * 0.1, r * 0.17, r * 0.3, (255, 255, 255), ol=None)


def flower(p, x, y, size=1.0, col=(255, 140, 170), sway=0.0):
    """Garden flower standing on (x,y): stem, two leaves, five round petals, yellow centre."""
    if size <= 0.03:
        return
    h = 70 * size; top = (x + sway, y - h)
    p.line([(x, y), top], (90, 170, 80), max(3, 8 * size))
    for sg in (-1, 1):
        p.rell(x + sg * 14 * size, y - h * 0.4, 14 * size, 6 * size, -25 * sg, (100, 180, 90), w=2.5)
    for k in range(5):
        r = math.radians(k * 72 - 90)
        p.ell(top[0] + 18 * size * math.cos(r), top[1] + 18 * size * math.sin(r), 13 * size, 13 * size, col, w=2.5)
    p.ell(top[0], top[1], 11 * size, 11 * size, (255, 230, 120), w=2.5)


# ---------- more props (added for kids-cartoon video6: a rainy day) ----------
RAIN = (150, 200, 245); RAIN_CLOUD = (196, 204, 220); UMBRELLA = (255, 205, 80); UMB_TRIM = (255, 130, 160)
RAINBOW = [(255, 120, 130), (255, 175, 90), (255, 225, 110), (130, 210, 120), (120, 175, 240), (185, 145, 245)]


def rain_cloud(p, x, y, s=1.0):
    """Soft grey rain cloud (friendly, not stormy) centred at (x,y)."""
    for dx, dy, rx, ry in [(-60, 8, 62, 34), (0, -14, 70, 46), (62, 6, 58, 34), (0, 18, 110, 30)]:
        p.ell(x + dx * s, y + dy * s, rx * s, ry * s, RAIN_CLOUD, ol=None)


def rain(p, t, x0=0, x1=W, y0=0, y1=560, n=70, shelter=None, seed=5):
    """Gentle falling rain streaks between x0..x1 / y0..y1. shelter=(cx, top, half_w): no drops below the
    umbrella rim inside cx±half_w."""
    import random
    rnd = random.Random(seed)
    for k in range(n):
        x = rnd.uniform(x0, x1); ph = rnd.random(); sp = rnd.uniform(0.7, 1.0)
        y = y0 + ((t * sp * 0.9 + ph) % 1) * (y1 - y0)
        if shelter and abs(x - shelter[0]) < shelter[2] and y > shelter[1]:
            continue
        p.line([(x, y), (x - 3, y + 16)], RAIN, 4)


def umbrella(p, hx, hy, cx, top, r=150):
    """Umbrella held at the paw (hx,hy); canopy centred on cx with its rim at y=top (dome above it)."""
    p.line([(hx, hy + 18), (cx, top - 8)], INK, 12); p.line([(hx, hy + 18), (cx, top - 8)], UMB_TRIM, 6)
    p.arc(hx - 12, hy + 18, 12, 12, 0, 180, INK, 10); p.arc(hx - 12, hy + 18, 12, 12, 0, 180, UMB_TRIM, 5)
    p.d.chord([(cx - r) * SS, (top - r * 0.75) * SS, (cx + r) * SS, (top + r * 0.75) * SS], 180, 360,
              fill=UMBRELLA, outline=INK, width=int(4 * SS))
    for k in range(6):  # scalloped rim
        sx = cx - r + r / 6 + k * r / 3
        p.ell(sx, top, r / 6, 14, UMBRELLA if k % 2 else UMB_TRIM, w=3)
    p.ell(cx, top - r * 0.75 - 8, 9, 9, UMB_TRIM, w=3)


def rainbow(p, cx, base, r, k=1.0):
    """Rainbow arc standing on y=base, centred on cx, outer radius r. k 0..1 grows it in."""
    if k <= 0:
        return
    band = r * 0.08
    for i, c in enumerate(RAINBOW):
        rr = r - i * band
        p.arc(cx, base, rr, rr * k, 180, 360, c, band + 1)


def splash(p, x, y, ph, s=1.0):
    """Water splash drops flying out from (x,y). ph 0..1 (one splash); nothing after 0.6."""
    if ph > 0.6:
        return
    for k in range(8):
        a = math.radians(200 + k * 20)
        d = (40 + 140 * ph) * s
        p.ell(x + d * math.cos(a) * 1.4, y + d * math.sin(a) * 0.9 + 260 * ph * ph * s, 9 * s * (1 - ph), 11 * s * (1 - ph), WATER, ol=None)


# ---------- more props (added for kids-cartoon video1: brushing teeth) ----------
CUP = (130, 210, 190); TUBE = (255, 255, 255); TUBE_TRIM = (120, 175, 240)


def brush_cup(p, x, base, brush=True):
    """Tooth mug standing on y=base at x, optionally with a toothbrush standing in it (handle up)."""
    if brush:
        p.line([(x - 6, base - 70), (x + 10, base - 175)], INK, 15); p.line([(x - 6, base - 70), (x + 10, base - 175)], BRUSH, 9)
        p.rell(x + 18, base - 168, 9, 20, 8, BRISTLE, w=3)
    p.rect(x - 34, base - 84, x + 34, base, CUP, r=12, w=4)
    p.arc(x + 34, base - 44, 16, 20, -90, 90, INK, 11); p.arc(x + 34, base - 44, 16, 20, -90, 90, CUP, 5)
    p.ell(x - 10, base - 44, 7, 7, (255, 255, 255), ol=None)


def toothpaste_tube(p, nx, ny, ang=90, s=1.0, squeeze=0.0):
    """Toothpaste tube whose nozzle tip is at (nx,ny), pointing in direction ang (deg, 90 = straight down).
    squeeze 0..1 pinches the body a little."""
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)

    def P(u, v):  # u along the tube from the nozzle backwards, v across
        return (nx - u * s * ca - v * s * sa, ny - u * s * sa + v * s * ca)
    pin = 1 - 0.18 * squeeze
    p.poly([P(0, -7), P(0, 7), P(16, 7), P(16, -7)], TUBE_TRIM, w=3)  # nozzle
    p.poly([P(16, -22), P(16, 22), P(70, 26 * pin), P(130, 30), P(132, -30), P(70, -26 * pin)], TUBE, w=4)
    p.poly([P(130, -32), P(130, 32), P(142, 32), P(142, -32)], TUBE_TRIM, w=3)  # crimped end
    p.line([P(50, -14), P(100, -16)], TUBE_TRIM, 6); p.line([P(50, 10), P(100, 12)], (140, 235, 200), 6)


def paste_dot(p, x, y, k=1.0):
    """Pea-sized blob of toothpaste sitting on bristles at (x,y); k 0..1 grows it."""
    if k <= 0.02:
        return
    p.ell(x, y - 7 * k, 12 * k, 9 * k, PASTE, w=2.5)
    p.ell(x - 3 * k, y - 10 * k, 4 * k, 3 * k, (220, 255, 240), ol=None)


def foam(p, x, y, t, spread=40, n=6, seed=0):
    """Soft white toothpaste-foam bubbles gently bobbing around (x,y)."""
    for k in range(n):
        a = k * 2.4 + seed
        bx = x + spread * math.cos(a) * (0.6 + 0.4 * ((k * 37) % 10) / 10)
        by = y + spread * 0.45 * math.sin(a) + 3 * math.sin(t * 4 + k)
        bubble(p, bx, by, 6 + (k * 5) % 7)


def arrow_down(p, x, y_top, h, col=(90, 200, 120), w=50):
    """Thick friendly down arrow hanging from y_top, h tall (mirror of arrow_up)."""
    if h <= 10:
        return
    head = min(h, w * 1.2)
    p.rect(x - w * 0.32, y_top, x + w * 0.32, y_top + h - head * 0.9, col, r=10)
    p.poly([(x, y_top + h), (x + w, y_top + h - head), (x - w, y_top + h - head)], col)


def arrow_lr(p, cx, cy, half, col=(90, 200, 120), w=34):
    """Double-headed left-right arrow (side to side)."""
    p.rect(cx - half + w, cy - w * 0.3, cx + half - w, cy + w * 0.3, col, r=8)
    p.poly([(cx - half, cy), (cx - half + w * 1.1, cy - w), (cx - half + w * 1.1, cy + w)], col)
    p.poly([(cx + half, cy), (cx + half - w * 1.1, cy - w), (cx + half - w * 1.1, cy + w)], col)


def arrow_round(p, cx, cy, r, t=0.0, col=(90, 200, 120), w=14):
    """Circular 'round and round' arrow that slowly turns."""
    a0 = (t * 90) % 360
    p.arc(cx, cy, r, r, a0, a0 + 290, INK, w + 7); p.arc(cx, cy, r, r, a0, a0 + 290, col, w)
    a = math.radians(a0 + 290); hx, hy = cx + r * math.cos(a), cy + r * math.sin(a)
    tx, ty = -math.sin(a), math.cos(a)  # tangent (direction of travel)
    nx, ny = math.cos(a), math.sin(a)
    L = w * 1.9
    p.poly([(hx + tx * L, hy + ty * L), (hx + nx * L * 0.8, hy + ny * L * 0.8), (hx - nx * L * 0.8, hy - ny * L * 0.8)], col)


def moon_icon(p, cx, cy, r, sky=(255, 255, 255)):
    """Friendly crescent moon icon (night) drawn over background colour sky."""
    p.ell(cx, cy, r, r, (255, 230, 140), ol=(230, 190, 80), w=4)
    p.ell(cx + r * 0.45, cy - r * 0.25, r * 0.85, r * 0.85, sky, ol=None)
    p.ell(cx - r * 0.45, cy - r * 0.05, r * 0.08, r * 0.1, INK, ol=None)
    p.arc(cx - r * 0.38, cy + r * 0.25, r * 0.16, r * 0.12, 20, 160, INK, 3)


# ---------- more props (added for kids-cartoon 2026-11-25 video1: tidying toys) ----------
def arrow_to(p, ax, ay, bx, by, k=1.0, col=(90, 200, 120), w=26):
    """Thick friendly arrow from (ax,ay) toward (bx,by); k 0..1 grows it from the start point."""
    if k <= 0.05:
        return
    L = math.hypot(bx - ax, by - ay) * k
    ux, uy = (bx - ax) / max(1e-6, math.hypot(bx - ax, by - ay)), (by - ay) / max(1e-6, math.hypot(bx - ax, by - ay))
    tx, ty = ax + ux * L, ay + uy * L
    head = min(L, w * 1.6); nx, ny = -uy, ux
    sx, sy = tx - ux * head * 0.8, ty - uy * head * 0.8
    p.line([(ax, ay), (sx, sy)], INK, w + 8); p.line([(ax, ay), (sx, sy)], col, w)
    p.poly([(tx, ty), (tx - ux * head + nx * w * 1.2, ty - uy * head + ny * w * 1.2),
            (tx - ux * head - nx * w * 1.2, ty - uy * head - ny * w * 1.2)], col)


def sparkle(p, x, y, r, t=0.0, k=0, col=(255, 226, 110)):
    """Soft four-point sparkle that gently grows and shrinks (no flashing)."""
    rr = r * (0.75 + 0.25 * math.sin(t * 3 + k * 1.9))
    p.star(x, y, rr, col, rot=t * 20 + k * 30)
    p.ell(x, y, rr * 0.22, rr * 0.22, (255, 255, 255), ol=None)


# ---------- more props (added for kids-education 2026-11-25 video1: shapes around us) ----------
def window_sq(p, cx, cy, r, frame=(255, 255, 255)):
    """Square window (side 2r) showing blue sky and a little cloud, with a cross frame."""
    p.rect(cx - r, cy - r, cx + r, cy + r, (170, 215, 250), r=6, ol=None)
    p.ell(cx - r * 0.35, cy - r * 0.4, r * 0.3, r * 0.16, (255, 255, 255), ol=None)
    p.ell(cx - r * 0.15, cy - r * 0.5, r * 0.22, r * 0.16, (255, 255, 255), ol=None)
    p.rect(cx - r, cy - r, cx + r, cy + r, None, r=6, ol=INK, w=5)
    p.rect(cx - r * 0.06, cy - r, cx + r * 0.06, cy + r, frame, w=3)
    p.rect(cx - r, cy - r * 0.06, cx + r, cy + r * 0.06, frame, w=3)
    p.rect(cx - r, cy - r, cx + r, cy + r, None, r=6, ol=INK, w=5)


def pizza_slice(p, cx, cy, r):
    """Friendly pizza slice: crust on top, point down, centred at (cx,cy)."""
    pts = [(cx - r, cy - r * 0.7), (cx + r, cy - r * 0.7), (cx, cy + r)]
    p.poly(pts, (255, 214, 110), w=5)
    p.rect(cx - r - 6, cy - r * 0.7 - 18, cx + r + 6, cy - r * 0.7 + 8, (226, 160, 90), r=12, w=5)
    for dx, dy in ((-0.35, -0.3), (0.3, -0.25), (0.0, 0.2)):
        p.ell(cx + dx * r, cy + dy * r, r * 0.13, r * 0.13, (240, 110, 100), w=3)


# ---------- more props (added for kids-education 2026-11-25 video2: counting by twos with socks) ----------
SOCK_COLS = [(255, 150, 180), (120, 180, 245), (255, 210, 90), (135, 210, 135), (195, 155, 245)]
SOCK_STRIPE = (255, 250, 240)


def sock(p, x, y, s=1.0, col=(255, 150, 180), stripe=SOCK_STRIPE, toe=1):
    """Hanging sock: (x,y) = top centre of the cuff, toe = +1 (points right) or -1 (left). ~125*s tall."""
    lw, top, heel, bot = 22 * s, y, y + 82 * s, y + 124 * s
    fx0, fx1 = (x - lw, x + lw + 42 * s) if toe > 0 else (x - lw - 42 * s, x + lw)
    o = 4
    # merged silhouette: ink first, then fill (no seam between leg and foot)
    p.rect(x - lw - o, top - o, x + lw + o, heel + 20 * s + o, INK, r=10 * s, ol=None)
    p.rect(fx0 - o, heel - o, fx1 + o, bot + o, INK, r=21 * s + o, ol=None)
    p.rect(x - lw, top, x + lw, heel + 20 * s, col, r=8 * s, ol=None)
    p.rect(fx0, heel, fx1, bot, col, r=21 * s, ol=None)
    for k in (0, 1):  # stripes on the leg
        yy = top + (34 + k * 20) * s
        p.rect(x - lw, yy, x + lw, yy + 9 * s, stripe, ol=None)
    tx = fx1 - 15 * s if toe > 0 else fx0 + 15 * s
    p.ell(tx, (heel + bot) / 2, 13 * s, 17 * s, stripe, ol=None)                     # toe patch
    p.ell(x - toe * lw * 0.45, bot - 13 * s, 14 * s, 11 * s, stripe, ol=None)      # heel patch
    p.rect(x - lw - 3 * s, top - 2 * s, x + lw + 3 * s, top + 20 * s, stripe, r=6 * s, w=4)  # cuff
    for k in (-1, 0, 1):
        p.line([(x + k * 11 * s, top + 4 * s), (x + k * 11 * s, top + 15 * s)], col, 3 * s)


def clothes_peg(p, x, y, s=1.0, col=(226, 180, 130)):
    p.rect(x - 7 * s, y - 16 * s, x + 7 * s, y + 18 * s, col, r=4 * s, w=3)
    p.line([(x, y - 12 * s), (x, y + 14 * s)], (196, 150, 104), 2 * s)


def line_y(x, x0, x1, y, sag=14):
    """Height of a sagging clothesline between (x0,y) and (x1,y) at x."""
    u = (x - x0) / (x1 - x0)
    return y + sag * 4 * u * (1 - u)


def clothesline(p, x0, x1, y, sag=14):
    """A rope between two little wall hooks."""
    pts = [(x0 + (x1 - x0) * k / 30, line_y(x0 + (x1 - x0) * k / 30, x0, x1, y, sag)) for k in range(31)]
    p.line(pts, INK, 7); p.line(pts, (250, 240, 225), 3)
    for x in (x0, x1):
        p.ell(x, y, 10, 10, (200, 160, 112), w=3)


def sock_pair(p, cx, y, s=1.0, col=(255, 150, 180), stripe=SOCK_STRIPE, gap=34):
    """Two matching socks hung toes-out on a line at height y (pegs on top)."""
    for side in (-1, 1):
        sock(p, cx + side * gap * s, y, s, col, stripe, toe=side)
        clothes_peg(p, cx + side * gap * s, y, s)


# ---------- more props (added for nursery-rhymes-songs 2026-11-25 video2: row your boat) ----------
BOAT = (255, 150, 90); BOAT_TRIM = (255, 214, 120); OAR = (214, 160, 110); RIVER = (110, 186, 240); RIVER_LT = (160, 214, 250)
FISH_COLS = [(255, 160, 90), (255, 130, 170), (120, 200, 235), (255, 205, 80)]


def round_tree(p, x, base, s=1.0, col=(120, 196, 110), col2=(150, 214, 130)):
    """Friendly lollipop tree standing on y=base."""
    p.rect(x - 10 * s, base - 90 * s, x + 10 * s, base, OAR, r=4, w=3)
    p.ell(x, base - 110 * s, 52 * s, 48 * s, col, w=3.5)
    p.ell(x - 14 * s, base - 124 * s, 18 * s, 14 * s, col2, ol=None)


def riverside(p, t, bank=420, scroll=40.0, sky=((170, 218, 255), (232, 246, 255)), behind=None):
    """Sunny river scene: sky, far grassy bank with trees scrolling slowly left (boat moving), river from y=bank+40.
    behind(p) draws things between the sky and the far bank (sun, rainbow)."""
    soft_sky(p, *sky)
    if behind:
        behind(p)
    for cx, cy in [(220, 110), (640, 70)]:
        dx = 12 * math.sin(t * 0.5 + cx)
        p.ell(cx + dx, cy, 70, 26, (255, 255, 255), ol=None); p.ell(cx + dx + 35, cy - 16, 40, 26, (255, 255, 255), ol=None)
    p.ell(300, bank + 60, 520, 150, (150, 214, 130), ol=None)
    p.ell(1050, bank + 70, 560, 170, (140, 206, 120), ol=None)
    off = (t * scroll) % 260
    for k in range(7):
        x = k * 260 - off
        round_tree(p, x, bank + 30 - 10 * (k % 2), 0.8 + 0.12 * (k % 3))
    p.rect(0, bank + 30, W, bank + 46, (132, 200, 112), ol=None)
    river(p, t, bank + 40)


def river(p, t, top, bottom=H):
    p.rect(0, top, W, bottom, RIVER, ol=None)
    p.line([(0, top), (W, top)], (90, 160, 215), 4)
    for r in range(5):
        yy = top + 24 + r * 46
        for xx in range(-80, W + 120, 150):
            ox = xx - (t * 40 % 150) + 30 * math.sin(t * 1.2 + r) + (70 if r % 2 else 0)
            p.arc(ox, yy, 28, 8, 200, 340, RIVER_LT, 5)


def rowboat_back(p, cx, g, s=1.0):
    """Inside of the boat seen behind the rower: hull top at y=g (gunwale)."""
    p.ell(cx, g, 230 * s, 22 * s, (214, 120, 70), w=4)


def rowboat_front(p, cx, g, t, s=1.0, hands=None):
    """Front of a little rowing boat (gunwale at y=g) plus two oars held at hands=((lx,ly),(rx,ry)).
    The oars pivot on oarlocks at the gunwale; blades dip into the water."""
    if hands:
        for side, hnd in zip((-1, 1), hands):
            if hnd is None:
                continue
            hx, hy = hnd
            lx, ly = cx + side * 205 * s, g + 2 * s
            dx, dy = lx - hx, ly - hy
            d = math.hypot(dx, dy) or 1
            bx, by = lx + dx / d * 190 * s, ly + dy / d * 190 * s
            p.line([(hx, hy), (bx, by)], INK, 14 * s); p.line([(hx, hy), (bx, by)], OAR, 8 * s)
            ang = math.degrees(math.atan2(dy, dx))
            p.rell(bx, by, 34 * s, 14 * s, ang, OAR, w=3.5)
    hull = [(cx - 250 * s, g - 6 * s), (cx + 250 * s, g - 6 * s), (cx + 205 * s, g + 80 * s), (cx - 205 * s, g + 80 * s)]
    p.poly(hull, BOAT, w=5)
    p.line([(cx - 236 * s, g + 22 * s), (cx + 236 * s, g + 22 * s)], BOAT_TRIM, 10 * s)
    p.line([(cx - 250 * s, g - 6 * s), (cx + 250 * s, g - 6 * s)], INK, 5)
    if hands:
        for side in (-1, 1):
            p.ell(cx + side * 205 * s, g + 2 * s, 9 * s, 9 * s, BOAT_TRIM, w=3)


def water_front(p, t, top, bottom=H, x0=0, x1=W):
    """Strip of river drawn over a boat's lower hull so it sits in the water."""
    p.rect(x0, top, x1, bottom, RIVER, ol=None)
    for xx in range(int(x0) - 60, int(x1) + 60, 60):
        ox = xx + 12 * math.sin(t * 2 + xx * 0.05)
        p.ell(ox, top, 34, 10, RIVER, ol=None)
        p.arc(ox, top + 2, 30, 9, 200, 340, RIVER_LT, 5)


def fish(p, x, y, s=1.0, col=(255, 160, 90), ang=0.0, facing=1, t=0.0):
    """Round friendly fish centred at (x,y), smiling; facing=1 looks right. ang tilts it (degrees)."""
    a = math.radians(ang)
    def r(px, py):
        px *= facing
        return (x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a))
    wag = 6 * math.sin(t * 8)
    tail = [r(-38 * s, 0), r(-66 * s, (-24 + wag) * s), r(-60 * s, 0), r(-66 * s, (24 + wag) * s)]
    p.poly(tail, col, w=3.5)
    p.rell(x, y, 46 * s, 32 * s, ang, col, w=4)
    light = tuple(min(255, c + 45) for c in col)
    p.rell(*r(4 * s, 10 * s), 26 * s, 13 * s, ang, light, ol=None)
    ex, ey = r(20 * s, -8 * s)
    p.ell(ex, ey, 9 * s, 10 * s, (255, 255, 255), w=3)
    p.ell(ex + 2 * s * facing, ey + 1 * s, 5 * s, 6 * s, INK, ol=None)
    mx, my = r(34 * s, 8 * s)
    p.arc(mx, my, 7 * s, 5 * s, 20, 160, INK, 3)
    fx, fy = r(-6 * s, -30 * s)
    p.rell(fx, fy, 14 * s, 8 * s, ang - 20 * facing, col, w=3)


def music_note(p, x, y, s=1.0, col=(255, 124, 136), double=False):
    """Music note symbol: head at (x,y)."""
    p.rell(x, y, 16 * s, 12 * s, -20, col, w=3.5)
    p.line([(x + 13 * s, y - 4 * s), (x + 13 * s, y - 62 * s)], INK, 5 * s)
    if double:
        p.rell(x + 46 * s, y - 8 * s, 16 * s, 12 * s, -20, col, w=3.5)
        p.line([(x + 59 * s, y - 12 * s), (x + 59 * s, y - 70 * s)], INK, 5 * s)
        p.poly([(x + 13 * s, y - 62 * s), (x + 59 * s, y - 70 * s), (x + 59 * s, y - 58 * s), (x + 13 * s, y - 50 * s)], INK, ol=None)
    else:
        p.line([(x + 13 * s, y - 62 * s), (x + 32 * s, y - 44 * s), (x + 30 * s, y - 30 * s)], INK, 5 * s)


# ---------- night props (added for bedtime-stories 2026-11-25 video1: the star that fell into the garden) ----------
NIGHT_TOP = (22, 28, 76); NIGHT_LOW = (104, 92, 168); NIGHT_GRASS = (70, 112, 124); NIGHT_GRASS2 = (58, 96, 110)
LAMP = (255, 214, 120); LAMP_GLOW = (255, 226, 150); MOONBEAM = (214, 220, 255)
_GLOW = {}


def glow(img, cx, cy, r, col=LAMP_GLOW, alpha=0.6):
    """Soft round glow (radial falloff) pasted onto img at 1x coords; no outline, use for lamps/stars/fireflies."""
    import numpy as np
    d = max(2, int(2 * r * SS))
    key = d
    if key not in _GLOW:
        yy, xx = np.mgrid[0:d, 0:d]
        rr = np.hypot(xx - d / 2, yy - d / 2) / (d / 2)
        _GLOW[key] = np.clip(1 - rr, 0, 1) ** 1.8
    from PIL import Image as _I
    mask = _I.fromarray((_GLOW[key] * 255 * alpha).astype("uint8"), "L")
    img.paste(col, (int((cx - r) * SS), int((cy - r) * SS)), mask)


def night_sky(p, t, top=NIGHT_TOP, low=NIGHT_LOW, stars=28, seed=3, ymax=380):
    """Dusk-to-night gradient with slowly twinkling stars."""
    soft_sky(p, top, low)
    for k in range(stars):
        x = (k * 397 + seed * 131) % W; y = 24 + (k * 211 + seed * 57) % ymax
        r = 4 + 2 * (0.5 + 0.5 * math.sin(t * 0.9 + k * 1.7))
        p.star(x, y, r * 1.6, (255, 246, 196), rot=45)


def sky_col_at(y, top=NIGHT_TOP, low=NIGHT_LOW, bands=12):
    """Colour of soft_sky(top, low) at height y (to cut a crescent moon over a gradient)."""
    k = min(bands - 1, int(y / (H / bands)))
    return lerp_col(top, low, k / (bands - 1))


def firefly(p, img, x, y, t, k=0):
    """A tiny firefly with a soft, slowly pulsing glow (no flashing). Drifts gently around (x,y)."""
    fx = x + 18 * math.sin(t * 0.5 + k * 2.1); fy = y + 10 * math.sin(t * 0.7 + k * 1.3)
    a = 0.45 + 0.2 * math.sin(t * 1.1 + k)
    glow(img, fx, fy, 22, (255, 240, 150), a)
    p.ell(fx, fy, 5, 5, (255, 246, 170), ol=None)
    return fx, fy


def moonbeam(p, x0, y0, x1, y1, w0=30, w1=80, k=1.0, col=MOONBEAM):
    """Soft pale beam from (x0,y0) (narrow, w0) to (x1,y1) (wide, w1); k 0..1 grows it downward."""
    if k <= 0.02:
        return
    ex, ey = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
    ww = w0 + (w1 - w0) * k
    L = max(1e-6, math.hypot(ex - x0, ey - y0)); nx, ny = -(ey - y0) / L, (ex - x0) / L
    for sc, c in ((1.0, lerp_col(col, (120, 120, 200), 0.45)), (0.55, col)):
        p.poly([(x0 + nx * w0 * sc, y0 + ny * w0 * sc), (ex + nx * ww * sc, ey + ny * ww * sc),
                (ex - nx * ww * sc, ey - ny * ww * sc), (x0 - nx * w0 * sc, y0 - ny * w0 * sc)], c, ol=None)


def cottage(p, x0, base, w=330, lit=1.0, wall=(214, 196, 230), roof=(140, 112, 190)):
    """Small round-roofed cottage standing on y=base, x0..x0+w, with a warm window (lit 0..1). Returns window box."""
    h = w * 0.62
    p.rect(x0, base - h, x0 + w, base, wall, r=16, w=4)
    p.poly([(x0 - 30, base - h + 10), (x0 + w / 2, base - h - w * 0.42), (x0 + w + 30, base - h + 10)], roof, w=4)
    wx0, wy0, wx1, wy1 = x0 + w * 0.18, base - h * 0.78, x0 + w * 0.6, base - h * 0.22
    p.rect(wx0, wy0, wx1, wy1, lerp_col((60, 62, 120), LAMP, lit), r=10, w=5)
    p.rect(x0 + w * 0.7, base - h * 0.6, x0 + w * 0.9, base, (170, 120, 96), r=10, w=4)
    return wx0, wy0, wx1, wy1


def bedside_lamp(p, img, x, base, on=1.0):
    """Little bedside table with a round lamp; on 0..1 sets the warm glow."""
    p.rect(x - 70, base - 110, x + 70, base, (176, 130, 104), r=12, w=4)
    p.rect(x - 8, base - 190, x + 8, base - 110, (210, 200, 230), r=4, w=3)
    if on > 0.02:
        glow(img, x, base - 210, 170, LAMP_GLOW, 0.55 * on)
    p.poly([(x - 56, base - 180), (x - 36, base - 250), (x + 36, base - 250), (x + 56, base - 180)],
           lerp_col((150, 140, 190), LAMP, on), w=4)


def moon_face(p, img, cx, cy, r, t=0.0):
    """Big friendly full moon with sleepy-happy closed eyes, a smile and a soft halo."""
    glow(img, cx, cy, r * 2.0, (226, 228, 255), 0.32 + 0.04 * math.sin(t * 0.8))
    p.ell(cx, cy, r, r, (255, 244, 200), ol=(226, 198, 130), w=4)
    for dx, dy, rr in [(-0.42, -0.45, 0.14), (0.5, -0.2, 0.1), (0.3, 0.55, 0.12), (-0.55, 0.35, 0.08)]:
        p.ell(cx + dx * r, cy + dy * r, rr * r, rr * r, (246, 230, 176), ol=None)
    for side in (-1, 1):
        p.arc(cx + side * 0.3 * r, cy - 0.04 * r, 0.13 * r, 0.1 * r, 200, 340, INK, max(3, 0.05 * r))
        p.ell(cx + side * 0.48 * r, cy + 0.2 * r, 0.12 * r, 0.07 * r, (255, 196, 176), ol=None)
    p.arc(cx, cy + 0.2 * r, 0.2 * r, 0.14 * r, 20, 160, INK, max(3, 0.05 * r))


# ---------- add-ons: engine/addons/2d/<name>.py (side characters and props added by runs) ----------
# Every file there defines one function with the file's name, e.g. duck.py -> duck(p, x, y, s=1.0, t=0.0, **pose);
# it is loaded here so `from engine.kit import *` gives it to scenes.py. Template: engine/addons/2d/_template.py.
# A file that fails to load, or whose name clashes with a kit function, is skipped with a warning.
ADDONS_2D = {}


def _load_addons():
    import glob, importlib.util, os, sys
    for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "addons", "2d", "*.py"))):
        name = os.path.basename(f)[:-3]
        if name.startswith("_"):
            continue
        if name in globals():
            print(f"[kit] add-on '{name}' skipped: kit already has '{name}'", file=sys.stderr); continue
        try:
            spec = importlib.util.spec_from_file_location(f"engine.addons2d.{name}", f)
            mod = importlib.util.module_from_spec(spec); sys.modules[spec.name] = mod; spec.loader.exec_module(mod)
            fn = getattr(mod, name)
        except Exception as e:
            print(f"[kit] add-on '{name}' failed to load: {type(e).__name__}: {e}", file=sys.stderr); continue
        globals()[name] = fn; ADDONS_2D[name] = mod
        for alias in getattr(mod, "ALIASES", []):
            globals().setdefault(alias, fn)


_load_addons()
