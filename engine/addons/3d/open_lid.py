"""Open the lid: the host leans to the box or jar beside it, both paws go down to the lid, then lift up and apart as the lid opens (pair with the thing's "keys" opening at ~0.8 s).
Host action "open_lid" (3D, any host; KIND = "action"). Use: "host": {"action": "open_lid"}."""
import math

KIND = "action"


def pose(t, p, arm):
    w = 2 * math.pi
    sd = p.get("side", 1)
    k1 = min(1.0, t / 0.5); e1 = k1 * k1 * (3 - 2 * k1)
    k2 = max(0.0, min(1.0, (t - 0.6) / 0.7)); e2 = k2 * k2 * (3 - 2 * k2)
    near, far = ("armR", "armL") if sd > 0 else ("armL", "armR")   # armR is on the screen-right side
    p[near] = arm(20 * e1 + 30 * e2, 10 + 55 * e1 + 50 * e2, 0)    # out and down to the lid, then up as it opens
    p[far] = arm(4 + 50 * e1 + 30 * e2, 6 + 20 * e1 + 40 * e2, 18 * e1)
    p["tilt"] = 14 * sd * e1 * (1 - 0.6 * e2); p["lean"] = 12 * e1 * (1 - 0.5 * e2); p["turn"] = 18 * sd * e1
    p["head"] = (14 * e1 - 18 * e2, 0, 10 * sd * e1)
    p["bob"] = -0.025 * e1 + 0.05 * e2 * abs(math.sin(w * 1.2 * t))
    return p
