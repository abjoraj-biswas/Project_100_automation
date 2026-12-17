"""Week calendar with day names (3D stage prop "week_calendar").
Spec: {"name": "week_calendar", "item": "calendar", "rows": ["MONDAY", "TUESDAY", "?", "THURSDAY"],
       "fill": "WEDNESDAY", "fill_at": 1.2, "dx": 0.52, "dy": -0.1, "z": 0.55, "size": 1.0}
item: calendar (white wall calendar with a red top and two rings, one row per day; "?" is an empty gap; with
"fill" + "fill_at" a yellow day paper flies into the gap) | paper (one loose yellow day paper showing "rows").
"mark": a day name whose row is yellow from the start.
"tint": "yellow" = a yellow calendar sheet (red top and rings kept); its marked row is orange."""
import math

KIND = "prop"
NO_SHADOW = False

ROW_H, W = 0.115, 0.54


def build(ctx, spec):
    C, col, bpy = ctx["C"], ctx["coll"], ctx["bpy"]
    D = ctx["D"]
    hx, hy = ctx["host_xy"]
    x0 = hx + spec.get("dx", 0.52)
    y0 = hy + spec.get("dy", -0.1)
    z0 = spec.get("z", 0.55)
    tag = spec.get("tag", "a") + spec.get("item", "calendar")
    ink = C.mat("Prop_CalInk", (35, 35, 75), 0.6, 0.05)
    white = C.mat("Prop_CalWhite", (255, 253, 244), 0.7, 0.05)
    yellow = C.mat("Prop_CalYellow", (255, 222, 90), 0.7, 0.05)
    red = C.mat("Prop_CalRed", (232, 92, 92), 0.6, 0.1)
    blue = C.mat("Prop_CalBlue", (40, 140, 230), 0.6, 0.05)
    P = {}
    n = [0]

    def nm():
        n[0] += 1
        return f"Prop_Cal{tag}{n[0]}"

    def text(body, mat, loc, size, parent):
        cu = bpy.data.curves.new(nm(), "FONT")
        cu.body = body
        cu.align_x, cu.align_y = "CENTER", "CENTER"
        cu.size = size
        cu.offset = size * 0.022          # bolder letters
        cu.materials.append(mat)
        ob = bpy.data.objects.new(nm(), cu)
        col.objects.link(ob)
        ob.parent = parent
        ob.location = loc
        ob.rotation_euler = (D(90), 0, 0)
        return ob

    def box(size, mat, loc, parent, outline=0.004):
        return C.box(nm(), col, size, mat, loc, (0, 0, 0), bevel=0.008, outline=outline, parent=parent)

    rows = spec.get("rows", ["?"])
    paper = spec.get("item", "calendar") == "paper"
    root = P["root"] = C.empty(nm(), col, (x0, y0, z0))
    h = ROW_H * len(rows)
    top = h / 2
    if paper:
        P["sheet"] = box((W, 0.03, h + 0.07), yellow, (0, 0, 0), root)
    else:
        sheet = yellow if spec.get("tint") == "yellow" else white
        P["sheet"] = box((W + 0.05, 0.03, h + 0.06), sheet, (0, 0, 0), root)
        P["head"] = box((W + 0.05, 0.036, 0.085), red, (0, -0.002, top + 0.07), root)
        for s in (-1, 1):
            P[f"ring{s}"] = box((0.026, 0.05, 0.07), ink, (s * 0.15, -0.005, top + 0.125), root, 0.0)
    fill = spec.get("fill")
    for i, word in enumerate(rows):
        z = top - ROW_H * (i + 0.5)
        if not paper:
            gap = word == "?"
            marked = C.mat("Prop_CalOrange", (255, 165, 60), 0.7, 0.05) if spec.get("tint") == "yellow" else yellow
            mat = marked if word == spec.get("mark") else (blue if gap else white)
            P[f"row{i}"] = box((W, 0.012, ROW_H - 0.014), mat, (0, -0.018, z), root)
        if word == "?" and not paper:
            P["q"] = text("?", white, (0, -0.028, z), 0.1, root)
            if fill:
                slip = P["slip"] = C.empty(nm(), col, (0, -0.04, z), parent=root)
                P["slipbox"] = box((W, 0.014, ROW_H - 0.01), yellow, (0, 0, 0), slip)
                P["sliptext"] = text(fill, ink, (0, -0.01, 0), 0.072, slip)
                P["_gap_z"] = z
        else:
            P[f"txt{i}"] = text(word, ink, (0, -0.03, z), 0.072, root)
    P["_pos"] = (x0, y0, z0)
    return P


def animate(P, t, ctx, spec):
    x0, y0, z0 = P["_pos"]
    s = spec.get("size", 1.0)
    bob = 0.008 * math.sin(t * 2.2)
    P["root"].location = (x0, y0, z0 + bob)
    P["root"].scale = (s, s, s)
    if "slip" in P:
        t0 = spec.get("fill_at", 1.2)
        k = min(1.0, max(0.0, (t - t0) / 0.8))
        e = k * k * (3 - 2 * k)
        P["slip"].location = (-0.45 * (1 - e), -0.04 - 0.1 * (1 - e), P["_gap_z"] - 0.2 * (1 - e))
        v = 1.0 if t >= t0 else 0.001
        P["slip"].scale = (v, v, v)
        hide = 0.001 if k >= 1.0 else 1.0
        P["q"].scale = (hide, hide, hide)
