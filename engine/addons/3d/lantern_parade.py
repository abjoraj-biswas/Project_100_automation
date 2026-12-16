"""Paper lanterns (3D stage prop "lantern_parade"). Spec: {"name": "lantern_parade", "item": "parade", "dx": 0.0, "dy": 0.12, "z": 1.0, "count": 5, "drift": 0.015, "size": 1.0, "tag": "a"}
item: parade (a row of "count" tiny fireflies, each carrying a glowing coloured paper lantern, drifting slowly left, "spacing" m apart) | lantern (one big paper lantern, "lit": false = not glowing yet, "at": seconds it pops in) | lemon (a lemon resting). Centre at host + (dx, dy) m, height z m."""
import math

KIND = "prop"
NO_SHADOW = True

COLS = ((255, 170, 190), (255, 214, 100), (170, 220, 255), (190, 240, 170), (220, 180, 255))


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    item = spec.get("item", "parade")
    tag = str(spec.get("tag", item))
    n = "Prop_Lp" + tag
    x0, y0, z0 = hx + spec.get("dx", 0.0), hy + spec.get("dy", 0.12), spec.get("z", 1.0)
    ink = C.mat("Prop_LpInk", (60, 45, 70), 0.5, 0.1)
    rim = C.mat("Prop_LpRim", (150, 90, 170), 0.6, 0.1, emit=0.15)
    P = {"_x0": x0, "_y0": y0, "_z0": z0}
    root = P["root"] = C.empty(n + "Root", col, (x0, y0, z0))

    def lantern(key, r, mat, parent):
        P[key + "ball"] = C.ellipsoid(n + key + "Ball", col, (r, r * 0.85, r * 1.05), mat, (0, 0, 0), seg=28, rings=16, outline=0.004, parent=parent)
        for k, z in enumerate((r * 1.05, -r * 1.05)):
            P[f"{key}rim{k}"] = C.cylinder(f"{n}{key}Rim{k}", col, r * 0.45, r * 0.22, rim, (0, 0, z), outline=0.003, parent=parent)

    if item == "lemon":
        lemon = C.mat("Prop_LpLemon", (255, 226, 60), 0.5, 0.2, emit=0.2)
        leaf = C.mat("Prop_LpLeaf", (110, 190, 100), 0.6, 0.1, emit=0.15)
        P["lemon"] = C.ellipsoid(n + "Lemon", col, (0.11, 0.08, 0.08), lemon, (0, 0, 0), seg=28, rings=16, outline=0.005, parent=root)
        for s in (-1, 1):
            P[f"tip{s}"] = C.ellipsoid(f"{n}Tip{s}", col, (0.025, 0.022, 0.022), lemon, (s * 0.11, 0, 0), outline=0.003, parent=root)
        P["leaf"] = C.ellipsoid(n + "Leaf", col, (0.045, 0.012, 0.022), leaf, (0.04, -0.02, 0.085), (0, ctx["D"](-25), 0), outline=0.003, parent=root)
    elif item == "lantern":
        lit = spec.get("lit", True)
        mat = C.mat("Prop_LpBig" + ("Lit" if lit else "Dim"), (255, 214, 90) if lit else (230, 208, 150), 0.7, 0.05, emit=0.8 if lit else 0.12)
        lantern("big", 0.12, mat, root)
        P["loop"] = C.torus(n + "Loop", col, 0.035, 0.006, rim, (0, 0, 0.17), (ctx["D"](90), 0, 0), parent=root)
    else:
        body = C.mat("Prop_LpFly", (150, 130, 200), 0.6, 0.1, emit=0.3)
        wing = C.mat("Prop_LpWing", (214, 236, 255), 0.4, 0.2, emit=0.4)
        glow = C.mat("Prop_LpTail", (255, 232, 110), 0.5, 0.1, emit=1.3)
        for i in range(int(spec.get("count", 5))):
            g = P[f"g{i}"] = C.empty(f"{n}Group{i}", col, (0, 0, 0), parent=root)
            c = COLS[i % len(COLS)]
            mat = C.mat(f"Prop_LpCol{i % len(COLS)}", c, 0.7, 0.05, emit=0.6)
            lantern(f"l{i}", 0.055, mat, g)
            P[f"str{i}"] = C.limb(f"{n}Str{i}", col, (0, 0, 0.06), (0.04, 0, 0.125), 0.003, ink, parent=g)
            P[f"fly{i}"] = C.ellipsoid(f"{n}Fly{i}", col, (0.028, 0.025, 0.028), body, (0.045, 0, 0.145), outline=0.003, parent=g)
            P[f"tail{i}"] = C.ellipsoid(f"{n}Glow{i}", col, (0.022, 0.02, 0.022), glow, (0.078, 0, 0.138), parent=g)
            for s in (-1, 1):
                P[f"wing{i}{s}"] = C.ellipsoid(f"{n}Wing{i}{s}", col, (0.016, 0.004, 0.028), wing, (0.045 + s * 0.022, 0.02, 0.178), (0, ctx["D"](s * 30), 0), parent=g)
            P[f"eye{i}"] = C.ellipsoid(f"{n}Eye{i}", col, (0.006, 0.004, 0.008), ink, (0.032, -0.025, 0.15), parent=g)
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]
    item = spec.get("item", "parade")
    size = spec.get("size", 1.0)
    x, y, z = P["_x0"], P["_y0"], P["_z0"]
    if item == "parade":
        x -= spec.get("drift", 0.015) * t
        count = int(spec.get("count", 5))
        gap = spec.get("spacing", 0.27)
        for i in range(count):
            P[f"g{i}"].location = ((i - (count - 1) / 2) * gap, 0, 0.045 * math.sin(t * 1.1 + i * 1.3))
            P[f"g{i}"].rotation_euler = (0, D(5 * math.sin(t * 0.9 + i)), 0)
    elif item == "lantern":
        k = max(0.0, min(1.0, (t - spec.get("at", -1.0)) / 0.8))
        size *= k * k * (3 - 2 * k)
        z += 0.012 * math.sin(t * 1.2)
        P["root"].rotation_euler = (0, D(4 * math.sin(t * 0.8)), 0)
    P["root"].location = (x, y, z)
    P["root"].scale = (size, size, size)
