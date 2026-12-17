"""Wisp, a little cloud friend (3D stage prop "cloud_friend"). Spec: {"name": "cloud_friend", "dx": 0.55, "dy": -0.1, "z": 0.5, "keys": [[0, 0.0]], "move": "float", "eyes": "awake", "size": 1.0}
A soft round cloud with a friendly face (~0.45 m wide) at host + (dx, dy) m, centre height z m. keys: [[time_s, pillow], ...] pillow 0 = fluffy cloud, 1 = plump pillow with four corners. move: float | drift_in (floats down from the upper right, arrives by 4 s) | rise (floats straight up ~0.5 m over 3 s, from "rise_at" s, default 0.5) | still. "drips": true = blue drops fall from its underside (a raining / dripping cloud, three a second). eyes: awake | drowsy | asleep. "yawn_at": seconds = one tiny yawn."""
import math

KIND = "prop"
NO_SHADOW = True

# (cloud x, z, rx, rz) -> (pillow x, z, rx, rz): body first, then the four puffs that become corners
PUFFS = [((0.0, 0.0, 0.14, 0.105), (0.0, 0.0, 0.1, 0.07)),
         ((-0.14, -0.025, 0.085, 0.075), (-0.19, -0.11, 0.042, 0.036)),
         ((0.14, -0.025, 0.085, 0.075), (0.19, -0.11, 0.042, 0.036)),
         ((-0.065, 0.075, 0.09, 0.08), (-0.19, 0.11, 0.042, 0.036)),
         ((0.075, 0.065, 0.08, 0.075), (0.19, 0.11, 0.042, 0.036))]


def _ease(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def _key(keys, t):
    v = keys[0][1]
    for t0, target in keys[1:]:
        v += (target - v) * _ease((t - t0) / 2.0)
    return v


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0, z0 = hx + spec.get("dx", 0.55), hy + spec.get("dy", -0.1), spec.get("z", 0.5)
    white = C.mat("Prop_CloudWhite", (236, 238, 255), 0.7, 0.05, emit=0.12)
    ink = C.mat("Prop_CloudInk", (50, 40, 80), 0.4, 0.3)
    pink = C.mat("Prop_CloudCheek", (255, 160, 185), 0.7, 0.05, emit=0.1)
    P = {"_x0": x0, "_y0": y0, "_z0": z0}
    root = P["root"] = C.empty("Prop_CloudRoot", col, (x0, y0, z0))
    for i, ((cx, cz, rx, rz), _) in enumerate(PUFFS):
        ry = 0.085 if i == 0 else 0.062
        P[f"puff{i}"] = C.ellipsoid(f"Prop_CloudPuff{i}", col, (rx, ry, rz), white, (cx, 0, cz), outline=0.004, parent=root)
        P[f"_r{i}"] = (rx, rz)
    # the pillow itself: a plump rounded cushion that grows as the cloud changes shape
    P["cushion"] = C.box("Prop_CloudCushion", col, (0.40, 0.16, 0.245), white, (0, 0, 0), bevel=0.075, outline=0.004, parent=root)
    for s in (-1, 1):
        P[f"eye{s}"] = C.ellipsoid(f"Prop_CloudEye{s}", col, (0.017, 0.008, 0.022), ink, (s * 0.048, -0.088, 0.012), parent=root)
        P[f"cheek{s}"] = C.ellipsoid(f"Prop_CloudCheek{s}", col, (0.022, 0.006, 0.013), pink, (s * 0.082, -0.08, -0.025), parent=root)
    P["mouth"] = C.ellipsoid("Prop_CloudMouth", col, (0.018, 0.006, 0.008), ink, (0, -0.088, -0.028), parent=root)
    if spec.get("drips"):        # drops fall from the underside to the floor (world space: they do not ride the cloud)
        drop = C.mat("Prop_CloudDrop", (120, 190, 250), 0.1, 0.5, emit=0.35)
        P["_drops"] = []
        for i in range(6):
            d = C.ellipsoid(f"Prop_CloudDrop{i}", col, (0.016, 0.016, 0.026), drop, (x0, y0, z0), outline=0.003)
            d.visible_shadow = False
            P["_drops"].append((d, (-0.12, 0.0, 0.12, -0.06, 0.06, 0.0)[i], i / 6.0))
    return P


def animate(P, t, ctx, spec):
    move = spec.get("move", "float")
    size = spec.get("size", 1.0)
    k = _key(spec.get("keys", [[0, 0.0]]), t)
    x, z = P["_x0"], P["_z0"]
    if move == "drift_in":
        away = 1.0 - _ease(t / 4.0)
        x += 0.45 * away
        z += 0.45 * away
    if move == "rise":
        z += 0.5 * _ease((t - float(spec.get("rise_at", 0.5))) / 3.0)
    if move != "still":
        x += 0.015 * math.sin(t * 0.7)
        z += 0.022 * math.sin(t * 1.1)
    breathe = 1.0 + 0.02 * math.sin(t * 1.6)
    P["root"].location = (x, P["_y0"], z)
    for d, dx, ph in P.get("_drops", []):     # each drop: from under the cloud down to the floor in ~0.6 s, then again
        u = (t * 1.6 + ph) % 1.0
        top = z - 0.11 * size
        d.location = (x + dx * size, P["_y0"] - 0.02, top - (top - 0.02) * u * u)
        sc = 1.0 if u < 0.92 else 0.0
        d.scale = (sc, sc, sc * (1.0 + 0.6 * u))
    P["root"].scale = (size * breathe, size, size * breathe)
    for i, (a, b) in enumerate(PUFFS):
        cx, cz, rx, rz = [a[j] + (b[j] - a[j]) * k for j in range(4)]
        o = P[f"puff{i}"]
        r0x, r0z = P[f"_r{i}"]
        o.location = (cx, 0, cz)
        o.scale = (rx / r0x, 1, rz / r0z)
    c = max(0.001, k)
    P["cushion"].scale = (c, c, c)
    eyes = spec.get("eyes", "awake")
    shut = (t % 3.3) > 3.3 - 0.15
    open_k = 1.0
    if eyes == "drowsy":
        open_k = 0.45
    if eyes == "asleep" or shut:
        open_k = 0.16
    for s in (-1, 1):
        P[f"eye{s}"].scale = (1, 1, open_k)
    yawn = 0.0
    if "yawn_at" in spec:
        u = (t - spec["yawn_at"]) / 2.2
        if 0.0 < u < 1.0:
            yawn = math.sin(math.pi * u)
    P["mouth"].scale = (1 - 0.15 * yawn, 1, 1 + 2.2 * yawn)
