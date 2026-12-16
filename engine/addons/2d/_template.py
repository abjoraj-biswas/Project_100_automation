"""TEMPLATE for a 2D add-on (side character or prop). Copy to engine/addons/2d/<name>.py and rename `thing`.

- The file name IS the name: engine/addons/2d/snail.py must define `snail(...)`. engine.kit loads every file here
  automatically, so after `from engine.kit import *` a scenes.py can call snail(p, ...) directly.
- Names must be new: a file named like an existing kit function (towel, rain...) is skipped. Check engine/API.md.
- Make the 3D twin too (engine/addons/3d/<name>.py), so the 2D backup and the Blender scene show the same thing.
- Files starting with "_" (like this one) are not loaded.
"""
import math
from engine.kit import *          # Pen methods, INK, palette, W, H, water_drop, sparkle, ... (see engine/API.md)

SHELL = (255, 176, 120); SHELL_SH = (236, 150, 96); BODY = (190, 226, 150)   # soft pastel fills, named UPPER_CASE


def thing(p, x, y, s=1.0, t=0.0, facing=1, look="happy"):
    """ONE line on what it is + where (x, y) is. Convention: x, y = bottom centre (where it stands),
    s=1 is ~150 px tall. Pose/expression ONLY through keyword args (facing, look, wing...), never a new look.

    Rules that keep it in the house style:
      - every shape goes through the Pen `p` in 1280x720 coordinates (the engine supersamples and scales to 1080p)
      - outlines: INK, width 4 (3-3.5 for small details, 0 / ol=None for highlights and cheeks)
      - rounded shapes, big friendly eyes, pink cheeks (PINK); nothing sharp or scary
      - motion comes from t (seconds into the scene): gentle sin() bobbing; blink with (t % 3.3) < 0.13
    """
    f = facing
    bob = 3 * s * math.sin(t * 2.4)                                   # gentle idle motion from t
    p.ell(x, y - 18 * s, 70 * s, 18 * s, BODY, w=4)                   # p.ell(cx, cy, rx, ry, fill, ol=INK, w=4)
    p.ell(x - f * 10 * s, y - 70 * s + bob, 48 * s, 48 * s, SHELL, w=4)
    p.arc(x - f * 10 * s, y - 70 * s + bob, 26 * s, 26 * s, 0, 300, SHELL_SH, 6 * s)   # p.arc(cx, cy, rx, ry, a0, a1, col, width)
    hx, hy = x + f * 58 * s, y - 52 * s + bob                         # head
    p.ell(hx, hy, 24 * s, 22 * s, BODY, w=4)
    if (t % 3.3) < 0.13 or look == "sleepy":                          # blink
        p.arc(hx + f * 6 * s, hy - 4 * s, 6 * s, 5 * s, 200, 340, INK, 3 * s)
    else:
        p.ell(hx + f * 6 * s, hy - 4 * s, 5 * s, 7 * s, INK, ol=None)
        p.ell(hx + f * 7.5 * s, hy - 6.5 * s, 2 * s, 2.5 * s, (255, 255, 255), ol=None)  # eye shine
    p.ell(hx + f * 12 * s, hy + 7 * s, 6 * s, 4 * s, PINK, ol=None)   # cheek
    if look == "happy":
        p.arc(hx + f * 4 * s, hy + 6 * s, 8 * s, 6 * s, 20, 160, INK, 3 * s)
    # other Pen methods: p.rell(cx, cy, rx, ry, angle, fill), p.rect(x0, y0, x1, y1, fill, r=radius),
    # p.line([(x, y), ...], col, width), p.poly([(x, y), ...], fill), p.star(cx, cy, r, fill, rot)
