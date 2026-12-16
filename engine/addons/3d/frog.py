"""Ribby the little frog (3D stage prop "frog"). Spec: {"name": "frog", "dx": 0.55, "dy": -0.12, "keys": [[0, "sit"]]}
A round, friendly green frog facing the camera, ~0.32 m tall, beside the host at host + (dx, dy) m.
keys: [[time_s, mode], ...] mode: sit | up (floats up holding a balloon) | down (comes back down) | fast (quick hops
side to side) | slow (lazy hops) | wave (little happy bounces). "pop_at": seconds, with "from_dx": jumps out from
host + from_dx (e.g. out of a toybox); hidden before that. "size": 1.0."""
import math

KIND = "prop"
NO_SHADOW = False


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", 0.55), hy + spec.get("dy", -0.12)
    green = C.mat("Prop_FrogGreen", (130, 206, 110), 0.6, 0.12)
    tummy = C.mat("Prop_FrogTummy", (240, 246, 190), 0.65, 0.1)
    white = C.mat("Prop_FrogWhite", (255, 255, 255), 0.4, 0.2, emit=0.15)
    eye = C.mat("Prop_FrogEye", (40, 30, 50), 0.3, 0.5)
    cheek = C.mat("Prop_FrogCheek", (255, 150, 170), 0.6, 0.1)
    red = C.mat("Prop_FrogBalloon", (255, 120, 130), 0.35, 0.4)
    P = {"_x0": x0, "_y0": y0, "_hx": hx}
    root = P["root"] = C.empty("Prop_FrogRoot", col, (x0, y0, 0))
    P["body"] = C.ellipsoid("Prop_FrogBody", col, (0.14, 0.11, 0.12), green, (0, 0, 0.125), seg=28, rings=14,
                            outline=0.004, parent=root)
    P["tummy"] = C.ellipsoid("Prop_FrogTum", col, (0.085, 0.03, 0.07), tummy, (0, -0.09, 0.09), parent=root)
    for s in (-1, 1):
        P[f"bump{s}"] = C.ellipsoid(f"Prop_FrogBump{s}", col, (0.055, 0.05, 0.055), green, (s * 0.065, -0.02, 0.235),
                                    outline=0.004, parent=root)
        P[f"white{s}"] = C.ellipsoid(f"Prop_FrogEyeWhite{s}", col, (0.037, 0.016, 0.04), white,
                                     (s * 0.065, -0.062, 0.243), parent=root)
        P[f"eye{s}"] = C.ellipsoid(f"Prop_FrogPupil{s}", col, (0.019, 0.008, 0.024), eye,
                                   (s * 0.065, -0.078, 0.242), parent=root)
        P[f"shine{s}"] = C.ellipsoid(f"Prop_FrogShine{s}", col, (0.007, 0.004, 0.008), white,
                                     (s * 0.065 + 0.007, -0.086, 0.252), parent=root)
        P[f"cheek{s}"] = C.ellipsoid(f"Prop_FrogCheek{s}", col, (0.022, 0.007, 0.013), cheek,
                                     (s * 0.088, -0.095, 0.145), parent=root)
        P[f"foot{s}"] = C.ellipsoid(f"Prop_FrogFoot{s}", col, (0.062, 0.062, 0.025), green, (s * 0.1, -0.07, 0.025),
                                    outline=0.004, parent=root)
    for j in range(7):                                       # wide smile from little dots
        a = math.radians(205 + j * 21.7)
        P[f"smile{j}"] = C.ellipsoid(f"Prop_FrogSmile{j}", col, (0.007, 0.005, 0.007), eye,
                                     (0.048 * math.cos(a), -0.108, 0.175 + 0.032 * math.sin(a)), parent=root)
    bal = P["balloon"] = C.empty("Prop_FrogBalloonRoot", col, (0.14, -0.02, 0.12), parent=root)
    P["string"] = C.limb("Prop_FrogString", col, (0, 0, 0), (0.05, 0, 0.2), 0.004, eye, parent=bal)
    P["ball"] = C.ellipsoid("Prop_FrogBalloonBall", col, (0.075, 0.07, 0.09), red, (0.055, 0, 0.28),
                            outline=0.004, parent=bal)
    return P


def _ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def animate(P, t, ctx, spec):
    keys = spec.get("keys") or [[0, "sit"]]
    mode, since, prev = "sit", t, "sit"
    for at, m in keys:
        if t >= at:
            prev, mode, since = mode, m, t - at
    x, y, z, balloon = P["_x0"], P["_y0"], 0.0, False
    if mode == "up":
        z = 0.5 * _ease(since / 0.9) + 0.015 * math.sin(since * 2.5)
        balloon = True
    elif mode == "down":
        z = 0.5 * (1 - _ease(since / 1.2)) if prev == "up" else 0.0
        balloon = prev == "up"
    elif mode == "fast":
        x += 0.13 * math.sin(since * 6.0)
        z = 0.1 * abs(math.sin(since * math.pi * 3.0))
    elif mode == "slow":
        x += 0.1 * math.sin(since * 1.0)
        z = 0.07 * abs(math.sin(since * math.pi * 0.6))
    elif mode == "wave":
        z = 0.05 * abs(math.sin(since * math.pi * 1.4))
    k = float(spec.get("size", 1.0))
    pop = spec.get("pop_at")
    if pop is not None:
        u = max(0.0, min(1.0, (t - pop) / 0.9))
        if u < 1.0:
            sx = P["_hx"] + spec.get("from_dx", -0.55)
            x = sx + (x - sx) * _ease(u)
            z += 0.2 * (1 - u) + 0.35 * math.sin(u * math.pi)
            k *= 0.001 if t < pop else 0.4 + 0.6 * u
    P["root"].location = (x, y, z)
    P["root"].scale = (k, k, k)
    P["balloon"].scale = (1, 1, 1) if balloon else (0.001, 0.001, 0.001)
    blink = (t % 3.3) > 3.3 - 0.13
    for s in (-1, 1):
        P[f"eye{s}"].scale = (1, 1, 0.15 if blink else 1.0)
