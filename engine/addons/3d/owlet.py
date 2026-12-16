"""Olive the little owlet (3D stage prop "owlet"). Spec: {"name": "owlet", "dx": 0.5, "dy": -0.14, "z": 0.0, "move": "idle", "eyes": "awake", "size": 1.0}
A small round lilac-brown owl with a cream tummy and big eyes (~0.36 m tall) at host + (dx, dy) m, feet at height z,
facing the camera. move: idle | fly_in (flutters down from the upper right, arrives by 4 s) | shy (wings up by the beak,
head tipped) | wave | breathe (slow wings out and in) | happy (small soft hops) | tuck (settles down, wings folded).
eyes: awake | shy | drowsy | asleep. "yawn_at": seconds = one little yawn.
"""
import math

KIND = "prop"
NO_SHADOW = False


def build(ctx, spec):
    C, D, col = ctx["C"], ctx["D"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", 0.5), hy + spec.get("dy", -0.14)
    body = C.mat("Prop_OwletBody", (176, 146, 196), 0.7, 0.08)
    wing = C.mat("Prop_OwletWing", (146, 116, 170), 0.7, 0.08)
    cream = C.mat("Prop_OwletCream", (255, 234, 208), 0.65, 0.08)
    beak = C.mat("Prop_OwletBeak", (255, 178, 80), 0.5, 0.2)
    eye = C.mat("Prop_OwletEye", (40, 30, 50), 0.3, 0.5)
    white = C.mat("Prop_OwletWhite", (255, 255, 255), 0.5, 0.2, emit=0.25)
    pink = C.mat("Prop_OwletCheek", (255, 150, 170), 0.7, 0.05)
    P = {"_x0": x0, "_y0": y0}
    root = P["root"] = C.empty("Prop_OwletRoot", col, (x0, y0, 0))

    def ball(name, r, m, loc, parent=root, ol=0.004, rot=(0, 0, 0)):
        P[name] = C.ellipsoid("Prop_Owlet_" + name, col, r, m, loc, rot, outline=ol, parent=parent)
        return P[name]

    for s in (-1, 1):
        ball(f"foot{s}", (0.045, 0.055, 0.022), beak, (s * 0.06, -0.06, 0.022))
    ball("body", (0.14, 0.11, 0.15), body, (0, 0, 0.16))
    ball("tummy", (0.095, 0.045, 0.095), cream, (0, -0.082, 0.125), ol=0.0)
    head = P["head"] = C.empty("Prop_OwletHeadPivot", col, (0, -0.005, 0.27), parent=root)
    ball("skull", (0.14, 0.11, 0.115), body, (0, 0, 0.02), parent=head)
    for s in (-1, 1):
        ball(f"tuft{s}", (0.028, 0.024, 0.06), wing, (s * 0.095, 0.0, 0.125), parent=head, rot=(0, D(s * 32), 0))
        ball(f"disc{s}", (0.06, 0.025, 0.062), cream, (s * 0.056, -0.093, 0.025), parent=head, ol=0.003)
        ball(f"eye{s}", (0.028, 0.012, 0.033), eye, (s * 0.052, -0.119, 0.028), parent=head, ol=0.0)
        ball(f"shine{s}", (0.009, 0.005, 0.01), white, (s * 0.052 + 0.01, -0.132, 0.042), parent=head, ol=0.0)
        ball(f"lid{s}", (0.03, 0.008, 0.006), eye, (s * 0.052, -0.12, 0.022), parent=head, ol=0.0)
        ball(f"cheek{s}", (0.019, 0.008, 0.012), pink, (s * 0.092, -0.108, -0.028), parent=head, ol=0.0)
        piv = P[f"wing{s}"] = C.empty(f"Prop_OwletWingPivot{s}", col, (s * 0.12, -0.02, 0.22), parent=root)
        ball(f"feather{s}", (0.042, 0.05, 0.1), wing, (s * 0.018, 0, -0.08), parent=piv)
    ball("beak", (0.022, 0.025, 0.024), beak, (0, -0.12, -0.012), parent=head, ol=0.002)
    ball("mouth", (0.018, 0.012, 0.022), eye, (0, -0.118, -0.045), parent=head, ol=0.0)
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]
    move = spec.get("move", "idle")
    s = spec.get("size", 1.0)
    x, z, tilt, nod = P["_x0"], spec.get("z", 0.0), 0.0, 0.0
    lift = [4.0, 4.0]                                   # wing angle out from the body (deg), left / right
    fwd = 0.0
    if move == "fly_in":
        k = min(1.0, t / 4.0)
        e = k * k * (3 - 2 * k)
        x += 0.35 * (1 - e)
        z += 0.45 * (1 - e)
        flutter = (45 + 22 * math.sin(t * 7.0)) * (1 - e)
        lift = [4 + flutter, 4 + flutter]
    elif move == "shy":
        lift = [34 + 3 * math.sin(t * 1.6)] * 2
        fwd = -128
        tilt, nod = 9.0, 10.0
    elif move == "wave":
        lift[1] = 125 + 18 * math.sin(t * 3.2)
    elif move == "breathe":
        k = 0.5 - 0.5 * math.cos(t * 1.25)
        lift = [6 + 55 * k] * 2
    elif move == "happy":
        z += 0.025 * abs(math.sin(t * 2.8))
        lift = [30 + 14 * math.sin(t * 2.8)] * 2
    elif move == "tuck":
        z -= 0.012
        tilt, nod = 12.0, 8.0
    P["root"].location = (x, P["_y0"], z)
    P["root"].rotation_euler = (0, 0, D(-12))
    P["root"].scale = (s, s, s)
    P["body"].scale = (1, 1, 1.0 + 0.018 * math.sin(t * 1.8))
    P["head"].rotation_euler = (D(nod), D(tilt + 2.5 * math.sin(t * 1.1)), 0)
    for i, side in enumerate((-1, 1)):
        shy = move == "shy"
        P[f"wing{side}"].location = (side * (0.105 if shy else 0.12), -0.11 if shy else -0.02, 0.2 if shy else 0.22)
        P[f"wing{side}"].rotation_euler = (D(fwd), D(-side * lift[i]), 0)
    eyes = spec.get("eyes", "awake")
    open_k = {"awake": 1.0, "shy": 0.75, "drowsy": 0.5 + 0.12 * math.sin(t * 1.3), "asleep": 0.0}[eyes]
    if (t % 3.3) > 3.3 - 0.13:
        open_k = 0.0
    yawn = 0.0
    at = spec.get("yawn_at")
    if at is not None and at <= t <= at + 2.4:
        yawn = math.sin(math.pi * (t - at) / 2.4)
        open_k = min(open_k, max(0.0, 1.0 - 1.4 * yawn))
    gone = (0.001, 0.001, 0.001)
    shut = open_k < 0.12
    for side in (-1, 1):
        P[f"eye{side}"].scale = gone if shut else (1, 1, open_k)
        P[f"shine{side}"].scale = (1, 1, 1) if open_k > 0.6 else gone
        P[f"lid{side}"].scale = (1, 1, 1) if shut else gone
    P["mouth"].scale = (yawn, yawn, yawn) if yawn > 0.05 else gone
