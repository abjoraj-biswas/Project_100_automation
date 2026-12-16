"""Pick up: bends down and forward, both paws reach low (0-1.0 s, holds low to 1.3 s), then lifts up to the chest (to 1.9 s) and holds
(a story_item place "paws" starts on the floor in front and rises with the paws) (pair with a story_item place "paws" or "hand").
Host action "pick_up" (3D, any host; KIND = "action"). Use: "host": {"action": "pick_up"}."""
import math

KIND = "action"


def pose(t, p, arm):
    w = 2 * math.pi
    if t < 1.3:
        k = min(1.0, t / 1.0); e = k * k * (3 - 2 * k)
        p["armL"] = arm(4 + 46 * e, 4, 20 * e); p["armR"] = arm(4 + 46 * e, 4, 20 * e)
        p["head"] = (18 * e, 0, 0); p["bob"] = -0.06 * e; p["lean"] = 20 * e
    else:
        k = min(1.0, (t - 1.3) / 0.6); e = k * k * (3 - 2 * k)
        p["armL"] = arm(50 + 40 * e, 4, 20 + 10 * e); p["armR"] = arm(50 + 40 * e, 4, 20 + 10 * e)
        p["head"] = (18 - 22 * e, 0, 0); p["bob"] = -0.06 + 0.06 * e + 0.008 * math.sin(w * 1.2 * t)
        p["lean"] = 20 * (1 - e)
    return p
