"""Jump: happy jumps on the spot (1.2 per second, about 10 cm), paws up in a V on each jump.
Host action "jump" (3D, any host; KIND = "action"). Use: "host": {"action": "jump"}."""
import math

KIND = "action"


def pose(t, p, arm):
    w = 2 * math.pi
    h = abs(math.sin(w * 0.6 * t)) ** 0.5       # short ground time: most frames are in the air
    p["bob"] = 0.24 * h     # clearly off the floor in a still frame
    p["armL"] = arm(25, 60 + 70 * h, -10); p["armR"] = arm(25, 60 + 70 * h, -10)
    p["head"] = (-6 * h, 0, 0)
    return p
