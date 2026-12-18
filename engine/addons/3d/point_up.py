"""Point up: the right wing / paw goes straight up beside the head (0.4 s) and the host looks up. A thing held in the
paw (story_item place hand) goes up with it. Host action "point_up" (3D, any host). Use: "host": {"action": "point_up"}."""
import math

KIND = "action"


def pose(t, p, arm):
    w = 2 * math.pi
    k = min(1.0, t / 0.4); e = k * k * (3 - 2 * k)
    p["armR"] = arm(4 + 6 * e, 8 + (112 + 4 * math.sin(w * 1.4 * t)) * e, -10 * e)   # up and out: clear of a big head
    p["armL"] = arm(4, 8, 0)
    p["head"] = (-18 * e, -6 * e, 0); p["bob"] = 0.025 * abs(math.sin(w * 1.1 * t)) * e
    return p
