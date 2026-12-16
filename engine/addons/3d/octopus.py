"""Opal the octopus (3D stage prop "octopus").
Spec: {"name": "octopus", "dx": 0.55, "dy": -0.15, "move": "idle", "colors": [[0, "orange"], [3.0, "sand"]],
       "hearts": 3, "hearts_at": 1.0, "heart_col": "pink", "count_from": 1.0, "step": 0.7,
       "squeeze": {"from_dx": 1.05, "to_dx": 0.2, "t0": 1.0, "t1": 4.5}, "size": 1.0}
A round, friendly octopus (~0.45 m tall) with eight arms. move: idle | wave (two arms wave) | dance.
colors: [[time_s, name], ...] name orange | sand | green | pink (the body changes colour at that time).
hearts: 1-3 hearts float above (heart_col pink | blue), popping in from hearts_at. count_from: from that second the
arms lift one by one every "step" s. squeeze: the octopus flattens and slides between two little rocks.
"""
import math

KIND = "prop"
NO_SHADOW = False

COLS = {"orange": (255, 168, 128), "sand": (238, 214, 156), "green": (150, 210, 160), "pink": (250, 170, 200)}
ANG = [195 + 150 * k / 7 for k in range(8)]


def build(ctx, spec):
    C, D, col = ctx["C"], ctx["D"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", 0.55), hy + spec.get("dy", -0.15)
    sq = spec.get("squeeze")
    P = {"_x0": x0, "_y0": y0, "_names": [c for _, c in spec.get("colors", [[0, "orange"]])]}
    names = sorted(set(P["_names"]))
    P["_variants"] = names
    eyew = C.mat("Prop_OctoEyeW", (255, 255, 255), 0.3, 0.2)
    eyed = C.mat("Prop_OctoEyeD", (40, 30, 50), 0.3, 0.5)
    cheek = C.mat("Prop_OctoCheek", (255, 150, 170), 0.6, 0.1)
    for nm in names:
        m = C.mat("Prop_Octo_" + nm, COLS.get(nm, COLS["orange"]), 0.55, 0.15)
        r = P[f"{nm}_root"] = C.empty(f"Prop_Octo_{nm}_Root", col, (x0, y0, 0))
        P[f"{nm}_head"] = C.ellipsoid(f"Prop_Octo_{nm}_Head", col, (0.14, 0.12, 0.16), m, (0, 0, 0.29), outline=0.004, parent=r)
        for sd, side in ((-1, "L"), (1, "R")):
            P[f"{nm}_eyew{side}"] = C.ellipsoid(f"Prop_Octo_{nm}_EyeW{side}", col, (0.04, 0.02, 0.05), eyew,
                                                (sd * 0.06, -0.118, 0.3), outline=0.003, parent=r)
            P[f"{nm}_eyep{side}"] = C.ellipsoid(f"Prop_Octo_{nm}_EyeP{side}", col, (0.022, 0.012, 0.03), eyed,
                                                (sd * 0.06, -0.138, 0.298), parent=r)
            P[f"{nm}_cheek{side}"] = C.ellipsoid(f"Prop_Octo_{nm}_Cheek{side}", col, (0.025, 0.01, 0.016), cheek,
                                                 (sd * 0.1, -0.108, 0.24), parent=r)
        P[f"{nm}_mouth"] = C.ellipsoid(f"Prop_Octo_{nm}_Mouth", col, (0.03, 0.008, 0.012), eyed, (0, -0.12, 0.235), parent=r)
        for k in range(8):
            a = ANG[k]
            piv = P[f"{nm}_a{k}"] = C.empty(f"Prop_Octo_{nm}_Arm{k}", col,
                                            (0.09 * math.cos(D(a)), 0.09 * math.sin(D(a)), 0.07), parent=r)
            piv.rotation_euler = (0, D(-6), D(a))
            C.limb(f"Prop_Octo_{nm}_A{k}s1", col, (0, 0, 0), (0.11, 0, 0), 0.034, m, outline=0.003, parent=piv)
            j1 = P[f"{nm}_a{k}j1"] = C.empty(f"Prop_Octo_{nm}_A{k}J1", col, (0.11, 0, 0), parent=piv)
            C.limb(f"Prop_Octo_{nm}_A{k}s2", col, (0, 0, 0), (0.1, 0, 0), 0.027, m, outline=0.003, parent=j1)
            j2 = P[f"{nm}_a{k}j2"] = C.empty(f"Prop_Octo_{nm}_A{k}J2", col, (0.1, 0, 0), parent=j1)
            C.limb(f"Prop_Octo_{nm}_A{k}s3", col, (0, 0, 0), (0.085, 0, 0), 0.02, m, outline=0.003, parent=j2)
    n_h = int(spec.get("hearts", 0))
    P["_nh"] = n_h
    if n_h:
        hc = (120, 190, 255) if spec.get("heart_col") == "blue" else (255, 120, 160)
        hm = C.mat("Prop_OctoHeart", hc, 0.4, 0.2, 0.0, 0.4)
        for i in range(n_h):
            hr = P[f"heart{i}"] = C.empty(f"Prop_OctoHeart{i}", col, (x0 + (i - 1) * 0.17, y0 - 0.02, 0.72))
            C.ellipsoid(f"Prop_OctoHeart{i}L", col, (0.026, 0.02, 0.026), hm, (-0.0185, 0, 0.018), parent=hr)
            C.ellipsoid(f"Prop_OctoHeart{i}R", col, (0.026, 0.02, 0.026), hm, (0.0185, 0, 0.018), parent=hr)
            C.box(f"Prop_OctoHeart{i}B", col, (0.052, 0.04, 0.052), hm, (0, 0, -0.002), (0, D(45), 0), parent=hr)
    if sq:
        rm = C.mat("Prop_OctoRock", (190, 180, 170), 0.8, 0.05)
        gx = x0 + (sq["to_dx"] - spec.get("dx", 0.55) + 0) / 2 + (sq["from_dx"] - sq["to_dx"]) / 2 * 0
        gx = hx + (sq["from_dx"] + sq["to_dx"]) / 2
        P["_gx"] = gx
        P["rockL"] = C.ellipsoid("Prop_OctoRockL", col, (0.12, 0.13, 0.2), rm, (gx - 0.19, y0, 0.14), outline=0.004)
        P["rockR"] = C.ellipsoid("Prop_OctoRockR", col, (0.12, 0.13, 0.2), rm, (gx + 0.19, y0, 0.14), outline=0.004)
    return P


def _pulse(t, t0, d=0.6):
    k = (t - t0) / d
    return math.sin(math.pi * k) if 0 < k < 1 else 0.0


def animate(P, t, ctx, spec):
    D = ctx["D"]
    keys = spec.get("colors", [[0, "orange"]])
    cur = keys[0][1]
    for tk, nm in keys:
        if t >= tk:
            cur = nm
    size = spec.get("size", 1.4)
    move = spec.get("move", "idle")
    cf = spec.get("count_from")
    step = spec.get("step", 0.7)
    sq = spec.get("squeeze")
    x, f = P["_x0"], 0.0
    if sq:
        hx = ctx["host_xy"][0]
        u = min(1.0, max(0.0, (t - sq["t0"]) / (sq["t1"] - sq["t0"])))
        u = u * u * (3 - 2 * u)
        x = hx + sq["from_dx"] + (sq["to_dx"] - sq["from_dx"]) * u
        d = abs(x - P["_gx"])
        f = max(0.0, min(1.0, (0.3 - d) / 0.12))
        f = f * f * (3 - 2 * f)
    for nm in P["_variants"]:
        vis = size if nm == cur else 0.0001
        r = P[f"{nm}_root"]
        r.location = (x, P["_y0"], 0.006 * math.sin(t * 2.2))
        r.scale = (vis * (1 - 0.55 * f), vis, vis * (1 + 0.05 * f))
        blink = (t % 3.3) > 3.3 - 0.13
        for side in ("L", "R"):
            P[f"{nm}_eyew{side}"].scale = (1, 1, 0.15 if blink else 1.0)
            P[f"{nm}_eyep{side}"].scale = (1, 1, 0.15 if blink else 1.0)
        for k in range(8):
            lift = 12 + 8 * math.sin(t * 2.0 + k)
            if move == "wave" and k >= 6:
                lift += 40 + 30 * math.sin(t * 6 + k)
            if move == "dance":
                lift += 20 * math.sin(t * 4 + k * 0.8)
            if cf is not None:
                lift += 70 * _pulse(t, cf + k * step)
            P[f"{nm}_a{k}j1"].rotation_euler = (0, D(-lift), D(8 * math.sin(t * 1.6 + k)))
            P[f"{nm}_a{k}j2"].rotation_euler = (0, D(-lift * 0.8), 0)
    n_h = P["_nh"]
    ha = spec.get("hearts_at", 1.0)
    for i in range(n_h):
        k = max(0.0, min(1.0, (t - ha - i * 0.5) / 0.4))
        beat = 1 + 0.12 * max(0.0, math.sin(2 * math.pi * 1.2 * t))
        sc = 1.8 * k * beat
        P[f"heart{i}"].scale = (max(sc, 0.0001),) * 3
        P[f"heart{i}"].location = (P["_x0"] + (i - 1) * 0.17, P["_y0"] - 0.02, 0.72 + 0.01 * math.sin(t * 2 + i))
