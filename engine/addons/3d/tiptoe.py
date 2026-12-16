"""Tiptoe: sneaky little steps towards the thing beside the host: up on the toes, body leaning forward, both paws up in front, head looking around.
Host action "tiptoe" (3D, any host; KIND = "action"). Use: "host": {"action": "tiptoe"} (it travels ~0.2 m sideways; with "to" it walks there)."""
import math

KIND = "action"


def pose(t, p, arm):
    w = 2 * math.pi
    sd = p.get("side", 1)
    k = math.sin(w * 1.6 * t)
    p["bob"] = 0.035 + 0.035 * abs(k)                       # up on the toes, a step on every beat
    p["legL"] = 22 * max(0.0, k); p["legR"] = 22 * max(0.0, -k)
    p["lean"] = 9; p["tilt"] = 5 * sd
    p["travel"] = 0.2 * sd * min(1.0, t / 2.5)
    p["armL"] = arm(78 + 8 * k, 18, 30); p["armR"] = arm(78 - 8 * k, 18, 30)
    p["head"] = (6, 0, 18 * math.sin(w * 0.45 * t))
    return p
