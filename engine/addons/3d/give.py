"""Give: holds the right paw out forward at chest height, offering what it holds to a friend beside it, then a little nod.
Host action "give" (3D, any host; KIND = "action"). Use: "host": {"action": "give"}."""
import math

KIND = "action"


def pose(t, p, arm):
    w = 2 * math.pi
    k = min(1.0, t / 0.5); e = k * k * (3 - 2 * k)
    p["armR"] = arm(10 + 78 * e, 6, -18 * e); p["armL"] = arm(4 + 10 * e, 10, 0)
    p["head"] = (6 * math.sin(w * 1.0 * max(0.0, t - 0.5)) * e, 0, -10 * e)
    return p
