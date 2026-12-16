"""A grown-up who goes along on outings (2D twin of the 3D "grownup" prop): Mama Bunny or Grandpa Owl."""
import math
from engine.kit import *

MAMA_FUR = (250, 247, 252); MAMA_DRESS = (190, 160, 230); MAMA_APRON = (255, 255, 255)
OWL_FEATHER = (150, 112, 86); OWL_CARDIGAN = (120, 186, 140); OWL_BELLY = (246, 226, 196); OWL_FEET = (240, 170, 90)


def grownup(p, x, y, s=1.0, t=0.0, who="mama_bunny", move="idle", target=None):
    """A tall grown-up standing on y, centred on x (~380 px tall at s=1, bigger than the host). who: mama_bunny |
    grandpa_owl. move: idle | wave | hold_paw (target = (x, y) of the child's paw her near arm reaches to)."""
    owl = who == "grandpa_owl"
    if owl:
        s *= 1.2          # no long ears: a bigger body so he still towers over Hoot
    fur, cloth, front = (OWL_FEATHER, OWL_CARDIGAN, OWL_BELLY) if owl else (MAMA_FUR, MAMA_DRESS, MAMA_APRON)
    hy = y - 300 * s + 3 * s * math.sin(t * 1.8)
    near = -1 if (target and target[0] < x) or not target else 1
    for d in (-1, 1):
        p.ell(x + d * 38 * s, y - 14 * s, 36 * s, 16 * s, OWL_FEET if owl else fur)
    p.ell(x, y - 125 * s, 88 * s, 120 * s, cloth)
    p.ell(x, y - 115 * s, 50 * s, 80 * s, front, w=3)

    def arm(a, b):
        p.line([a, b], INK, 40 * s)
        p.line([a, b], fur if owl else cloth, 32 * s)
        p.ell(b[0], b[1], 21 * s, 21 * s, OWL_FEET if owl else fur)

    sh_near, sh_far = (x + near * 70 * s, y - 185 * s), (x - near * 70 * s, y - 185 * s)
    if move == "wave":
        arm(sh_far, (x - near * 125 * s + 14 * s * math.sin(t * 6.5), y - 290 * s))
    else:
        arm(sh_far, (x - near * 105 * s, y - 95 * s))
    if move == "hold_paw" and target:
        arm(sh_near, (target[0] - near * 6 * s, target[1]))
    else:
        arm(sh_near, (x + near * 105 * s, y - 95 * s))
    if owl:
        for d in (-1, 1):
            p.poly([(x + d * 40 * s, hy - 50 * s), (x + d * 70 * s, hy - 95 * s), (x + d * 72 * s, hy - 40 * s)], fur)
        p.ell(x, hy, 82 * s, 72 * s, fur)
        for d in (-1, 1):
            p.ell(x + d * 33 * s, hy - 4 * s, 30 * s, 30 * s, front, w=3)
            if (t % 3.6) < 0.13:
                p.arc(x + d * 33 * s, hy - 4 * s, 12 * s, 8 * s, 20, 160, INK, 4 * s)
            else:
                p.ell(x + d * 33 * s, hy - 4 * s, 12 * s, 14 * s, INK, ol=None)
                p.ell(x + d * 33 * s - 4 * s, hy - 9 * s, 4 * s, 4 * s, (255, 255, 255), ol=None)
        p.poly([(x - 12 * s, hy + 22 * s), (x + 12 * s, hy + 22 * s), (x, hy + 42 * s)], OWL_FEET, w=3)
    else:
        for d in (-1, 1):
            p.ell(x + d * 28 * s, hy - 110 * s, 20 * s, 72 * s, fur)
            p.ell(x + d * 28 * s, hy - 104 * s, 9 * s, 52 * s, PINK, ol=None)
        p.ell(x, hy, 74 * s, 66 * s, fur)
        p.ell(x + 30 * s, hy - 62 * s, 22 * s, 14 * s, MAMA_DRESS)
        for d in (-1, 1):
            if (t % 3.6) < 0.13:
                p.arc(x + d * 26 * s, hy - 8 * s, 10 * s, 7 * s, 20, 160, INK, 4 * s)
            else:
                p.ell(x + d * 26 * s, hy - 8 * s, 9 * s, 12 * s, INK, ol=None)
                p.ell(x + d * 26 * s - 3 * s, hy - 12 * s, 3 * s, 4 * s, (255, 255, 255), ol=None)
            p.ell(x + d * 46 * s, hy + 14 * s, 11 * s, 7 * s, PINK, ol=None)
        p.ell(x, hy + 12 * s, 9 * s, 7 * s, PINK, ol=None)
        p.arc(x, hy + 26 * s, 14 * s, 10 * s, 20, 160, INK, 4 * s)
