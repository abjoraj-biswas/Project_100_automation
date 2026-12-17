"""Tiptoe: sneaky little steps towards the thing beside the host: up on the toes, body leaning forward, both paws up in front, head looking around.
Host action "tiptoe" (3D, any host; KIND = "action"). Use: "host": {"action": "tiptoe"} (it travels ~0.2 m sideways; with "to" it walks there)."""
import math

KIND = "action"


def pose(t, p, arm):
    # a cartoon sneak that reads without legs: turned side-on towards the thing, hunched with both paws up by the chin,
    # big slow springy steps (rise - glide - land) and a clear sideways travel; head glances back and forth
    w = 2 * math.pi
    sd = p.get("side", 1)
    ph = (t * 1.1) % 1.0                                     # one step every ~0.9 s
    up = math.sin(math.pi * ph) ** 2                         # rise and land
    p["bob"] = 0.02 + 0.09 * up
    p["legL"] = 30 * up; p["legR"] = 30 * (1 - up)           # hosts with leg pivots also lift a foot
    p["turn"] = 50 * sd * min(1.0, t / 0.4)
    p["lean"] = 16; p["tilt"] = (8 + 6 * up) * sd
    steps = t * 1.1
    dist = max(0.12, min(0.42, p.get("room", 9.0) - 0.6))    # stops ~0.6 m short of the thing (never covers it)
    p["travel"] = dist * sd * min(1.0, (int(steps) + (math.sin(math.pi * (ph - 0.5)) + 1) / 2) / 3.0)
    p["armL"] = arm(95 + 6 * up, 10, 38); p["armR"] = arm(95 + 6 * up, 10, 38)   # paws tucked up by the chin
    p["head"] = (10, 0, 22 * math.sin(w * 0.35 * t) - 10 * sd)
    return p
