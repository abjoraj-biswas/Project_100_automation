"""Day-of-the-week card (3D stage prop "day_card"): big coloured day names on a white card, seven dots showing the place.
Spec: {"name": "day_card", "words": ["MONDAY"], "ats": [0.3], "dots": [1], "dx": 0.8, "dy": -0.1, "z": 0.65, "tag": "a"}
words: day names in capitals or "?" (1 or 2 lines), each popping in at its "ats" time. dots: which of the 7 dots are lit.
"mode": "week" lists all seven days top to bottom, popping in at "ats" (7 times)."""
import math

KIND = "prop"
NO_SHADOW = True

DAYS = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"]
COLS = [(225, 60, 80), (232, 120, 20), (190, 135, 0), (50, 150, 70), (30, 120, 220), (135, 85, 200), (220, 65, 145)]


def _text(ctx, name, text, size, mat, parent, loc):
    bpy = ctx["bpy"]
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = text
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = size
    cu.extrude = size * 0.06
    cu.offset = size * 0.018      # bolder strokes, easier to read
    ob = bpy.data.objects.new(name, cu)
    ctx["coll"].objects.link(ob)
    cu.materials.append(mat)
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = (ctx["D"](90), 0, 0)
    return ob


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    tag = str(spec.get("tag", "a"))
    nm = f"Prop_Day{tag}"
    week = spec.get("mode") == "week"
    words = DAYS if week else list(spec.get("words", ["MONDAY"]))
    ats = list(spec.get("ats", []))
    white = C.mat("Prop_DayWhite", (255, 253, 246), 0.7, 0.05, emit=0.15)
    edge = C.mat("Prop_DayEdge", (120, 190, 240), 0.6, 0.1, emit=0.05)
    off = C.mat("Prop_DayDotOff", (205, 205, 218), 0.6, 0.1)
    mats = {d: C.mat(f"Prop_DayInk{i}", COLS[i], 0.6, 0.1, emit=0.1) for i, d in enumerate(DAYS)}
    ask = C.mat("Prop_DayInkAsk", (30, 120, 220), 0.6, 0.1, emit=0.1)
    x0, y0 = hx + spec.get("dx", 0.8), hy + spec.get("dy", -0.1)
    P = {"_x0": x0, "_y0": y0, "_z0": float(spec.get("z", 0.65)), "_pops": [], "_k": 1.18 if week else 1.35}
    root = P["root"] = C.empty(nm + "Root", col, (x0, y0, P["_z0"]))

    w, h = (0.56, 0.74) if week else (0.74, 0.46)
    P["edge"] = C.box(nm + "Edge", col, (w + 0.05, 0.03, h + 0.05), edge, (0, 0.012, 0), bevel=0.012,
                      outline=0.004, parent=root)
    P["card"] = C.box(nm + "Card", col, (w, 0.03, h), white, (0, -0.004, 0), bevel=0.01, parent=root)

    for i, word in enumerate(words):
        key = f"w{tag}{i}"
        if week:
            size, z = 0.074, 0.294 - i * 0.098
        else:
            base = 0.3 if word == "?" else 0.15
            size = min(base, 0.69 / (0.66 * len(word)))
            if len(words) == 1:
                z = 0.045
            else:
                z = 0.12 - i * 0.18
                size = min(size, 0.17)
        P[key] = C.empty(f"{nm}Word{i}", col, (0, -0.028, z), parent=root)
        # the text must be in P too, so "from" / "until" hide it with the rest of the card
        P[f"text{i}"] = _text(ctx, f"{nm}Text{i}", word, size, mats.get(word, ask), P[key], (0, 0, 0))
        P["_pops"].append((key, float(ats[i]) if i < len(ats) else 0.3 + 0.8 * i))

    if not week:
        lit = list(spec.get("dots", []))
        for d in range(7):
            on = (d + 1) in lit
            r = 0.032 if on else 0.022
            P[f"dot{d}"] = C.ellipsoid(f"{nm}Dot{d}", col, (r, 0.014, r), mats[DAYS[d]] if on else off,
                                       ((d - 3) * 0.088, -0.028, -0.165), outline=0.003, parent=root)
    return P


def animate(P, t, ctx, spec):
    P["root"].location = (P["_x0"], P["_y0"], P["_z0"] + 0.01 * math.sin(t * 1.7))
    k = float(spec.get("size", P["_k"]))
    P["root"].scale = (k, k, k)
    for key, at in P["_pops"]:
        u = max(0.0, min(1.0, (t - at) / 0.35))
        s = max(0.001, u * u * (3 - 2 * u) + 0.15 * math.sin(math.pi * u))
        P[key].scale = (s, s, s)
