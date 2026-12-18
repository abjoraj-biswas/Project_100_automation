"""Reach: up on the toes, the body leans towards the thing beside the host and the near paw stretches out to it (sideways, so it reads clearly).
Host action "reach" (3D, any host; KIND = "action"). Use: "host": {"action": "reach"} with the thing beside the host (dx)."""
import math

KIND = "action"


def pose(t, p, arm):
    w = 2 * math.pi
    sd = p.get("side", 1)
    near, far = ("armR", "armL") if sd > 0 else ("armL", "armR")   # armR is on the screen-right side
    k = min(1.0, t / 0.55); e = k * k * (3 - 2 * k)
    af, ao = (p["aim"]["fwd"], p["aim"]["out"]) if p.get("aim") else (20, 98)   # aimed at the thing (engine sets "aim")
    p[near] = arm(af * e, 8 + (ao - 8) * e + 3 * math.sin(w * 1.6 * t), -6 * e)   # out at the thing (past ~100 deg the arm hides behind the body)
    p[far] = arm(6, 4, 0)                                                   # the other paw stays down
    p["tilt"] = 10 * sd * e; p["turn"] = 14 * sd * e; p["travel"] = 0.03 * sd * e
    p["head"] = (-4 * e, 0, 12 * sd * e); p["bob"] = 0.04 * e
    return p
