"""Buzzy the bee (3D stage prop "bee"). Spec: {"name": "bee", "dx": 0.5, "dy": -0.15, "z": 0.75, "move": "hover", "size": 1.0}
A round, friendly bumblebee facing the camera (~0.3 m), hovering at host + (dx, dy) m, height z m.
move: hover (gentle bobbing in place) | fly_in (flies in from the right, arrives by 2.4 s) | loop (slow circles)
      | dance (happy side-to-side wiggle). Wings flutter softly all the time. No stinger."""
import math

KIND = "prop"
NO_SHADOW = True


def build(ctx, spec):
    C, col, D = ctx["C"], ctx["coll"], ctx["D"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", 0.5), hy + spec.get("dy", -0.15)
    z0 = float(spec.get("z", 0.75))
    yel = C.mat("Prop_BeeYellow", (255, 210, 80), 0.55, 0.15)
    blk = C.mat("Prop_BeeStripe", (80, 66, 90), 0.6, 0.1)
    wing = C.mat("Prop_BeeWing", (215, 240, 255), 0.3, 0.3, emit=0.35)
    eye = C.mat("Prop_BeeEye", (40, 30, 50), 0.3, 0.5)
    shine = C.mat("Prop_BeeShine", (255, 255, 255), 0.3, 0.2, emit=0.5)
    cheek = C.mat("Prop_BeeCheek", (255, 150, 170), 0.6, 0.1)
    P = {"_x0": x0, "_y0": y0, "_z0": z0}
    root = P["root"] = C.empty("Prop_BeeRoot", col, (x0, y0, z0))
    rx, ry, rz = 0.13, 0.11, 0.12
    P["body"] = C.ellipsoid("Prop_BeeBody", col, (rx, ry, rz), yel, (0, 0, 0), seg=28, rings=14, outline=0.004,
                            parent=root)
    for j, zz in enumerate((-0.035, -0.085)):           # two soft stripes across the lower tummy
        w = math.sqrt(max(0.05, 1 - (zz / rz) ** 2))
        P[f"stripe{j}"] = C.ellipsoid(f"Prop_BeeStripe{j}", col, (rx * w * 1.02, ry * w * 1.02, 0.017), blk,
                                      (0, 0, zz), seg=28, rings=8, parent=root)
    for s in (-1, 1):
        P[f"eye{s}"] = C.ellipsoid(f"Prop_BeeEye{s}", col, (0.019, 0.01, 0.026), eye,
                                   (s * 0.042, -ry + 0.008, 0.04), parent=root)
        P[f"shine{s}"] = C.ellipsoid(f"Prop_BeeShine{s}", col, (0.007, 0.004, 0.008), shine,
                                     (s * 0.042 + 0.007, -ry + 0.0, 0.05), parent=root)
        P[f"cheek{s}"] = C.ellipsoid(f"Prop_BeeCheek{s}", col, (0.018, 0.006, 0.011), cheek,
                                     (s * 0.075, -ry + 0.025, 0.005), parent=root)
        piv = P[f"wingpiv{s}"] = C.empty(f"Prop_BeeWingPiv{s}", col, (s * 0.06, 0.04, 0.08), parent=root)
        P[f"wing{s}"] = C.ellipsoid(f"Prop_BeeWing{s}", col, (0.085, 0.012, 0.05), wing,
                                    (s * 0.07, 0, 0.035), (0, D(-s * 25), 0), outline=0.003, parent=piv)
        P[f"ant{s}"] = C.limb(f"Prop_BeeAnt{s}", col, (s * 0.03, -0.02, 0.105), (s * 0.06, -0.03, 0.18), 0.006,
                              blk, parent=root)
        P[f"antTip{s}"] = C.ellipsoid(f"Prop_BeeAntTip{s}", col, (0.017, 0.017, 0.017), blk,
                                      (s * 0.062, -0.03, 0.185), parent=root)
    for j in range(5):                                   # smile from little dots
        a = math.radians(200 + j * 35)
        P[f"smile{j}"] = C.ellipsoid(f"Prop_BeeSmile{j}", col, (0.006, 0.004, 0.006), eye,
                                     (0.025 * math.cos(a), -ry + 0.012, 0.0 + 0.018 * math.sin(a)), parent=root)
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]
    move = spec.get("move", "hover")
    x, y, z = P["_x0"], P["_y0"], P["_z0"]
    bob = 0.03 * math.sin(t * 2.6)
    if move == "fly_in":
        u = max(0.0, min(1.0, t / 2.4))
        u = u * u * (3 - 2 * u)
        x += 1.4 * (1 - u)
        z += 0.15 * math.sin(u * math.pi * 2) * (1 - u)
    elif move == "loop":
        x += 0.12 * math.sin(t * 1.2)
        y += 0.06 * math.cos(t * 1.2)
        z += 0.06 * math.sin(t * 2.4)
    elif move == "dance":
        x += 0.07 * math.sin(t * 3.0)
    P["root"].location = (x, y, z + bob)
    k = float(spec.get("size", 1.0))
    P["root"].scale = (k, k, k)
    P["root"].rotation_euler = (0, D(8 * math.sin(t * 3.0 if move == "dance" else t * 1.4)), D(-10))
    for s in (-1, 1):
        P[f"wingpiv{s}"].rotation_euler = (0, D(s * 22 * math.sin(t * 11.0)), 0)
    blink = (t % 3.3) > 3.3 - 0.13
    for s in (-1, 1):
        P[f"eye{s}"].scale = (1, 1, 0.15 if blink else 1.0)
