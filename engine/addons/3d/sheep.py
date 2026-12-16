"""A little woolly sheep friend (3D stage prop "sheep"). Spec: {"name": "sheep", "dx": 0.5, "dy": -0.12, "move": "idle",
"eyes": "awake", "bow": "pink", "size": 1.0, "tag": "a"}
A round fluffy lamb (~0.33 m tall) with a coloured bow, facing the camera at host + (dx, dy) m. bow: pink | blue | yellow.
move: idle | bounce (slow soft bounces, "ph" offsets them) | trot_in (walks in from "from_dx", arrives by 3.5 s) | hop_over
(one slow hop at "at" s from dx to "to_dx"; "cushion": true puts a soft cushion half way). eyes: awake | drowsy | asleep
(asleep also settles down on its tummy). "yawn_at": seconds = one little yawn. "tag" makes names unique."""
import math

KIND = "prop"
NO_SHADOW = False

BOWS = {"pink": (240, 130, 165), "blue": (120, 165, 235), "yellow": (255, 205, 80)}


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", 0.5), hy + spec.get("dy", -0.12)
    n = "Prop_Sheep" + str(spec.get("tag", "a"))
    wool = C.mat(n + "Wool", (246, 242, 250), 0.7, 0.1)
    skin = C.mat(n + "Skin", (240, 196, 184), 0.6, 0.1)
    dark = C.mat(n + "Dark", (150, 120, 150), 0.6, 0.1)
    eye = C.mat(n + "Eye", (40, 30, 50), 0.3, 0.5)
    pink = C.mat(n + "Cheek", (255, 140, 160), 0.7, 0.05)
    bow = C.mat(n + "Bow", BOWS.get(spec.get("bow", "pink"), BOWS["pink"]), 0.5, 0.2)
    P = {"_x0": x0, "_y0": y0}
    root = P["root"] = C.empty(n + "Root", col, (x0, y0, 0))
    for i, (sx, sy) in enumerate(((-0.06, -0.04), (0.06, -0.04), (-0.06, 0.05), (0.06, 0.05))):
        P[f"leg{i}"] = C.cylinder(f"{n}Leg{i}", col, 0.022, 0.09, dark, (sx, sy, 0.045), outline=0.003, parent=root)
    body = P["body"] = C.empty(n + "Body", col, (0, 0, 0), parent=root)
    P["wool"] = C.ellipsoid(n + "WoolMain", col, (0.12, 0.095, 0.095), wool, (0, 0.01, 0.155), outline=0.004, parent=body)
    puffs = ((-0.095, 0.0, 0.19), (0.095, 0.0, 0.19), (-0.1, 0.0, 0.12), (0.1, 0.0, 0.12), (-0.045, 0.0, 0.235),
             (0.045, 0.0, 0.235), (-0.045, -0.02, 0.09), (0.045, -0.02, 0.09))
    for i, loc in enumerate(puffs):
        P[f"puff{i}"] = C.ellipsoid(f"{n}Puff{i}", col, (0.055, 0.055, 0.052), wool, loc, outline=0.004, parent=body)
    head = P["head"] = C.empty(n + "HeadPivot", col, (0, -0.09, 0.22), parent=body)
    P["face"] = C.ellipsoid(n + "Face", col, (0.072, 0.055, 0.07), skin, (0, -0.02, 0), outline=0.004, parent=head)
    for i, (sx, sz, r) in enumerate(((-0.032, 0.064, 0.032), (0.0, 0.074, 0.036), (0.032, 0.064, 0.032))):
        P[f"tuft{i}"] = C.ellipsoid(f"{n}Tuft{i}", col, (r, r, r), wool, (sx, -0.025, sz), outline=0.003, parent=head)
    for s in (-1, 1):
        P[f"ear{s}"] = C.ellipsoid(f"{n}Ear{s}", col, (0.042, 0.016, 0.022), skin, (s * 0.092, 0.0, 0.015),
                                   (0, math.radians(s * 22), 0), outline=0.003, parent=head)
        P[f"eye{s}"] = C.ellipsoid(f"{n}Eye{s}", col, (0.011, 0.006, 0.015), eye, (s * 0.027, -0.075, 0.008), parent=head)
        P[f"cheek{s}"] = C.ellipsoid(f"{n}CheekB{s}", col, (0.013, 0.004, 0.008), pink, (s * 0.044, -0.068, -0.018), parent=head)
        P[f"bow{s}"] = C.ellipsoid(f"{n}BowWing{s}", col, (0.03, 0.014, 0.019), bow, (s * 0.027, -0.075, -0.078),
                                   (0, math.radians(-s * 18), 0), outline=0.003, parent=head)
    P["knot"] = C.ellipsoid(n + "Knot", col, (0.013, 0.014, 0.013), bow, (0, -0.082, -0.078), outline=0.002, parent=head)
    P["mouth"] = C.ellipsoid(n + "Mouth", col, (0.012, 0.004, 0.004), eye, (0, -0.075, -0.027), parent=head)
    if spec.get("cushion"):
        cush = C.mat(n + "Cushion", (255, 205, 110), 0.7, 0.1)
        mx = hx + (spec.get("dx", 0.5) + spec.get("to_dx", spec.get("dx", 0.5))) / 2
        P["cushion"] = C.ellipsoid(n + "Pillow", col, (0.17, 0.1, 0.07), cush, (mx, y0 - 0.02, 0.07), outline=0.004)
    return P


def _ease(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def animate(P, t, ctx, spec):
    D = ctx["D"]
    hx = ctx["host_xy"][0]
    move = spec.get("move", "idle")
    eyes = spec.get("eyes", "awake")
    size = spec.get("size", 1.0)
    ph = spec.get("ph", 0.0)
    x, z, tilt = P["_x0"], 0.0, 0.0
    if move == "bounce":
        z = 0.07 * abs(math.sin(math.pi * (t * 0.8 + ph)))
        tilt = 4 * math.sin(math.pi * (t * 0.8 + ph))
    elif move == "trot_in":
        k = _ease(t / 3.5)
        a = hx + spec.get("from_dx", spec.get("dx", 0.5) + 0.8)
        x = a + (P["_x0"] - a) * k
        z = 0.035 * abs(math.sin(t * 5.0)) * (1 - k)
    elif move == "hop_over":
        k = max(0.0, min(1.0, (t - spec.get("at", 1.5)) / 2.2))
        x = P["_x0"] + (hx + spec.get("to_dx", spec.get("dx", 0.5)) - P["_x0"]) * _ease(k)
        z = 0.3 * math.sin(math.pi * k)
    asleep = eyes == "asleep"
    P["root"].location = (x, P["_y0"], z)
    P["root"].rotation_euler = (0, D(tilt), 0)
    P["root"].scale = (size, size, size)
    breathe = 1 + 0.025 * math.sin(t * 1.7 + ph * 3)
    P["body"].location = (0, 0, -0.055 if asleep else 0.0)
    P["body"].scale = (1, 1, breathe)
    for i in range(4):
        P[f"leg{i}"].scale = (1, 1, 0.25 if asleep else 1.0)
    yawn_at = spec.get("yawn_at")
    yawn = 0.0
    if yawn_at is not None and yawn_at <= t <= yawn_at + 2.0:
        yawn = math.sin(math.pi * (t - yawn_at) / 2.0)
    P["head"].rotation_euler = (D(10 if asleep else (6 if eyes == "drowsy" else 0) - 12 * yawn),
                                D((8 if asleep else 3 * math.sin(t * 1.3 + ph * 2))), 0)
    P["mouth"].scale = (1, 1, 1 + 3.0 * yawn)
    blink = (t + ph) % 3.3 > 3.3 - 0.13
    if asleep or yawn > 0.4:
        open_k = 0.13
    elif eyes == "drowsy":
        open_k = 0.45 + 0.15 * math.sin(t * 1.2)
    else:
        open_k = 0.13 if blink else 1.0
    for s in (-1, 1):
        P[f"eye{s}"].scale = (1, 1, open_k)
