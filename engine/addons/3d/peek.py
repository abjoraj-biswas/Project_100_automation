"""Peek: the host leans over sideways towards the thing beside it (a jar, a box, a book) and looks down into it, paws on the knees.
Host action "peek" (3D, any host; KIND = "action"). Use: "host": {"action": "peek"} with the thing beside the host (dx)."""
import math

KIND = "action"


def pose(t, p, arm):
    w = 2 * math.pi
    sd = p.get("side", 1)
    k = min(1.0, t / 0.45); e = k * k * (3 - 2 * k)
    # body stays upright-ish and turns towards the thing (a sideways head over it hides it from the camera)
    p["tilt"] = 24 * sd * e; p["lean"] = 14 * e; p["turn"] = 34 * sd * e
    near, far = ("armR", "armL") if sd > 0 else ("armL", "armR")
    p[near] = arm(30 + 25 * e, 30 + 15 * e, 0); p[far] = arm(4 + 30 * e, 10, 24 * e)   # near paw out to the thing's edge
    p["head"] = (30 * e, 0, (12 * sd + 5 * math.sin(w * 0.4 * t)) * e)
    p["bob"] = -0.02 * e
    return p
