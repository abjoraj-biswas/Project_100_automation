"""Motion graphics for the news videos (Python + PIL, no characters, no photos/logos/likenesses).

Every beat of a video becomes TRANSPARENT overlay clips (ProRes 4444 .mov with alpha) on fixed tracks, plus one
full-frame background clip (H.264) for the whole video:

  V1 BG        bg.mp4                 animated gradient, tinted per story category (opaque)
  V2 GFX       gfx_<beat>.mov         the beat's template: hook text, headline card, big number, map pin, icons, chart,
                                      option cards + countdown ring + reveal, true/false, poll bars, agree/disagree,
                                      score badge, title card, call to action
  V3 CHROME    chrome_<beat>.mov      brand + date, story progress bar, running score badge, source line
  V4 CAPTIONS  cap_<beat>.mov         burned-in captions (script text, current word highlighted)
  V5 FX        wipe_<n>.mov           story-change wipe (0.6 s) centred on each story's first cut

The same templates draw 16:9 (1920x1080) and 9:16 (1080x1920). In 9:16 key content stays out of the bottom 20 %
and the right-hand strip (YouTube buttons): see Layout.safe.
"""
import json, math, os, re, subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = "/System/Library/Fonts/Supplemental"
F_BLACK = os.path.join(FONT_DIR, "Arial Black.ttf")
F_BOLD = os.path.join(FONT_DIR, "Arial Bold.ttf")
F_UNI = os.path.join(FONT_DIR, "Arial Unicode.ttf")
FALLBACK_CHARS = set("₹€✓✗→←↑↓•")
MAP_FILE = os.path.join(ROOT, "assets", "news", "countries.json")

DEFAULT_PALETTE = dict(bg=(11, 16, 36), bg2=(24, 36, 82), panel=(255, 255, 255), ink=(14, 18, 34), text=(255, 255, 255),
                       accent=(255, 204, 0), good=(40, 210, 120), bad=(255, 72, 88), a=(0, 186, 255), b=(255, 122, 0),
                       c=(180, 110, 255), d=(255, 90, 160), india=(255, 153, 51), global_=(0, 170, 200))
CAT_TINT = {"politics": (110, 90, 255), "business": (0, 170, 120), "tech": (0, 150, 255), "science": (150, 80, 255),
            "sports": (255, 120, 0), "climate": (30, 170, 90), "health": (255, 70, 120), "culture": (255, 90, 200), "entertainment": (255, 90, 200),
            "world": (0, 150, 200)}
OPT_KEYS = ["a", "b", "c", "d"]


# ---------------------------------------------------------------- basics
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(k):
    k = clamp(k)
    return k * k * (3 - 2 * k)


def ease_out(k):
    k = clamp(k)
    return 1 - (1 - k) ** 3


def back_out(k, s=1.4):
    k = clamp(k) - 1
    return 1 + (s + 1) * k ** 3 + s * k ** 2


def prog(t, t0, d=0.45):
    """0..1 progress of an animation that starts at t0 and lasts d seconds."""
    return clamp((t - t0) / d) if d > 0 else float(t >= t0)


@lru_cache(maxsize=256)
def font(path, size):
    return ImageFont.truetype(path, max(8, int(size)))


def rgba(c, a=255):
    return (int(c[0]), int(c[1]), int(c[2]), int(a))


def mix(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


class Layout:
    """Geometry for one orientation. u = 1 px at the 1080-px short side; safe = (x0, y0, x1, y1) for key content."""

    def __init__(self, w, h):
        self.W, self.H = w, h
        self.portrait = h > w
        self.u = min(w, h) / 1080
        if self.portrait:   # out of the bottom 20 % and the right strip (Shorts buttons), below the top bar
            self.safe = (60, 150, w - 150, int(h * 0.80) - 10)
        else:
            self.safe = (90, 60, w - 90, h - 60)
        self.cx = (self.safe[0] + self.safe[2]) / 2
        # captions sit in a band near the bottom; key content stays above `bottom`
        self.cap_cy = h * 0.72 if self.portrait else h - 105 * self.u
        self.bottom = (self.cap_cy - 115 * self.u) if self.portrait else (self.cap_cy - 95 * self.u)

    @property
    def sw(self):
        return self.safe[2] - self.safe[0]


# ---------------------------------------------------------------- text
def text_w(s, f):
    return f.getlength(s)


def draw_text(d, xy, s, f, fill, anchor="la"):
    """Text with per-character fallback (₹ ✓ ...) to Arial Unicode."""
    if not any(ch in FALLBACK_CHARS for ch in s):
        d.text(xy, s, font=f, fill=fill, anchor=anchor)
        return
    fu = font(F_UNI, f.size)
    total = sum((fu if ch in FALLBACK_CHARS else f).getlength(ch) for ch in s)
    x, y = xy
    if anchor[0] == "m":
        x -= total / 2
    elif anchor[0] == "r":
        x -= total
    for ch in s:
        ff = fu if ch in FALLBACK_CHARS else f
        d.text((x, y), ch, font=ff, fill=fill, anchor="l" + anchor[1])
        x += ff.getlength(ch)


def wrap(s, f, maxw):
    lines, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if cur and f.getlength(t) > maxw:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def fit(s, path, maxw, maxh, size, min_size=20, spacing=1.12, max_lines=4):
    """Largest font size (<= size) at which s wraps into maxw x maxh. -> (font, lines, line height)."""
    sz = size
    while True:
        f = font(path, sz)
        lines = wrap(s, f, maxw)
        lh = sz * spacing
        if (len(lines) * lh <= maxh and len(lines) <= max_lines and all(f.getlength(x) <= maxw for x in lines)) \
                or sz <= min_size:
            return f, lines, lh
        sz = int(sz * 0.92)


# ---------------------------------------------------------------- sprites (drawn 2x, cached, downscaled: smooth edges)
_SPRITES = {}


def sprite(key, w, h, draw_fn):
    """Cached RGBA sprite of w x h px: draw_fn(d, img, k) draws at 2x scale (k = 2)."""
    key = (key, int(w), int(h))
    if key in _SPRITES:
        return _SPRITES[key]
    k = 2
    big = Image.new("RGBA", (max(1, int(w * k)), max(1, int(h * k))), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(big), big, k)
    im = big.resize((max(1, int(w)), max(1, int(h))), Image.LANCZOS)
    if len(_SPRITES) > 600:
        _SPRITES.clear()
    _SPRITES[key] = im
    return im


def paste(dst, im, x, y, alpha=1.0, scale=1.0, anchor="mm"):
    """Composite sprite im onto dst at (x, y) (anchor mm = centre, lt = top-left), with opacity and scale."""
    if alpha <= 0.003 or scale <= 0.01:
        return
    if abs(scale - 1) > 0.005:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if alpha < 0.997:
        a = im.getchannel("A").point(lambda v: int(v * alpha))
        im = im.copy(); im.putalpha(a)
    if anchor == "mm":
        x, y = x - im.width / 2, y - im.height / 2
    elif anchor == "mt":
        x = x - im.width / 2
    elif anchor == "lm":
        y = y - im.height / 2
    x, y = int(round(x)), int(round(y))
    # crop to the destination (alpha_composite needs the sprite inside)
    x0, y0 = max(0, -x), max(0, -y)
    x1, y1 = min(im.width, dst.width - x), min(im.height, dst.height - y)
    if x1 <= x0 or y1 <= y0:
        return
    if (x0, y0, x1, y1) != (0, 0, im.width, im.height):
        im = im.crop((x0, y0, x1, y1))
    dst.alpha_composite(im, (x + x0, y + y0))


def card(w, h, fill, r=None, outline=None, ow=0, shadow=True):
    """Rounded panel sprite (with soft drop shadow)."""
    r = r if r is not None else min(w, h) * 0.18
    pad = 24 if shadow else 0

    def fn(d, img, k):
        if shadow:
            sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh).rounded_rectangle([pad * k, (pad + 10) * k, (pad + w) * k, (pad + h + 6) * k],
                                                 radius=r * k, fill=(0, 0, 0, 110))
            img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10 * k)))
        d.rounded_rectangle([pad * k, pad * k, (pad + w) * k, (pad + h) * k], radius=r * k, fill=rgba(fill),
                            outline=rgba(outline) if outline else None, width=int(ow * k))
    return sprite(("card", w, h, tuple(fill), r, tuple(outline) if outline else None, ow, shadow), w + 2 * pad,
                  h + 2 * pad, fn)


def label_sprite(s, path, size, fill, bg=None, padx=0.55, pady=0.28, r=None):
    """Text (optionally on a pill). -> sprite."""
    f = font(path, size)
    tw = text_w(s, f) + (sum(font(F_UNI, size).getlength(c) - f.getlength(c) for c in s if c in FALLBACK_CHARS))
    px, py = (size * padx, size * pady) if bg else (2, 2)
    w, h = tw + 2 * px, size * 1.18 + 2 * py

    def fn(d, img, k):
        if bg:
            d.rounded_rectangle([0, 0, w * k - 1, h * k - 1], radius=(r if r is not None else h / 2) * k, fill=rgba(bg))
        draw_text(d, (w * k / 2, h * k / 2), s, font(path, size * k), rgba(fill), anchor="mm")
    return sprite(("label", s, path, size, tuple(fill), tuple(bg) if bg else None, padx, pady, r), w, h, fn)


def text_block(s, path, maxw, maxh, size, fill, align="m", min_size=20, max_lines=4):
    f, lines, lh = fit(s, path, maxw, maxh, size, min_size=min_size, max_lines=max_lines)
    w = max(text_w(x, f) for x in lines) + 8
    h = lh * len(lines) + f.size * 0.2

    def fn(d, img, k):
        fk = font(path, f.size * k)
        for i, ln in enumerate(lines):
            y = (i * lh + lh / 2) * k
            if align == "m":
                draw_text(d, (w * k / 2, y), ln, fk, rgba(fill), anchor="mm")
            else:
                draw_text(d, (4 * k, y), ln, fk, rgba(fill), anchor="lm")
    return sprite(("tb", s, path, int(maxw), int(maxh), size, tuple(fill), align, min_size, max_lines), w, h, fn)


# ---------------------------------------------------------------- icons (simple vector pictograms)
def icon(name, size, col=(255, 255, 255), bg=None):
    """Round icon badge. names: politics business tech science sports climate health culture world money chart globe
    building rocket chip trophy leaf heart star ballot plane gavel people calendar question pin oil"""
    def fn(d, img, k):
        s = size * k
        if bg:
            d.ellipse([0, 0, s - 1, s - 1], fill=rgba(bg))
        c = rgba(col); m = s * 0.22; L, T, R, B = m, m, s - m, s - m; cx, cy = s / 2, s / 2; lw = max(2, int(s * 0.06))
        n = {"business": "chart", "politics": "building", "tech": "chip", "science": "rocket", "sports": "trophy",
             "climate": "leaf", "health": "heart", "culture": "star", "entertainment": "star", "world": "globe"}.get(name, name)
        if n == "chart":
            for i, hgt in enumerate((0.35, 0.6, 0.85)):
                x0 = L + i * (R - L) / 3 + s * 0.02
                d.rectangle([x0, B - (B - T) * hgt, x0 + (R - L) / 3 - s * 0.05, B], fill=c)
        elif n == "money":
            d.ellipse([L, T, R, B], outline=c, width=lw)
            draw_text(d, (cx, cy), "₹", font(F_UNI, s * 0.42), c, anchor="mm")
        elif n == "oil":
            d.polygon([(cx, T), (R - s * 0.08, cy + s * 0.08), (L + s * 0.08, cy + s * 0.08)], fill=c)
            d.ellipse([L + s * 0.08, cy - s * 0.12, R - s * 0.08, B], fill=c)
        elif n == "building":
            d.polygon([(L, T + s * 0.14), (cx, T - s * 0.02), (R, T + s * 0.14)], fill=c)
            for i in range(4):
                x0 = L + s * 0.03 + i * (R - L - s * 0.06) / 4
                d.rectangle([x0 + s * 0.02, T + s * 0.2, x0 + (R - L) / 4 - s * 0.06, B - s * 0.08], fill=c)
            d.rectangle([L, B - s * 0.07, R, B], fill=c)
        elif n == "chip":
            d.rounded_rectangle([L + s * 0.08, T + s * 0.08, R - s * 0.08, B - s * 0.08], radius=s * 0.05, outline=c, width=lw)
            d.rectangle([cx - s * 0.1, cy - s * 0.1, cx + s * 0.1, cy + s * 0.1], fill=c)
            for i in range(3):
                o = L + s * 0.16 + i * s * 0.14
                for a, b_ in (((o, T - s * 0.02), (o, T + s * 0.08)), ((o, B - s * 0.08), (o, B + s * 0.02)),
                              ((L - s * 0.02, o), (L + s * 0.08, o)), ((R - s * 0.08, o), (R + s * 0.02, o))):
                    d.line([a, b_], fill=c, width=lw)
        elif n == "rocket":
            d.ellipse([cx - s * 0.12, T, cx + s * 0.12, B - s * 0.1], fill=c)
            d.polygon([(cx - s * 0.12, B - s * 0.3), (cx - s * 0.26, B), (cx - s * 0.08, B - s * 0.16)], fill=c)
            d.polygon([(cx + s * 0.12, B - s * 0.3), (cx + s * 0.26, B), (cx + s * 0.08, B - s * 0.16)], fill=c)
            if bg:
                d.ellipse([cx - s * 0.05, cy - s * 0.12, cx + s * 0.05, cy - s * 0.02], fill=rgba(bg))
        elif n == "trophy":
            d.pieslice([L + s * 0.06, T - s * 0.2, R - s * 0.06, cy + s * 0.1], 0, 180, fill=c)
            d.rectangle([cx - s * 0.04, cy + s * 0.05, cx + s * 0.04, B - s * 0.08], fill=c)
            d.rectangle([cx - s * 0.16, B - s * 0.09, cx + s * 0.16, B], fill=c)
            d.arc([L - s * 0.06, T, L + s * 0.16, cy - s * 0.04], 90, 270, fill=c, width=lw)
            d.arc([R - s * 0.16, T, R + s * 0.06, cy - s * 0.04], 270, 90, fill=c, width=lw)
        elif n == "leaf":
            d.chord([L, T, R + s * 0.2, B + s * 0.2], 180, 270, fill=c)
            d.chord([L - s * 0.2, T - s * 0.2, R, B], 0, 90, fill=c)
            d.line([(L, B), (R, T)], fill=rgba(bg) if bg else (0, 0, 0, 0), width=lw)
        elif n == "heart":
            r = (R - L) / 4
            d.ellipse([L, T + s * 0.04, cx + s * 0.02, T + 2 * r + s * 0.08], fill=c)
            d.ellipse([cx - s * 0.02, T + s * 0.04, R, T + 2 * r + s * 0.08], fill=c)
            d.polygon([(L + s * 0.01, T + r + s * 0.14), (R - s * 0.01, T + r + s * 0.14), (cx, B)], fill=c)
        elif n == "star":
            pts = []
            for i in range(10):
                rr = (R - L) / 2 if i % 2 == 0 else (R - L) / 5
                a = math.radians(-90 + i * 36)
                pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a) + s * 0.02))
            d.polygon(pts, fill=c)
        elif n == "globe":
            d.ellipse([L, T, R, B], outline=c, width=lw)
            d.ellipse([cx - (R - L) * 0.22, T, cx + (R - L) * 0.22, B], outline=c, width=lw)
            d.line([(L, cy), (R, cy)], fill=c, width=lw)
            d.line([(L + s * 0.06, cy - s * 0.16), (R - s * 0.06, cy - s * 0.16)], fill=c, width=lw)
            d.line([(L + s * 0.06, cy + s * 0.16), (R - s * 0.06, cy + s * 0.16)], fill=c, width=lw)
        elif n == "ballot":
            d.rectangle([L, cy, R, B], fill=c)
            d.rectangle([cx - s * 0.12, T, cx + s * 0.12, cy + s * 0.06], outline=c, width=lw)
            if bg:
                d.rectangle([L + s * 0.12, cy + s * 0.06, R - s * 0.12, cy + s * 0.1], fill=rgba(bg))
        elif n == "plane":
            d.polygon([(cx, T - s * 0.04), (cx + s * 0.06, cy), (R + s * 0.04, cy + s * 0.1), (R + s * 0.04, cy + s * 0.16),
                       (cx + s * 0.06, cy + s * 0.1), (cx + s * 0.04, B - s * 0.08), (cx + s * 0.14, B),
                       (cx - s * 0.14, B), (cx - s * 0.04, B - s * 0.08), (cx - s * 0.06, cy + s * 0.1),
                       (L - s * 0.04, cy + s * 0.16), (L - s * 0.04, cy + s * 0.1), (cx - s * 0.06, cy)], fill=c)
        elif n == "gavel":
            d.polygon([(L + s * 0.05, T + s * 0.25), (L + s * 0.25, T + s * 0.05), (cx + s * 0.1, T + s * 0.3),
                       (cx - s * 0.1, cy + s * 0.0)], fill=c)
            d.line([(cx - s * 0.02, cy - s * 0.06), (R, B - s * 0.1)], fill=c, width=lw * 2)
            d.rectangle([L, B - s * 0.06, cx, B], fill=c)
        elif n == "people":
            for dx, sc in ((-0.17, 0.8), (0.17, 0.8), (0, 1.0)):
                x = cx + dx * s; r = s * 0.1 * sc
                d.ellipse([x - r, cy - s * 0.2 * sc - r, x + r, cy - s * 0.2 * sc + r], fill=c)
                d.pieslice([x - s * 0.17 * sc, cy - s * 0.02, x + s * 0.17 * sc, cy + s * 0.32 * sc], 180, 360, fill=c)
        elif n == "calendar":
            d.rounded_rectangle([L, T + s * 0.06, R, B], radius=s * 0.05, outline=c, width=lw)
            d.rectangle([L, T + s * 0.06, R, T + s * 0.2], fill=c)
            for i in range(3):
                for j in range(2):
                    x = L + s * 0.1 + i * (R - L - s * 0.2) / 2; y = T + s * 0.3 + j * s * 0.17
                    d.rectangle([x - s * 0.03, y - s * 0.03, x + s * 0.03, y + s * 0.03], fill=c)
        elif n == "pin":
            d.ellipse([cx - s * 0.2, T, cx + s * 0.2, T + s * 0.4], fill=c)
            d.polygon([(cx - s * 0.17, T + s * 0.28), (cx + s * 0.17, T + s * 0.28), (cx, B)], fill=c)
        else:  # question
            draw_text(d, (cx, cy), "?", font(F_BLACK, s * 0.6), c, anchor="mm")
    return sprite(("icon", name, size, tuple(col), tuple(bg) if bg else None), size, size, fn)


# ---------------------------------------------------------------- map
@lru_cache(maxsize=1)
def map_data():
    return json.load(open(MAP_FILE))


ALIASES = {"us": "united states of america", "usa": "united states of america", "u.s.": "united states of america",
           "united states": "united states of america", "america": "united states of america", "uk": "united kingdom",
           "britain": "united kingdom", "england": "united kingdom", "russia": "russia", "china": "china",
           "south korea": "south korea", "north korea": "north korea", "uae": "united arab emirates",
           "west bank": "palestine", "gaza": "palestine", "palestinian territories": "palestine",
           "czech republic": "czechia", "ivory coast": "ivory coast", "dr congo": "democratic republic of the congo"}

CITIES = {  # name: (lon, lat): pins for Indian cities / states (rough centres) and a few world capitals
    "delhi": (77.21, 28.61), "new delhi": (77.21, 28.61), "mumbai": (72.88, 19.08), "kolkata": (88.36, 22.57),
    "chennai": (80.27, 13.08), "bengaluru": (77.59, 12.97), "bangalore": (77.59, 12.97), "hyderabad": (78.49, 17.39),
    "ahmedabad": (72.57, 23.02), "pune": (73.86, 18.52), "jaipur": (75.79, 26.91), "lucknow": (80.95, 26.85),
    "patna": (85.14, 25.59), "bhopal": (77.41, 23.26), "chandigarh": (76.78, 30.73), "guwahati": (91.74, 26.14),
    "thiruvananthapuram": (76.94, 8.52), "kochi": (76.27, 9.93), "srinagar": (74.80, 34.08), "bhubaneswar": (85.82, 20.30),
    "ranchi": (85.31, 23.34), "raipur": (81.63, 21.25), "dehradun": (78.03, 30.32), "shimla": (77.17, 31.10),
    "panaji": (73.83, 15.49), "goa": (74.0, 15.4), "imphal": (93.94, 24.82), "shillong": (91.89, 25.58),
    "gangtok": (88.61, 27.33), "agartala": (91.28, 23.83), "aizawl": (92.72, 23.73), "kohima": (94.11, 25.67),
    "itanagar": (93.62, 27.08), "leh": (77.58, 34.15), "varanasi": (82.97, 25.32), "amritsar": (74.87, 31.63),
    "kerala": (76.3, 10.4), "tamil nadu": (78.4, 11.1), "karnataka": (75.7, 14.7), "maharashtra": (75.7, 19.6),
    "gujarat": (71.6, 22.7), "rajasthan": (73.8, 26.6), "uttar pradesh": (80.6, 27.0), "bihar": (85.6, 25.7),
    "west bengal": (87.9, 23.0), "odisha": (84.4, 20.5), "assam": (92.8, 26.3), "telangana": (79.0, 17.9),
    "andhra pradesh": (79.7, 15.6), "madhya pradesh": (78.6, 23.5), "punjab": (75.4, 30.9), "haryana": (76.1, 29.2),
    "jharkhand": (85.5, 23.6), "chhattisgarh": (81.9, 21.3), "uttarakhand": (79.2, 30.1), "himachal pradesh": (77.2, 31.9),
    "jammu and kashmir": (75.0, 33.6), "ladakh": (77.6, 34.2), "manipur": (93.9, 24.7), "sikkim": (88.5, 27.5),
    "washington": (-77.04, 38.91), "london": (-0.13, 51.51), "beijing": (116.40, 39.90), "moscow": (37.62, 55.76),
    "tokyo": (139.69, 35.69), "paris": (2.35, 48.86), "berlin": (13.40, 52.52), "dubai": (55.27, 25.20),
    "islamabad": (73.05, 33.68), "dhaka": (90.41, 23.81), "kathmandu": (85.32, 27.72), "colombo": (79.86, 6.93),
    "geneva": (6.14, 46.20), "brussels": (4.35, 50.85), "kyiv": (30.52, 50.45), "new york": (-74.0, 40.71),
}


def find_place(name):
    """-> (lon, lat, kind) for a country / Indian state or city / world city name, else None."""
    if not name:
        return None
    n = name.strip().lower()
    if n in CITIES:
        return (*CITIES[n], "city")
    n = ALIASES.get(n, n)
    for c in map_data()["countries"]:
        if c["name"].lower() == n or (c.get("iso") or "").lower() == n:
            return (*c["label"], "country")
    for c in map_data()["countries"]:
        if n in c["name"].lower():
            return (*c["label"], "country")
    return None


WORLD_BOX = (-170, 75, 190, -56)        # lon0, lat1, lon1, lat0
INDIA_BOX = (64.5, 37.8, 99.5, 5.5)


def map_sprite(kind, w, h, col_land, col_line, highlight=None, hl_col=None):
    """kind 'india' (India and neighbours, detail rings) or 'world'. Equirectangular, letterboxed into w x h."""
    lon0, lat1, lon1, lat0 = INDIA_BOX if kind == "india" else WORLD_BOX
    sx = w / (lon1 - lon0); sy = h / (lat1 - lat0)
    s = min(sx, sy * (1.0 if kind == "world" else 1.0))
    ox = (w - (lon1 - lon0) * s) / 2; oy = (h - (lat1 - lat0) * s) / 2

    def fn(d, img, k):
        for c in map_data()["countries"]:
            rings = c["detail"] if kind == "india" and c["detail"] else c["world"]
            is_hl = highlight and c["name"].lower() == highlight
            fill = rgba(hl_col if is_hl else col_land)
            for r in rings:
                pts = [((ox + (x - lon0) * s) * k, (oy + (lat1 - y) * s) * k) for x, y in r]
                if kind == "india" and not any(-50 < p[0] < (w + 50) * k and -50 < p[1] < (h + 50) * k for p in pts):
                    continue
                d.polygon(pts, fill=fill, outline=rgba(col_line), width=max(1, int(1.2 * k)))
    im = sprite(("map", kind, w, h, tuple(col_land), tuple(col_line), highlight, tuple(hl_col) if hl_col else None), w, h, fn)
    return im, (lambda lon, lat: (ox + (lon - lon0) * s, oy + (lat1 - lat) * s))


# ---------------------------------------------------------------- numbers
def fmt_number(v, decimals=0):
    if decimals:
        return f"{v:,.{decimals}f}"
    return f"{int(round(v)):,}"


# ---------------------------------------------------------------- the beat context
class Ctx:
    """Everything a template needs: layout, palette, the beat, its timings (relative to the beat's start) and the video
    (stories, story index, reveal times for the score)."""

    def __init__(self, video, beat, L, pal):
        self.v, self.b, self.L, self.pal = video, beat, L, pal
        self.T = beat["_t"]            # dict: dur, q0, q1 (question voice), h0, h1 (hold), r0, r1 (reveal voice)
        self.u = L.u

    def P(self, key):
        return tuple(self.pal.get(key, DEFAULT_PALETTE.get(key, (255, 255, 255))))


# ---------------------------------------------------------------- templates (GFX track)
def _intro(t, d=0.45):
    return ease_out(prog(t, 0.05, d))


def _question_card(img, C, t, text, y, maxh=None, kicker=None, kcol=None):
    L, u = C.L, C.u
    w = L.sw * (0.94 if L.portrait else 0.80)
    maxh = maxh or (330 if L.portrait else 230) * u
    tb = text_block(text, F_BLACK, w - 80 * u, maxh, (64 if L.portrait else 58) * u, C.P("ink"))
    h = tb.height + 70 * u
    k = _intro(t)
    paste(img, card(w, h, C.P("panel"), r=28 * u), L.cx, y + h / 2 + (1 - k) * 60 * u, alpha=k)
    paste(img, tb, L.cx, y + h / 2 + (1 - k) * 60 * u, alpha=k)
    if kicker:
        kl = label_sprite(kicker, F_BLACK, 30 * u, C.P("ink"), bg=kcol or C.P("accent"))
        paste(img, kl, L.cx - w / 2 + kl.width / 2 + 24 * u, y - 4 * u + (1 - k) * 60 * u, alpha=k)
    return y + h


def _countdown(img, C, t, cx, cy, r):
    """3-2-1 ring during the silent hold (h0..h1)."""
    h0, h1 = C.T.get("h0"), C.T.get("h1")
    if h0 is None or not (h0 - 0.1 <= t < h1 + 0.25):
        return
    hold = max(0.5, h1 - h0)
    rem = clamp((h1 - t) / hold)
    n = max(1, math.ceil(rem * 3 - 1e-6)) if t < h1 else 0
    a = clamp((t - h0 + 0.1) / 0.2) * (1 - clamp((t - h1) / 0.25))
    key = ("cd", int(r), n, round(rem, 2))

    def fn(d, im, k):
        s = r * 2 * k; lw = int(r * 0.16 * k)
        d.ellipse([lw, lw, s - lw, s - lw], fill=rgba(C.P("ink"), 230))
        d.arc([lw, lw, s - lw, s - lw], -90, -90 + 360 * rem, fill=rgba(C.P("accent")), width=lw)
        if n:
            draw_text(d, (s / 2, s / 2), str(n), font(F_BLACK, r * 1.0 * k), rgba(C.P("text")), anchor="mm")
    sp = sprite(key, r * 2, r * 2, fn)
    frac = (rem * 3) % 1
    paste(img, sp, cx, cy, alpha=a, scale=1 + 0.08 * ease_out(frac))


def _options(img, C, t, options, answer, y0, y1, labels=None, cols=None, big=False):
    """Option cards A-D; on reveal the answer turns green with a tick, the others dim."""
    L, u = C.L, C.u
    n = len(options)
    r0 = C.T.get("r0", 1e9)
    rev = ease_out(prog(t, r0 - 0.05, 0.35))
    two_col = (not L.portrait) and n >= 3
    rows = math.ceil(n / 2) if two_col else n
    gap = 22 * u
    w = (L.sw * 0.80 - gap) / 2 if two_col else L.sw * (0.94 if L.portrait else 0.70)
    h = min((y1 - y0 - gap * (rows - 1)) / rows, (170 if big else 130) * u)
    for i, opt in enumerate(options):
        col = i % 2 if two_col else 0
        row = i // 2 if two_col else i
        x = (L.cx - (w + gap) / 2 + col * (w + gap)) if two_col else L.cx
        y = y0 + row * (h + gap) + h / 2
        k = back_out(prog(t, 0.25 + 0.12 * i, 0.4))
        if k <= 0:
            continue
        good = (i == answer)
        fill = mix(C.P("panel"), C.P("good"), rev) if good else mix(C.P("panel"), (120, 126, 150), rev * 0.8)
        key = (labels or "ABCD")[i]
        tagc = (cols or [C.P(OPT_KEYS[j]) for j in range(4)])[i]
        paste(img, card(w, h, fill, r=h * 0.3), x, y, alpha=clamp(k), scale=0.85 + 0.15 * clamp(k))
        tag = label_sprite(key, F_BLACK, h * 0.42, (255, 255, 255), bg=tagc, padx=0.45, pady=0.18)
        paste(img, tag, x - w / 2 + 24 * u + tag.width / 2, y, alpha=clamp(k))
        tb = text_block(opt, F_BOLD if len(opt) > 18 else F_BLACK, w - tag.width - 90 * u, h - 20 * u,
                        (h * 0.38), C.P("ink"), align="l", max_lines=2)
        paste(img, tb, x - w / 2 + 40 * u + tag.width, y, alpha=clamp(k), anchor="lm")
        if good and rev > 0:
            tick = label_sprite("✓", F_UNI, h * 0.5, (255, 255, 255), bg=C.P("good"), padx=0.3, pady=0.05)
            paste(img, tick, x + w / 2 - 20 * u - tick.width / 2, y, alpha=rev, scale=back_out(rev))


def _plus_one(img, C, t, x, y):
    r0 = C.T.get("r0")
    if r0 is None:
        return
    k = prog(t, r0 + 0.35, 0.4)
    if k <= 0:
        return
    sp = label_sprite("+1 if you got it!", F_BLACK, 40 * C.u, C.P("ink"), bg=C.P("accent"))
    paste(img, sp, x, y, alpha=k, scale=back_out(k))


def _arrow_down(img, C, t, x, y, col=None):
    u = C.u; bounce = 10 * u * math.sin(t * 5)

    def fn(d, im, k):
        s = 70 * u * k
        d.polygon([(s * 0.25, 0), (s * 0.75, 0), (s * 0.75, s * 0.45), (s, s * 0.45), (s / 2, s), (0, s * 0.45),
                   (s * 0.25, s * 0.45)], fill=rgba(col or C.P("accent")))
    paste(img, sprite(("arrow", u, tuple(col or C.P("accent"))), 70 * u, 70 * u, fn), x, y + bounce)


def g_hook(img, C, t):
    L, u, b = C.L, C.u, C.b
    words = b.get("text") or b["narration"]
    ws = words.split()
    q1 = max(C.T.get("q1", 2.0), 0.8)
    f, lines, lh = fit(words, F_BLACK, L.sw * 0.92, (L.H * (0.42 if L.portrait else 0.48)), (112 if L.portrait else 104) * u,
                       max_lines=5)
    y = (L.safe[1] + L.bottom) / 2 - lh * len(lines) / 2 - (40 * u if L.portrait else 0)
    cat = C.v["stories"].get(b.get("story"), {}).get("category", "world") if b.get("story") else "world"
    ic = icon(cat, 150 * u, C.P("ink"), bg=C.P("accent"))
    paste(img, ic, L.cx, y - 110 * u, alpha=_intro(t), scale=back_out(prog(t, 0.0, 0.5)))
    i = 0
    for row, ln in enumerate(lines):
        lw = text_w(ln, f); x = L.cx - lw / 2
        for w in ln.split():
            k = ease_out(prog(t, 0.08 + i * min(0.12, q1 * 0.6 / max(1, len(ws))), 0.25))
            hl = w.strip("?!.,").lower() in [x.lower() for x in b.get("highlight", [])] or w.endswith("?") and row == len(lines) - 1
            sp = label_sprite(w, F_BLACK, f.size, C.P("accent") if hl else C.P("text"))
            paste(img, sp, x + sp.width / 2, y + row * lh + lh / 2 + (1 - k) * 30 * u, alpha=k)
            x += text_w(w + " ", f); i += 1


def g_title(img, C, t):
    L, u, v = C.L, C.u, C.v
    k = _intro(t, 0.5)
    y = L.safe[1] + (L.bottom - L.safe[1]) * (0.30 if L.portrait else 0.26)
    brand = label_sprite(v.get("brand", "NEWS QUIZ"), F_BLACK, (120 if L.portrait else 130) * u, C.P("ink"),
                         bg=C.P("accent"), r=24 * u)
    paste(img, brand, L.cx, y, alpha=k, scale=0.8 + 0.2 * back_out(k))
    date = label_sprite(v.get("date_label", ""), F_BLACK, 56 * u, C.P("text"))
    paste(img, date, L.cx, y + brand.height / 2 + 70 * u, alpha=ease_out(prog(t, 0.3, 0.4)))
    ns = len(v["story_order"])
    chips = [f"{ns} {'STORY' if ns == 1 else 'STORIES'}", f"{v.get('n_questions', 0)} QUESTIONS", "KEEP YOUR SCORE"]
    cy = y + brand.height / 2 + 190 * u
    for i, c in enumerate(chips):
        kk = back_out(prog(t, 0.55 + 0.15 * i, 0.4))
        sp = label_sprite(c, F_BLACK, 40 * u, C.P("ink"), bg=C.P(OPT_KEYS[i % 4]))
        if L.portrait:
            paste(img, sp, L.cx, cy + i * 95 * u, alpha=clamp(kk), scale=clamp(kk))
        else:
            paste(img, sp, L.cx + (i - 1) * 470 * u, cy, alpha=clamp(kk), scale=clamp(kk))


def _story_visual(img, C, t, vis, box):
    """box = (x0, y0, x1, y1) for the visual. kinds: number, map, icons, chart, points, text."""
    L, u = C.L, C.u
    x0, y0, x1, y1 = box; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; bw, bh = x1 - x0, y1 - y0
    kind = vis.get("kind", "icons")
    k = _intro(t - 0.2, 0.5)
    if kind == "number":
        val = float(vis.get("value", 0)); dec = int(vis.get("decimals", 0))
        cur = val * ease_out(prog(t, 0.3, 1.4))
        s = f"{vis.get('prefix', '')}{fmt_number(cur, dec)}{vis.get('suffix', '')}"
        f, lines, lh = fit(f"{vis.get('prefix', '')}{fmt_number(val, dec)}{vis.get('suffix', '')}", F_BLACK, bw * 0.95,
                           bh * 0.55, 230 * u, max_lines=1)
        paste(img, label_sprite(s, F_BLACK, f.size, C.P("accent")), cx, cy - bh * 0.1, alpha=k)
        if vis.get("label"):
            paste(img, text_block(vis["label"], F_BOLD, bw * 0.9, bh * 0.3, 52 * u, C.P("text")), cx,
                  cy + bh * 0.28, alpha=ease_out(prog(t, 0.6, 0.4)))
    elif kind == "map":
        place = vis.get("place", "")
        loc = find_place(place)
        region = vis.get("region") or ("india" if (loc and 64 < loc[0] < 100 and 5 < loc[1] < 38) else "world")
        hl = None
        if loc and loc[2] == "country":
            hl = ALIASES.get(place.strip().lower(), place.strip().lower())
        ms, proj = map_sprite(region, bw, bh, (52, 66, 120), (90, 110, 170), highlight=hl, hl_col=(70, 100, 190))
        paste(img, ms, cx, cy, alpha=k)
        if loc:
            px, py = proj(loc[0], loc[1]); px += x0; py += y0
            drop = ease_out(prog(t, 0.6, 0.45))
            for ring in range(2):
                rk = ((t - 1.0 - ring * 0.6) % 1.6) / 1.6 if t > 1.0 else 0
                if rk > 0:
                    rr = 20 * u + 70 * u * rk
                    rs = sprite(("ring", int(rr)), rr * 2, rr * 2, lambda d, im, kk, rr=rr: d.ellipse(
                        [2, 2, rr * 2 * kk - 2, rr * 2 * kk - 2], outline=rgba(C.P("accent")), width=int(5 * u * kk)))
                    paste(img, rs, px, py, alpha=(1 - rk) * 0.9)
            pin = icon("pin", 90 * u, C.P("bad"))
            paste(img, pin, px, py - 40 * u - (1 - drop) * 200 * u, alpha=drop)
            lab = label_sprite(vis.get("label") or place, F_BLACK, 40 * u, C.P("ink"), bg=C.P("panel"))
            lx = min(max(px, x0 + lab.width / 2), x1 - lab.width / 2)
            paste(img, lab, lx, py + 50 * u, alpha=ease_out(prog(t, 0.9, 0.4)))
    elif kind == "chart":
        labels = vis.get("labels", []); vals = [float(x) for x in vis.get("values", [])]
        n = max(1, len(vals)); top = max(vals) if vals else 1
        gap = bw * 0.06; bwid = min((bw - gap * (n + 1)) / n, 260 * u)
        total_w = n * bwid + (n - 1) * gap; sx = cx - total_w / 2
        base = y1 - 70 * u; maxh = bh - 170 * u
        for i, (lab, val) in enumerate(zip(labels, vals)):
            g = ease_out(prog(t, 0.3 + 0.15 * i, 0.8))
            hh = max(4, maxh * val / top * g)
            col = C.P(OPT_KEYS[i % 4])
            bar = sprite(("bar", int(bwid), int(hh), col), bwid, hh, lambda d, im, kk, hh=hh, col=col: d.rounded_rectangle(
                [0, 0, bwid * kk - 1, hh * kk - 1], radius=min(18, hh / 2) * kk, fill=rgba(col)))
            x = sx + i * (bwid + gap) + bwid / 2
            paste(img, bar, x, base - hh, anchor="mt")
            vs = f"{vis.get('prefix', '')}{fmt_number(val * g, int(vis.get('decimals', 0)))}{vis.get('suffix', '')}"
            paste(img, label_sprite(vs, F_BLACK, 46 * u, C.P("text")), x, base - hh - 36 * u, alpha=k)
            paste(img, text_block(lab, F_BOLD, bwid + gap * 0.8, 90 * u, 34 * u, C.P("text"), max_lines=2), x,
                  base + 40 * u, alpha=k)
    elif kind in ("points", "text"):
        pts = vis.get("points") or [vis.get("text", "")]
        n = len(pts); gh = min(bh / max(1, n), 150 * u)
        for i, ptxt in enumerate(pts):
            kk = ease_out(prog(t, 0.3 + 0.5 * i, 0.4))
            y = cy - (n - 1) * gh / 2 + i * gh
            w = bw * 0.95
            paste(img, card(w, gh - 22 * u, (255, 255, 255), r=22 * u), cx + (1 - kk) * 80 * u, y, alpha=kk)
            paste(img, icon("star" if i else "question", 70 * u, C.P("ink"), bg=C.P("accent")),
                  cx - w / 2 + 60 * u + (1 - kk) * 80 * u, y, alpha=kk)
            paste(img, text_block(ptxt, F_BOLD, w - 160 * u, gh - 40 * u, 44 * u, C.P("ink"), align="l", max_lines=2),
                  cx - w / 2 + 110 * u + (1 - kk) * 80 * u, y, alpha=kk, anchor="lm")
    elif kind in FOOTBALL_VISUALS:
        FOOTBALL_VISUALS[kind](img, C, t, vis, box)
    else:  # icons
        names = vis.get("icons") or ["world"]
        labs = vis.get("labels") or [""] * len(names)
        n = len(names); size = min(230 * u, bw / (n + 0.5))
        for i, (nm, lab) in enumerate(zip(names, labs + [""] * n)):
            kk = back_out(prog(t, 0.3 + 0.2 * i, 0.45))
            x = cx + (i - (n - 1) / 2) * size * 1.35 if not L.portrait or n <= 2 else cx + (i - (n - 1) / 2) * size * 1.15
            paste(img, icon(nm, size, C.P("ink"), bg=C.P(OPT_KEYS[i % 4])), x, cy - 30 * u + 6 * u * math.sin(t * 2 + i),
                  alpha=clamp(kk), scale=clamp(kk))
            if lab:
                paste(img, text_block(lab, F_BLACK, size * 1.3, 100 * u, 40 * u, C.P("text"), max_lines=2), x,
                      cy + size / 2 + 20 * u, alpha=clamp(kk))


# ---------------------------------------------------------------- football visuals (theme: palette has "pitch")
def _fb_scoreboard(img, C, t, vis, box):
    """{"kind": "scoreboard", "home": "Chelsea", "away": "Liverpool", "home_score": 3, "away_score": 0, "label": "FT"}
    A broadcast-style score bug: two name plates, a big score block that counts up, a status chip."""
    L, u = C.L, C.u
    x0, y0, x1, y1 = box; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; bw, bh = x1 - x0, y1 - y0
    k = ease_out(prog(t, 0.2, 0.5))
    w = min(bw * 0.98, 1500 * u); h = min(bh * 0.42, 210 * u)
    paste(img, card(w, h, C.P("panel"), r=26 * u), cx, cy - 20 * u, alpha=k, scale=0.9 + 0.1 * k)
    sw = h * 1.7
    paste(img, card(sw, h * 0.86, C.P("ink"), r=18 * u, shadow=False), cx, cy - 20 * u, alpha=k)
    g = ease_out(prog(t, 0.6, 1.0))
    hs, as_ = vis.get("home_score"), vis.get("away_score")
    if hs is not None and as_ is not None:
        sc = f"{round(float(hs) * g)} - {round(float(as_) * g)}"
    else:
        sc = "vs"
    paste(img, label_sprite(sc, F_BLACK, h * 0.5, C.P("accent")), cx, cy - 20 * u, alpha=k)
    side_w = (w - sw) / 2 - 30 * u
    for sgn, name, col in ((-1, vis.get("home", ""), C.P("a")), (1, vis.get("away", ""), C.P("b"))):
        x = cx + sgn * (sw / 2 + 15 * u + side_w / 2)
        paste(img, card(side_w, 14 * u, col, r=7 * u, shadow=False), x, cy - 20 * u + h * 0.34, alpha=k)
        paste(img, text_block(str(name).upper(), F_BLACK, side_w - 20 * u, h * 0.6, 58 * u, C.P("ink"), max_lines=2),
              x, cy - 30 * u, alpha=k)
    if vis.get("label"):
        lab = label_sprite(str(vis["label"]).upper(), F_BLACK, 40 * u, C.P("ink"), bg=C.P("accent"), r=12 * u)
        paste(img, lab, cx, cy - 20 * u + h / 2 + 50 * u, alpha=ease_out(prog(t, 0.9, 0.4)))


def _fb_table(img, C, t, vis, box):
    """{"kind": "table", "title": "...", "rows": [["Arsenal", 33], ["Chelsea", 30]], "suffix": " pts"}
    League-table rows: position, name, a bar that grows to the value."""
    L, u = C.L, C.u
    x0, y0, x1, y1 = box; cx = (x0 + x1) / 2; bw, bh = x1 - x0, y1 - y0
    rows = (vis.get("rows") or [])[:6]
    top = y0 + 10 * u
    if vis.get("title"):
        paste(img, label_sprite(str(vis["title"]).upper(), F_BLACK, 40 * u, C.P("ink"), bg=C.P("accent"), r=10 * u),
              cx, top + 30 * u, alpha=_intro(t, 0.4))
        top += 80 * u
    n = max(1, len(rows)); rh = min((y1 - top) / n, 120 * u)
    vals = [float(r[1]) if len(r) > 1 and str(r[1]).replace(".", "", 1).lstrip("-").isdigit() else 0 for r in rows]
    vmax = max(vals + [1])
    w = min(bw, 1500 * u)
    for i, (r, val) in enumerate(zip(rows, vals)):
        kk = ease_out(prog(t, 0.3 + 0.18 * i, 0.45))
        y = top + rh * (i + 0.5)
        paste(img, card(w, rh - 14 * u, (255, 255, 255) if i % 2 == 0 else (236, 244, 238), r=14 * u, shadow=False),
              cx + (1 - kk) * 120 * u, y, alpha=kk)
        paste(img, label_sprite(str(i + 1), F_BLACK, 40 * u, C.P("text"), bg=C.P("bg2"), r=10 * u),
              cx - w / 2 + 50 * u, y, alpha=kk)
        paste(img, text_block(str(r[0]), F_BLACK, w * 0.36, rh - 26 * u, 40 * u, C.P("ink"), align="l", max_lines=1),
              cx - w / 2 + 100 * u, y, alpha=kk, anchor="lm")
        bx0 = cx - w / 2 + w * 0.46; bmax = w * 0.38
        bl = max(6 * u, bmax * val / vmax * ease_out(prog(t, 0.5 + 0.18 * i, 0.8)))
        col = C.P(OPT_KEYS[i % 4])
        bar = sprite(("fbbar", int(bl), int(rh), col), bl, rh * 0.42, lambda d, im, k2, bl=bl, col=col: d.rounded_rectangle(
            [0, 0, bl * k2 - 1, rh * 0.42 * k2 - 1], radius=rh * 0.2 * k2, fill=rgba(col)))
        paste(img, bar, bx0, y, alpha=kk, anchor="lm")
        if len(r) > 1:
            paste(img, label_sprite(f"{vis.get('prefix', '')}{r[1]}{vis.get('suffix', '')}", F_BLACK, 40 * u, C.P("ink")),
                  cx + w / 2 - 70 * u, y, alpha=kk)


FORMATION_ROWS = {"4-4-2": [4, 4, 2], "4-3-3": [4, 3, 3], "3-5-2": [3, 5, 2], "4-2-3-1": [4, 2, 3, 1], "5-3-2": [5, 3, 2],
                  "3-4-3": [3, 4, 3], "4-1-4-1": [4, 1, 4, 1], "2-3-5": [2, 3, 5], "4-5-1": [4, 5, 1], "3-4-2-1": [3, 4, 2, 1]}


def _pitch_sprite(w, h, C):
    """A top-down pitch (stripes + white lines), goal at the bottom."""
    def draw(d, im, k):
        W_, H_ = w * k, h * k
        for i in range(8):
            d.rectangle([0, H_ * i / 8, W_, H_ * (i + 1) / 8], fill=rgba(C.P("bg2")) if i % 2 else rgba(mix(C.P("bg2"), (0, 0, 0), 0.15)))
        lw = max(2, int(4 * k)); wc = (255, 255, 255, 220)
        m = 10 * k
        d.rectangle([m, m, W_ - m, H_ - m], outline=wc, width=lw)
        d.line([m, H_ / 2, W_ - m, H_ / 2], fill=wc, width=lw)
        r = min(W_, H_) * 0.12
        d.ellipse([W_ / 2 - r, H_ / 2 - r, W_ / 2 + r, H_ / 2 + r], outline=wc, width=lw)
        for y_, sgn in ((m, 1), (H_ - m, -1)):
            bx = W_ * 0.22; by = H_ * 0.14
            d.rectangle([W_ / 2 - bx, min(y_, y_ + sgn * by), W_ / 2 + bx, max(y_, y_ + sgn * by)], outline=wc, width=lw)
    return sprite(("pitch", int(w), int(h)), w, h, draw)


def _fb_formation(img, C, t, vis, box):
    """{"kind": "formation", "formation": "4-3-3", "label": "..."}: a pitch with the shape's player dots."""
    L, u = C.L, C.u
    x0, y0, x1, y1 = box; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; bw, bh = x1 - x0, y1 - y0
    ph = bh * 0.86; pw = min(bw * 0.9, ph * 0.72 if not L.portrait else bw * 0.9)
    k = _intro(t - 0.1, 0.5)
    paste(img, _pitch_sprite(pw, ph, C), cx, cy - bh * 0.04, alpha=k)
    f = str(vis.get("formation", "4-4-2"))
    rows = FORMATION_ROWS.get(f) or [int(x) for x in re.findall(r"\d", f)] or [4, 4, 2]
    lines = [1] + rows                                   # goalkeeper first (bottom)
    top, bot = cy - bh * 0.04 - ph / 2, cy - bh * 0.04 + ph / 2
    r = min(pw, ph) * 0.045
    for li, nrow in enumerate(lines):
        y = bot - ph * (0.08 + 0.84 * li / max(1, len(lines) - 1) * 0.92)
        for j in range(nrow):
            x = cx + (j - (nrow - 1) / 2) * pw / (nrow + 0.6)
            kk = back_out(prog(t, 0.3 + 0.12 * li + 0.04 * j, 0.4))
            dot = sprite(("fbdot", int(r), C.P("accent") if li else C.P("b")), r * 2, r * 2,
                         lambda d, im, k2, col=(C.P("accent") if li else C.P("b")): d.ellipse(
                             [1, 1, r * 2 * k2 - 1, r * 2 * k2 - 1], fill=rgba(col), outline=(10, 26, 16, 255), width=max(2, int(3 * k2))))
            paste(img, dot, x, y, alpha=clamp(kk), scale=clamp(kk))
    paste(img, label_sprite(f, F_BLACK, 60 * u, C.P("ink"), bg=C.P("accent"), r=14 * u), cx, top + 50 * u,
          alpha=ease_out(prog(t, 0.8, 0.4)))
    if vis.get("label"):
        paste(img, text_block(vis["label"], F_BOLD, bw * 0.9, bh * 0.12, 40 * u, C.P("text"), max_lines=1), cx,
              bot + 10 * u, alpha=ease_out(prog(t, 1.0, 0.4)))


def _fb_timeline(img, C, t, vis, box):
    """{"kind": "timeline", "events": [["1958", "first World Cup"], ["1970", "third title"]]}: dated cards on a line."""
    L, u = C.L, C.u
    x0, y0, x1, y1 = box; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; bw, bh = x1 - x0, y1 - y0
    ev = (vis.get("events") or [])[:5]
    n = max(1, len(ev))
    if L.portrait:                                       # vertical line
        gh = bh / n
        paste(img, card(8 * u, bh * 0.92 * _intro(t, 0.6) + 1, C.P("accent"), r=4 * u, shadow=False), x0 + 90 * u, cy)
        for i, e in enumerate(ev):
            kk = ease_out(prog(t, 0.3 + 0.35 * i, 0.4)); y = y0 + gh * (i + 0.5)
            paste(img, label_sprite(str(e[0]), F_BLACK, 44 * u, C.P("ink"), bg=C.P("accent"), r=12 * u), x0 + 90 * u, y, alpha=kk)
            paste(img, text_block(str(e[1]) if len(e) > 1 else "", F_BOLD, bw - 260 * u, gh - 20 * u, 40 * u, C.P("text"),
                                  align="l", max_lines=2), x0 + 190 * u, y, alpha=kk, anchor="lm")
    else:
        gw = bw / n
        paste(img, card(bw * 0.95 * _intro(t, 0.6) + 1, 8 * u, C.P("accent"), r=4 * u, shadow=False), cx, cy)
        for i, e in enumerate(ev):
            kk = ease_out(prog(t, 0.3 + 0.35 * i, 0.4)); x = x0 + gw * (i + 0.5)
            dot = sprite(("tdot", int(22 * u)), 44 * u, 44 * u, lambda d, im, k2: d.ellipse(
                [2, 2, 44 * u * k2 - 2, 44 * u * k2 - 2], fill=rgba(C.P("accent")), outline=(255, 255, 255, 255), width=max(2, int(5 * k2))))
            paste(img, dot, x, cy, alpha=kk, scale=clamp(back_out(prog(t, 0.3 + 0.35 * i, 0.4))))
            up = i % 2 == 0
            paste(img, label_sprite(str(e[0]), F_BLACK, 48 * u, C.P("ink"), bg=C.P("panel"), r=12 * u), x,
                  cy + (-70 if up else 70) * u, alpha=kk)
            paste(img, text_block(str(e[1]) if len(e) > 1 else "", F_BOLD, gw * 0.92, bh * 0.3, 36 * u, C.P("text"), max_lines=3),
                  x, cy + (-180 if up else 180) * u, alpha=kk)


FOOTBALL_VISUALS = {"scoreboard": _fb_scoreboard, "table": _fb_table, "formation": _fb_formation, "timeline": _fb_timeline}


def g_story(img, C, t):
    L, u, b = C.L, C.u, C.b
    st = C.v["stories"].get(b.get("story"), {})
    k = _intro(t)
    # kicker chips: category / region / custom (e.g. WHY IT MATTERS)
    chips = [b.get("kicker") or st.get("category", "news").upper()]
    if not b.get("kicker"):
        chips.append("INDIA" if st.get("region") == "india" else "WORLD")
    x = L.safe[0] + 10 * u
    y = L.safe[1] + (90 if L.portrait else 70) * u
    for i, c in enumerate(chips):
        col = C.P("accent") if i == 0 else (C.P("india") if c == "INDIA" else C.P("global"))
        sp = label_sprite(c, F_BLACK, 34 * u, C.P("ink"), bg=col)
        paste(img, sp, x + sp.width / 2 - (1 - k) * 60 * u, y, alpha=k)
        x += sp.width + 16 * u
    # headline card
    head = b.get("headline", "")
    if L.portrait:
        hy0 = y + 50 * u
        hw = L.sw
        tb = text_block(head, F_BLACK, hw - 60 * u, 300 * u, 66 * u, C.P("ink"), align="l", max_lines=4)
        hh = tb.height + 50 * u
        paste(img, card(hw, hh, C.P("panel"), r=24 * u), L.safe[0] + hw / 2 - (1 - k) * 80 * u, hy0 + hh / 2, alpha=k)
        paste(img, tb, L.safe[0] + 30 * u - (1 - k) * 80 * u, hy0 + hh / 2, alpha=k, anchor="lm")
        box = (L.safe[0], hy0 + hh + 40 * u, L.safe[2], L.bottom - 20 * u)
    else:
        hw = L.sw * 0.98
        tb = text_block(head, F_BLACK, hw - 70 * u, 160 * u, 60 * u, C.P("ink"), align="l", max_lines=2)
        hh = tb.height + 44 * u
        hy = L.bottom - 10 * u - hh / 2        # lower third, above the captions
        paste(img, card(hw, hh, C.P("panel"), r=22 * u), L.safe[0] + hw / 2 - (1 - k) * 100 * u, hy, alpha=k)
        bar = sprite(("hbar", int(hh)), 16 * u, hh, lambda d, im, kk: d.rounded_rectangle(
            [0, 0, 16 * u * kk - 1, hh * kk - 1], radius=8 * u * kk, fill=rgba(C.P("accent"))))
        paste(img, bar, L.safe[0] + 8 * u - (1 - k) * 100 * u, hy, alpha=k)
        paste(img, tb, L.safe[0] + 40 * u - (1 - k) * 100 * u, hy, alpha=k, anchor="lm")
        box = (L.safe[0] + 60 * u, y + 50 * u, L.safe[2] - 60 * u, hy - hh / 2 - 30 * u)
    _story_visual(img, C, t, b.get("visual") or {"kind": "icons", "icons": [st.get("category", "world")]}, box)


def g_guess(img, C, t, kicker=None):
    L, u, b = C.L, C.u, C.b
    y = L.safe[1] + (90 if L.portrait else 40) * u
    kick = kicker or {"guess": "GUESS!", "recap_quiz": "RECAP QUIZ"}.get(b["type"], "QUIZ")
    if b["type"] == "recap_quiz":
        kick = f"RECAP QUIZ {b.get('n', '')}/3".replace(" /3", "")
    yq = _question_card(img, C, t, b.get("question", ""), y + 30 * u, kicker=kick)
    opts = b.get("options", [])
    ytop = yq + 40 * u
    ybot = L.bottom - 10 * u
    if L.portrait:
        _options(img, C, t, opts, b.get("answer", 0), ytop, ybot - 230 * u)
        _countdown(img, C, t, L.cx, ybot - 110 * u, 95 * u)
        _plus_one(img, C, t, L.cx, ybot - 110 * u)
    else:
        _options(img, C, t, opts, b.get("answer", 0), ytop, ybot)
        _countdown(img, C, t, L.safe[2] - 110 * u, y + 110 * u, 95 * u)
        _plus_one(img, C, t, L.safe[2] - 190 * u, y + 230 * u)


def g_truefalse(img, C, t):
    L, u, b = C.L, C.u, C.b
    y = L.safe[1] + (90 if L.portrait else 40) * u
    yq = _question_card(img, C, t, b.get("statement", ""), y + 30 * u, kicker="TRUE OR FALSE?")
    a_ = b.get("answer"); ans = 0 if (a_ is True or (isinstance(a_, str) and a_.strip().lower() == "true")) else 1  # False == 0 in Python: never test membership with 0
    ybot = L.bottom - 10 * u
    r0 = C.T.get("r0", 1e9); rev = ease_out(prog(t, r0 - 0.05, 0.35))
    bw = (L.sw * (0.94 if L.portrait else 0.6) - 40 * u) / 2
    bh = min(220 * u, ybot - yq - 120 * u)
    by = yq + 60 * u + bh / 2
    for i, (lab, col) in enumerate((("TRUE", C.P("good")), ("FALSE", C.P("bad")))):
        kk = back_out(prog(t, 0.3 + 0.15 * i, 0.4))
        x = L.cx + (i - 0.5) * (bw + 40 * u)
        fill = col if (rev <= 0 or i == ans) else mix(col, (90, 96, 120), rev * 0.85)
        sc = 1 + (0.08 * rev if i == ans else -0.06 * rev)
        paste(img, card(bw, bh, fill, r=bh * 0.25), x, by, alpha=clamp(kk), scale=clamp(kk) * sc)
        paste(img, label_sprite(lab, F_BLACK, min(90 * u, bh * 0.4), (255, 255, 255)), x, by, alpha=clamp(kk), scale=sc)
    cy = by + bh / 2 + 150 * u
    if L.portrait:
        _countdown(img, C, t, L.cx, min(cy, ybot - 100 * u), 95 * u)
        _plus_one(img, C, t, L.cx, min(cy, ybot - 100 * u))
    else:
        _countdown(img, C, t, L.safe[2] - 110 * u, y + 110 * u, 95 * u)
        _plus_one(img, C, t, L.cx, cy - 40 * u)


def g_number(img, C, t):
    L, u, b = C.L, C.u, C.b
    y = L.safe[1] + (90 if L.portrait else 40) * u
    yq = _question_card(img, C, t, b.get("question", ""), y + 30 * u, kicker="GUESS THE NUMBER")
    cy = (yq + L.bottom) / 2 - (60 if L.portrait else 40) * u
    r0 = C.T.get("r0", 1e9)
    val = float(b.get("value", 0)); dec = int(b.get("decimals", 0))
    full = f"{b.get('prefix', '')}{fmt_number(val, dec)}{b.get('suffix', '')}"
    f, _, _ = fit(full, F_BLACK, L.sw * 0.9, 300 * u, 220 * u, max_lines=1)
    if t < r0 - 0.05:
        k = _intro(t - 0.3)
        paste(img, label_sprite("?", F_BLACK, 260 * u, C.P("accent")), L.cx, cy, alpha=k,
              scale=1 + 0.04 * math.sin(t * 6))
        if L.portrait:
            _countdown(img, C, t, L.cx, cy + 250 * u, 90 * u)
        else:
            _countdown(img, C, t, L.safe[2] - 110 * u, y + 110 * u, 95 * u)
    else:
        g = ease_out(prog(t, r0, 1.3))
        s = f"{b.get('prefix', '')}{fmt_number(val * g, dec)}{b.get('suffix', '')}"
        paste(img, label_sprite(s, F_BLACK, f.size, C.P("accent")), L.cx, cy, scale=0.9 + 0.1 * back_out(prog(t, r0, 0.4)))
        _plus_one(img, C, t, L.cx, cy + f.size * 0.85)
    if b.get("label"):
        paste(img, text_block(b["label"], F_BOLD, L.sw * 0.8, 120 * u, 46 * u, C.P("text")), L.cx, cy + f.size * 0.75 +
              (90 * u if t >= r0 else 0), alpha=ease_out(prog(t, r0 + 0.6, 0.4)) if t >= r0 else 0)


def _two_bars(img, C, t, labels, cols, ytop):
    L, u = C.L, C.u
    bw = L.sw * (0.94 if L.portrait else 0.72); bh = (120 if L.portrait else 110) * u
    for i, (lab, col) in enumerate(zip(labels, cols)):
        kk = ease_out(prog(t, 0.35 + 0.2 * i, 0.5))
        y = ytop + i * (bh + 34 * u) + bh / 2
        paste(img, card(bw, bh, (255, 255, 255), r=bh * 0.3), L.cx, y, alpha=kk)
        fillw = (bw - 20 * u) * (0.35 + 0.15 * math.sin(t * 1.7 + i * 2.2)) * kk     # moving "?" bar: no fake results
        fb = sprite(("pf", int(fillw), int(bh), col), max(2, fillw), bh - 20 * u, lambda d, im, k2, fw=fillw, col=col:
                    d.rounded_rectangle([0, 0, max(2, fw) * k2 - 1, (bh - 20 * u) * k2 - 1], radius=(bh - 20 * u) * 0.3 * k2,
                                        fill=rgba(col, 120)))
        paste(img, fb, L.cx - bw / 2 + 10 * u, y, alpha=kk, anchor="lm")
        tag = label_sprite("AB"[i], F_BLACK, bh * 0.45, (255, 255, 255), bg=col, padx=0.45, pady=0.15)
        paste(img, tag, L.cx - bw / 2 + 24 * u + tag.width / 2, y, alpha=kk)
        paste(img, text_block(lab, F_BLACK, bw - tag.width - 90 * u, bh - 20 * u, bh * 0.36, C.P("ink"), align="l",
                              max_lines=2), L.cx - bw / 2 + 44 * u + tag.width, y, alpha=kk, anchor="lm")
    return ytop + 2 * (bh + 34 * u)


def g_poll(img, C, t):
    L, u, b = C.L, C.u, C.b
    y = L.safe[1] + (90 if L.portrait else 40) * u
    yq = _question_card(img, C, t, b.get("question", ""), y + 30 * u, kicker=(b.get("kicker") or "YOUR CALL").upper())
    yb = _two_bars(img, C, t, b.get("options", ["", ""])[:2], [C.P("a"), C.P("b")], yq + 50 * u)
    k = back_out(prog(t, 0.9, 0.5))
    cta = label_sprite("COMMENT  A  OR  B", F_BLACK, 52 * u, C.P("ink"), bg=C.P("accent"))
    paste(img, cta, L.cx, yb + 40 * u, alpha=clamp(k), scale=clamp(k))
    _arrow_down(img, C, t, L.cx, yb + 40 * u + cta.height / 2 + 60 * u)


def g_hot_take(img, C, t):
    L, u, b = C.L, C.u, C.b
    y = L.safe[1] + (90 if L.portrait else 40) * u
    yq = _question_card(img, C, t, "“" + b.get("statement", "").strip("“”\"") + "”", y + 30 * u, kicker="HOT TAKE",
                        kcol=C.P("bad"))
    yb = _two_bars(img, C, t, ["AGREE", "DISAGREE"], [C.P("good"), C.P("bad")], yq + 50 * u)
    k = back_out(prog(t, 0.9, 0.5))
    cta = label_sprite("COMMENT  AGREE  OR  DISAGREE", F_BLACK, (44 if L.portrait else 50) * u, C.P("ink"), bg=C.P("accent"))
    paste(img, cta, L.cx, yb + 40 * u, alpha=clamp(k), scale=clamp(k))
    _arrow_down(img, C, t, L.cx, yb + 40 * u + cta.height / 2 + 60 * u)


def g_score(img, C, t):
    L, u, b = C.L, C.u, C.b
    n = b.get("out_of") or C.v.get("n_questions", 3)
    k = back_out(prog(t, 0.1, 0.5))
    cy = (L.safe[1] + L.bottom) / 2 - 120 * u
    badge = card(560 * u, 380 * u, C.P("accent"), r=60 * u)
    paste(img, badge, L.cx, cy, alpha=clamp(k), scale=clamp(k))
    paste(img, label_sprite("YOUR SCORE", F_BLACK, 56 * u, C.P("ink")), L.cx, cy - 100 * u, alpha=clamp(k), scale=clamp(k))
    paste(img, label_sprite(f"? / {n}", F_BLACK, 170 * u, C.P("ink")), L.cx, cy + 50 * u, alpha=clamp(k),
          scale=clamp(k) * (1 + 0.03 * math.sin(t * 4)))
    cta = label_sprite(b.get("text") or f"COMMENT YOUR SCORE OUT OF {n}!", F_BLACK, (46 if L.portrait else 52) * u,
                       C.P("ink"), bg=C.P("panel"))
    kk = back_out(prog(t, 0.6, 0.5))
    paste(img, cta, L.cx, cy + 300 * u, alpha=clamp(kk), scale=clamp(kk))
    _arrow_down(img, C, t, L.cx, cy + 300 * u + cta.height / 2 + 60 * u)


def g_cta(img, C, t):
    L, u, b = C.L, C.u, C.b
    y = L.safe[1] + (L.bottom - L.safe[1]) * (0.16 if L.portrait else 0.12)
    yq = _question_card(img, C, t, b.get("question") or b["narration"], y, kicker="YOUR TURN")
    _arrow_down(img, C, t, L.cx, yq + 70 * u)
    k = back_out(prog(t, 0.8, 0.5))
    fol = b.get("text") or f"FOLLOW FOR TOMORROW'S {C.v.get('brand') or 'NEWS QUIZ'}"
    w = min(L.sw * 0.95, 1100 * u); h = 150 * u
    by = yq + 260 * u
    paste(img, card(w, h, C.P("bad"), r=h / 2), L.cx, by, alpha=clamp(k), scale=clamp(k) * (1 + 0.02 * math.sin(t * 5)))
    paste(img, icon("star", 90 * u, (255, 255, 255)), L.cx - w / 2 + 85 * u, by, alpha=clamp(k), scale=clamp(k))
    paste(img, text_block(fol, F_BLACK, w - 200 * u, h - 30 * u, 50 * u, (255, 255, 255), max_lines=2), L.cx + 40 * u, by,
          alpha=clamp(k), scale=clamp(k))


TEMPLATES = {"hook": g_hook, "title": g_title, "story": g_story, "guess": g_guess, "recap_quiz": g_guess,
             "truefalse": g_truefalse, "number": g_number, "poll": g_poll, "hot_take": g_hot_take, "score": g_score,
             "cta": g_cta}


def gfx_frame(C, t):
    img = Image.new("RGBA", (C.L.W, C.L.H), (0, 0, 0, 0))
    TEMPLATES.get(C.b["type"], g_story)(img, C, t)
    out_k = 1 - ease(prog(t, C.T["dur"] - 0.22, 0.22))        # quick fade at the end of the beat
    if out_k < 0.999:
        a = img.getchannel("A").point(lambda v: int(v * out_k)); img.putalpha(a)
    return img


# ---------------------------------------------------------------- CHROME track (brand, progress, score, sources)
def chrome_frame(C, t):
    L, u, v, b = C.L, C.u, C.v, C.b
    gt = b["_start"] + t
    score_n = sum(1 for r in v["reveals"] if r <= gt)
    story_i = b.get("_story_index")      # 1-based or None
    key = ("chrome", v["id"], b["id"], score_n, story_i)
    if key in _SPRITES:
        return _SPRITES[key]
    img = Image.new("RGBA", (L.W, L.H), (0, 0, 0, 0))
    top = (60 if L.portrait else 26) * u + (70 * u if L.portrait else 0)
    x0 = L.safe[0]
    brand = label_sprite(v.get("brand", "NEWS QUIZ"), F_BLACK, 30 * u, C.P("ink"), bg=C.P("accent"), r=10 * u)
    paste(img, brand, x0 + brand.width / 2, top + brand.height / 2)
    date = label_sprite(v.get("date_short", ""), F_BOLD, 28 * u, C.P("text"), bg=(0, 0, 0), r=10 * u)
    paste(img, date, x0 + brand.width + 14 * u + date.width / 2, top + brand.height / 2)
    # story progress (segments), only in the roundup
    n = len(v["story_order"])
    if n > 1:
        px0 = x0 + brand.width + date.width + 40 * u
        px1 = (L.safe[2] - 330 * u) if not L.portrait else L.safe[2]
        if L.portrait:
            px0, px1 = x0, L.safe[2]
        py = top + brand.height / 2 if not L.portrait else top + brand.height + 30 * u
        seg = (px1 - px0 - (n - 1) * 10 * u) / n
        for i in range(n):
            done = story_i is not None and i + 1 < story_i or (story_i is None and b["_after_stories"])
            cur = story_i == i + 1
            col = C.P("accent") if cur else ((255, 255, 255) if done else (90, 100, 140))
            sp = sprite(("seg", int(seg), col), seg, 12 * u, lambda d, im, kk, col=col: d.rounded_rectangle(
                [0, 0, seg * kk - 1, 12 * u * kk - 1], radius=6 * u * kk, fill=rgba(col)))
            paste(img, sp, px0 + i * (seg + 10 * u), py, anchor="lm")
    # running score badge
    nq = v.get("n_questions", 0)
    if nq and score_n and b["type"] not in ("title",):
        sc = label_sprite(f"SCORE  ?/{score_n}", F_BLACK, 30 * u, C.P("ink"),
                          bg=(255, 255, 255), r=10 * u)
        if L.portrait:
            paste(img, sc, L.safe[2] - sc.width / 2, top + brand.height / 2)
        else:
            paste(img, sc, L.safe[2] - sc.width / 2, top + brand.height / 2)
    # source line
    st = v["stories"].get(b.get("story")) if b.get("story") else None
    if st and b["type"] not in ("cta", "score"):
        outlets = list(dict.fromkeys(s["outlet"] for s in st.get("sources", [])))[:4]
        line = "Sources: " + " · ".join(outlets)
        f = font(F_BOLD, 26 * u)
        while text_w(line, f) > L.sw * 0.9 and len(outlets) > 1:
            outlets = outlets[:-1]; line = "Sources: " + " · ".join(outlets)
        sp = label_sprite(line, F_BOLD, 26 * u, (220, 226, 240), bg=(0, 0, 0), r=8 * u, pady=0.2)
        y = (L.H * 0.80 - 34 * u) if L.portrait else (L.H - 26 * u)
        paste(img, sp, x0 + sp.width / 2, y)
    _SPRITES[key] = img
    return img


# ---------------------------------------------------------------- CAPTIONS track
def caption_frame(C, t, cues):
    """cues: [(start, end, [(ws, we, word), ...])] in video time. Highlight = the word being spoken."""
    L, u, b = C.L, C.u, C.b
    gt = b["_start"] + t
    cue = next((c for c in cues if c[0] <= gt < c[1]), None)
    if cue is None:
        return None
    words = cue[2]
    cur = max([i for i, w in enumerate(words) if w[0] <= gt] or [0])
    key = ("cap", C.v["id"], cue[0], cur)
    if key in _SPRITES:
        return _SPRITES[key]
    img = Image.new("RGBA", (L.W, L.H), (0, 0, 0, 0))
    size = (58 if L.portrait else 52) * u
    f = font(F_BLACK, size)
    txt = " ".join(w[2] for w in words)
    maxw = L.sw * (0.94 if L.portrait else 0.8)
    lines = wrap(txt, f, maxw)
    lh = size * 1.22
    bw = max(text_w(x, f) for x in lines) + 60 * u; bh = lh * len(lines) + 34 * u
    cy = L.cap_cy
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([L.cx - bw / 2, cy - bh / 2, L.cx + bw / 2, cy + bh / 2], radius=22 * u, fill=(8, 10, 24, 215))
    wi = 0
    for li, ln in enumerate(lines):
        x = L.cx - text_w(ln, f) / 2; y = cy - bh / 2 + 17 * u + li * lh + lh / 2
        for w in ln.split():
            col = C.P("accent") if wi == cur else (255, 255, 255)
            draw_text(d, (x, y), w, f, rgba(col), anchor="lm")
            x += text_w(w + " ", f); wi += 1
    _SPRITES[key] = img
    return img


# ---------------------------------------------------------------- FX track: story wipe
def wipe_frame(L, pal, t, dur, label=""):
    """Diagonal accent band sweeping across (opaque in the middle of dur, covers the cut)."""
    img = Image.new("RGBA", (L.W, L.H), (0, 0, 0, 0))
    k = t / dur
    d = ImageDraw.Draw(img)
    span = L.W + L.H
    for i, (col, lag) in enumerate(((pal.get("accent", DEFAULT_PALETTE["accent"]), 0.0),
                                    (pal.get("bg2", DEFAULT_PALETTE["bg2"]), 0.12))):
        p = ease(clamp((k - lag) / 0.88))
        lead = -L.H + p * (span + L.H * 1.2) * 1.05
        tail = lead - span * 0.55
        x0, x1 = tail, lead
        d.polygon([(x0, 0), (x1, 0), (x1 - L.H * 0.4, L.H), (x0 - L.H * 0.4, L.H)], fill=rgba(col))
    if label and 0.3 < k < 0.7:
        f = font(F_BLACK, 90 * L.u)
        draw_text(d, (L.W / 2, L.H / 2), label, f, rgba(pal.get("ink", DEFAULT_PALETTE["ink"])), anchor="mm")
    return img


# ---------------------------------------------------------------- BG: stills per section, panned by ffmpeg
def bg_still(L, pal, category, seed=0):
    """A larger-than-frame still (6 % margin) for one section: deep gradient + soft category-tinted glows + grid."""
    import numpy as np
    W, H = int(L.W * 1.08), int(L.H * 1.08)
    top = np.array(pal.get("bg", DEFAULT_PALETTE["bg"]), np.float32)
    bot = np.array(pal.get("bg2", DEFAULT_PALETTE["bg2"]), np.float32)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    img = top * (1 - yy) + bot * yy
    img = np.broadcast_to(img, (H, W, 3)).copy()
    tint = np.array(CAT_TINT.get(category, CAT_TINT["world"]), np.float32)
    if "pitch" in pal:                                   # football theme: glows in pitch green, never the category colour
        tint = np.array(pal["pitch"], np.float32)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    import random
    rnd = random.Random(seed)
    for _ in range(3):
        cx, cy = rnd.uniform(0.1, 0.9) * W, rnd.uniform(0.1, 0.9) * H
        r = rnd.uniform(0.25, 0.45) * max(W, H)
        g = np.exp(-(((xs - cx) ** 2 + (ys - cy) ** 2) / (2 * r * r)))[..., None]
        img = img * (1 - 0.45 * g) + tint * 0.45 * g
    if "pitch" in pal:                                   # football theme: mown stripes + faint pitch lines
        n_str = 12
        stripe = ((xs // (W / n_str)) % 2)[..., None]
        img = img * (1 - 0.10 * stripe) + np.array(pal["pitch"], np.float32) * 0.10 * stripe
    out = Image.fromarray(np.clip(img, 0, 255).astype("uint8"), "RGB")
    d = ImageDraw.Draw(out, "RGBA")
    if "pitch" in pal:
        lw = max(2, int(4 * L.u)); wc = (255, 255, 255, 34)
        d.line([(W / 2, 0), (W / 2, H)], fill=wc, width=lw)
        r = min(W, H) * 0.2
        d.ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], outline=wc, width=lw)
        d.ellipse([W / 2 - 8 * L.u, H / 2 - 8 * L.u, W / 2 + 8 * L.u, H / 2 + 8 * L.u], fill=wc)
        for x_, sgn in ((W * 0.04, 1), (W * 0.96, -1)):
            d.rectangle([min(x_, x_ + sgn * W * 0.13), H * 0.24, max(x_, x_ + sgn * W * 0.13), H * 0.76], outline=wc, width=lw)
        return out
    step = int(90 * L.u)
    for x in range(0, W, step):
        d.line([(x, 0), (x, H)], fill=(255, 255, 255, 10), width=1)
    for y in range(0, H, step):
        d.line([(0, y), (W, y)], fill=(255, 255, 255, 10), width=1)
    return out


# ---------------------------------------------------------------- encoding
def _encoders():
    try:
        out = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    except OSError:
        out = ""
    return "prores_videotoolbox" in out


HAS_VT = None


def alpha_encoder_args():
    global HAS_VT
    if HAS_VT is None:
        HAS_VT = _encoders()
    if HAS_VT and os.environ.get("NEWS_PRORES", "vt") == "vt":
        return ["-c:v", "prores_videotoolbox", "-profile:v", "4444", "-pix_fmt", "yuva444p10le"]
    return ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-vendor", "apl0"]


def encode_alpha(path, w, h, fps, frames_iter, n):
    """Write n RGBA frames (PIL images, or None = fully transparent) to a ProRes 4444 .mov with alpha."""
    tmp = path + ".part.mov"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}",
                          "-r", str(fps), "-i", "-", *alpha_encoder_args(), "-r", str(fps), tmp], stdin=subprocess.PIPE)
    blank = None; last_id, last_bytes = None, None
    try:
        for i, im in zip(range(n), frames_iter):
            if im is None:
                if blank is None:
                    blank = bytes(w * h * 4)
                p.stdin.write(blank); continue
            if id(im) == last_id:          # the same cached frame again: reuse its bytes
                p.stdin.write(last_bytes); continue
            last_id, last_bytes = id(im), im.tobytes()
            p.stdin.write(last_bytes)
        p.stdin.close()
    except BrokenPipeError:
        pass
    if p.wait() != 0:
        raise RuntimeError(f"ffmpeg failed encoding {os.path.basename(path)}")
    os.replace(tmp, path)
