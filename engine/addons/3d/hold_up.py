"""Hold up: proudly raises the right paw up and out beside the head (0.4 s) showing what it holds (a story_item with place hand: a key, a note), little happy bounce.
Host action "hold_up" (3D, any host; KIND = "action"). Use: "host": {"action": "hold_up"}."""
import math

KIND = "action"


def pose(t, p, arm):
    w = 2 * math.pi
    k = min(1.0, t / 0.4); e = k * k * (3 - 2 * k)
    p["armR"] = arm(10 + 80 * e + 4 * math.sin(w * 1.6 * t), 10 + 45 * e, -8 * e)
    p["armL"] = arm(15 + 25 * e, 30 * e, 0)
    p["head"] = (-4 * e, 6 * e, 0); p["bob"] = 0.02 * abs(math.sin(w * 1.2 * t)) * e
    return p
