"""Story things the narration names, built big and readable (3D stage prop "story_item"). One add-on, many items:
Spec: {"name": "story_item", "item": "cookie_jar", "dx": -0.45, "dy": -0.1, "place": "table", "shape": "square",
       "picture": "frog", "contents": "crumbs", "keys": [[0, 0], [1.5, 1]], "at": 0.0, "size": 1.0, "tag": "a"}
item: cookie_jar (blue jar with a cookie on the front and a lid; contents cookies | crumbs | empty, seen when open) |
      note (a paper note with a drawing = picture) | book (a big open picture book; picture on the right page) |
      key (a big golden key; shape = its head: star | square | heart | circle) |
      cake (birthday cake; shape round | square; topper candles | star | heart | square | none via "topper") |
      gift_box (wrapped present with a bow; opens) | box (a plain box; shape square | round; opens; contents) |
      window (a window with sky behind; shape square | round | triangle; on the wall behind the host) |
      tiles (a 3x3 panel of tiles; shape square | triangle | circle) | tray (a tray with 4 cookies; shape square | round)
place: table (on a little table beside the host, the default) | floor | wall (behind the host, high: window, tiles) |
       hand (held in the host's right paw: key, note) | paws (held in front with both paws: book, tray)
keys: [[time_s, open]] for things with a lid (cookie_jar, gift_box, box) or a cover (book): 1 = open (0.5 s ease).
contents (box, gift_box, cookie_jar): cake | key | gift | cookies | crumbs | toys | none (rises out when it opens).
picture (note, book): frog | star | square | circle | heart | triangle | cake | key | book | paw | none.
hollow: true = a square box with real walls, tipped to the camera, so an opened box shows its empty inside.
at: pops in at that second (0 = there from the start). Everything faces the camera."""
import math

KIND = "prop"
NO_SHADOW = False

COL = {"gold": (255, 205, 70), "jar": (150, 200, 245), "paper": (255, 250, 236), "wood": (214, 168, 118),
       "pink": (255, 150, 188), "cream": (255, 244, 220), "mint": (150, 220, 190), "lilac": (190, 160, 235),
       "sky": (150, 210, 255), "white": (255, 255, 255), "red": (240, 90, 100), "cookie": (214, 150, 86),
       "chip": (110, 70, 50), "green": (110, 200, 110), "ink": (60, 50, 70), "tile": (120, 190, 240),
       "blue": (90, 150, 235), "orange": (255, 170, 90)}


def _m(C, name, key_or_rgb, rough=0.6, emit=0.0):
    rgb = COL.get(key_or_rgb, key_or_rgb) if isinstance(key_or_rgb, str) else key_or_rgb
    return C.mat(f"Prop_SI_{name}", rgb, rough, 0.15, emit=emit)


def _flat(C, S, D, col, tag, shape, r, depth, m, loc, parent, outline=0.003):
    """A flat shape facing the camera (-Y), centred at loc in the parent's space."""
    x, y, z = loc
    if shape == "square":
        return [C.box(f"Prop_SI_Sq{tag}", col, (2 * r * 0.88, depth, 2 * r * 0.88), m, loc, bevel=0.004, outline=outline, parent=parent)]
    if shape in ("circle", "round"):
        return [C.cylinder(f"Prop_SI_Ci{tag}", col, r, depth, m, loc, rot=(D(90), 0, 0), seg=28, outline=outline, parent=parent)]
    if shape == "star":
        return [S.star(f"Prop_SI_St{tag}", col, r * 1.1, depth, m, inner=0.5, loc=loc, outline=outline, parent=parent)]
    if shape == "triangle":
        pts = [(-r, -r * 0.8), (r, -r * 0.8), (0, r * 0.95)]
        o = S.prism(f"Prop_SI_Tr{tag}", col, pts, depth, m, loc=loc, outline=outline, parent=parent)
        return [o]
    if shape == "heart":
        a = C.ellipsoid(f"Prop_SI_HeL{tag}", col, (r * 0.52, depth / 2, r * 0.5), m, (x - r * 0.4, y, z + r * 0.25), outline=outline, parent=parent)
        b = C.ellipsoid(f"Prop_SI_HeR{tag}", col, (r * 0.52, depth / 2, r * 0.5), m, (x + r * 0.4, y, z + r * 0.25), outline=outline, parent=parent)
        pts = [(-r * 0.88, r * 0.15), (r * 0.88, r * 0.15), (0, -r * 0.95)]
        c = S.prism(f"Prop_SI_HeB{tag}", col, pts, depth, m, loc=loc, outline=outline, parent=parent)
        return [a, b, c]
    return []


def _picture(C, S, D, col, tag, pic, r, loc, parent):
    """A picture on paper (note, book page): flat shapes just in front of loc."""
    x, y, z = loc
    if pic in ("square", "circle", "star", "triangle", "heart"):
        rgb = {"square": "blue", "circle": "red", "star": "gold", "triangle": "green", "heart": "pink"}[pic]
        return _flat(C, S, D, col, f"P{tag}", pic, r, 0.008, _m(C, f"Pic{pic}", rgb, 0.5), loc, parent, 0.002)
    if pic == "five":   # a big written 5 (number lessons)
        import bpy
        cu = bpy.data.curves.new(f"Prop_SI_Five{tag}", "FONT")
        cu.body = "5"; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.size = r * 2.3
        cu.extrude = 0.004; cu.bevel_depth = r * 0.06
        ob = bpy.data.objects.new(f"Prop_SI_Five{tag}", cu)
        col.objects.link(ob)
        cu.materials.append(_m(C, "PicFive", (30, 110, 220), 0.5))
        ob.parent = parent; ob.location = (x, y - 0.004, z); ob.rotation_euler = (D(90), 0, 0)
        return [ob]
    if pic == "frog":
        g = _m(C, "PicFrog", "green", 0.5); w = _m(C, "PicWhite", "white", 0.4); k = _m(C, "PicInk", "ink", 0.4)
        out = [C.ellipsoid(f"Prop_SI_FrogHead{tag}", col, (r * 0.95, 0.008, r * 0.62), g, (x, y, z - r * 0.1), outline=0.002, parent=parent)]
        for s in (-1, 1):
            out.append(C.ellipsoid(f"Prop_SI_FrogEye{tag}{s}", col, (r * 0.3, 0.01, r * 0.3), w, (x + s * r * 0.45, y - 0.004, z + r * 0.45), outline=0.002, parent=parent))
            out.append(C.ellipsoid(f"Prop_SI_FrogPup{tag}{s}", col, (r * 0.13, 0.01, r * 0.13), k, (x + s * r * 0.45, y - 0.01, z + r * 0.45), parent=parent))
        out.append(C.box(f"Prop_SI_FrogMouth{tag}", col, (r * 0.9, 0.01, r * 0.07), k, (x, y - 0.008, z - r * 0.3), parent=parent))
        return out
    if pic == "up":   # one big arrow pointing up
        am = _m(C, "PicUp", (40, 120, 235), 0.4)
        pts = [(-r * 0.32, -r), (r * 0.32, -r), (r * 0.32, 0.0), (r * 0.85, 0.0), (0.0, r), (-r * 0.85, 0.0), (-r * 0.32, 0.0)]
        return [S.prism(f"Prop_SI_PicUp{tag}", col, pts, 0.01, am, loc=(x, y - 0.004, z), outline=0.004, parent=parent)]
    if pic == "pencil":   # an empty sheet with a pencil lying across it: drawing paper, nothing drawn yet
        def bar(nm, along, length, m_):
            c, s_ = math.cos(D(35)), math.sin(D(35))
            return C.box(f"Prop_SI_Pencil{nm}{tag}", col, (length, 0.01, r * 0.34), m_, (x + along * c, y - 0.004, z + along * s_),
                         rot=(0, D(-35), 0), outline=0.002, parent=parent)
        return [bar("Body", 0.0, r * 1.5, _m(C, "PencilBody", "gold", 0.4)),
                bar("Rubber", -r * 0.9, r * 0.3, _m(C, "PencilRubber", "pink", 0.5)),
                bar("Wood", r * 0.9, r * 0.3, _m(C, "PencilWood", "wood", 0.6)),
                bar("Tip", r * 1.13, r * 0.16, _m(C, "PicInk", "ink", 0.4))]
    if pic == "paw":
        b =_m(C, "PicPaw", "chip", 0.5)
        out = [C.ellipsoid(f"Prop_SI_PawPad{tag}", col, (r * 0.45, 0.008, r * 0.38), b, (x, y, z - r * 0.25), parent=parent)]
        for i, a in enumerate((-50, -17, 17, 50)):
            out.append(C.ellipsoid(f"Prop_SI_PawToe{tag}{i}", col, (r * 0.17, 0.008, r * 0.2), b,
                                   (x + r * 0.62 * math.sin(D(a)), y, z + r * 0.35 * math.cos(D(a)) + r * 0.05), parent=parent))
        return out
    if pic == "cake":
        # a clear birthday cake: plate, brown sponge, pink top layer with cream drips, three tall candles with flames
        sp = _m(C, "PicSponge", "cookie", 0.6); p = _m(C, "PicCake", (240, 80, 140), 0.5); c = _m(C, "PicCream", "white", 0.5)
        f = _m(C, "PicFlame", "orange", 0.4, emit=0.4); cn = _m(C, "PicCandle", "blue", 0.5)
        out = [C.box(f"Prop_SI_PicPlate{tag}", col, (r * 1.9, 0.008, r * 0.14), cn, (x, y, z - r * 0.82), outline=0.002, parent=parent),
               C.box(f"Prop_SI_PicCake{tag}", col, (r * 1.6, 0.008, r * 0.55), sp, (x, y - 0.001, z - r * 0.48), outline=0.002, parent=parent),
               C.box(f"Prop_SI_PicIcing{tag}", col, (r * 1.6, 0.01, r * 0.4), p, (x, y - 0.002, z - r * 0.02), outline=0.002, parent=parent)]
        for i in range(4):
            out.append(C.ellipsoid(f"Prop_SI_PicDrip{tag}{i}", col, (r * 0.16, 0.006, r * 0.14), c,
                                   (x + (i - 1.5) * r * 0.4, y - 0.008, z + r * 0.16), parent=parent))
        for i in (-1, 0, 1):
            out.append(C.box(f"Prop_SI_PicWick{tag}{i}", col, (r * 0.14, 0.008, r * 0.45), cn, (x + i * r * 0.48, y - 0.003, z + r * 0.45), outline=0.0015, parent=parent))
            out.append(C.ellipsoid(f"Prop_SI_PicFlame{tag}{i}", col, (r * 0.13, 0.008, r * 0.2), f, (x + i * r * 0.48, y - 0.004, z + r * 0.85), outline=0.0015, parent=parent))
        return out
    if pic == "key":
        # ring head, thick shaft and two teeth, centred on the card: a key, never a pin or lollipop
        gm = _m(C, "PicKey", (225, 150, 20), 0.4)
        cx, cz = x + 0.035, z + r * 0.1
        out = [C.torus(f"Prop_SI_PicKeyHead{tag}", col, r * 0.42, r * 0.14, gm, (cx - r * 0.72, y, cz), rot=(D(90), 0, 0), outline=0.002, parent=parent),
               C.box(f"Prop_SI_PicKeyShaft{tag}", col, (r * 1.4, 0.008, r * 0.26), gm, (cx + r * 0.4, y, cz), outline=0.002, parent=parent)]
        for i, (tx, h) in enumerate(((0.62, 0.55), (0.98, 0.7))):
            out.append(C.box(f"Prop_SI_PicKeyTooth{i}{tag}", col, (r * 0.22, 0.008, r * h), gm,
                             (cx + r * tx, y, cz - r * h / 2), outline=0.002, parent=parent))
        return out
    if pic == "book":
        # an open book: red cover behind two white pages in a shallow V, a spine line, text lines on the pages
        bm, pm, im = _m(C, "PicBook", "red", 0.5), _m(C, "PicPage", (252, 250, 244), 0.8), _m(C, "PicInk", "ink", 0.5)
        out = [C.box(f"Prop_SI_PicBookCover{tag}", col, (r * 1.75, 0.006, r * 1.05), bm, (x, y + 0.002, z - r * 0.04), bevel=0.002, parent=parent)]
        for k, sx in enumerate((-1, 1)):
            out.append(C.box(f"Prop_SI_PicBookPage{tag}{k}", col, (r * 0.8, 0.006, r * 0.88), pm, (x + sx * r * 0.42, y - 0.002, z),
                             rot=(0, D(-sx * 6), 0), parent=parent))
            for j in range(3):
                out.append(C.box(f"Prop_SI_PicBookLine{tag}{k}{j}", col, (r * 0.55, 0.004, r * 0.07), im,
                                 (x + sx * r * 0.42, y - 0.006, z + r * (0.22 - 0.22 * j)), parent=parent))
        out.append(C.box(f"Prop_SI_PicBookSpine{tag}", col, (r * 0.05, 0.004, r * 0.92), bm, (x, y - 0.006, z), parent=parent))
        return out
    return []


def _table(C, col, tag, root):
    wood = _m(C, "Table", "wood", 0.7)
    return [C.box(f"Prop_SI_TableTop{tag}", col, (0.34, 0.26, 0.03), wood, (0, 0.02, 0.305), bevel=0.01, outline=0.004, parent=root),
            C.cylinder(f"Prop_SI_TableLeg{tag}", col, 0.03, 0.29, wood, (0, 0.02, 0.145), outline=0.003, parent=root),
            C.cylinder(f"Prop_SI_TableFoot{tag}", col, 0.1, 0.02, wood, (0, 0.02, 0.01), outline=0.003, parent=root)]


def _contents(C, S, D, col, tag, what, parent, P):
    """Things that rise out of an opened box: built at the box's centre, hidden (scale 0) until it opens."""
    piv = P["inside"] = C.empty(f"Prop_SI_Inside{tag}", col, (0, 0, 0.05), parent=parent)
    if what == "cake":
        p = _m(C, "InCake", "pink", 0.6); c = _m(C, "InCream", "cream", 0.6); f = _m(C, "InFlame", "gold", 0.4, emit=0.9)
        P["in_a"] = C.cylinder(f"Prop_SI_InCake{tag}", col, 0.09, 0.08, p, (0, 0, 0.04), seg=28, outline=0.003, parent=piv)
        P["in_b"] = C.cylinder(f"Prop_SI_InIcing{tag}", col, 0.093, 0.025, c, (0, 0, 0.09), seg=28, outline=0.003, parent=piv)
        P["in_c"] = C.cylinder(f"Prop_SI_InCandle{tag}", col, 0.008, 0.05, _m(C, "InCandle", "blue", 0.5), (0, 0, 0.125), parent=piv)
        P["in_d"] = C.ellipsoid(f"Prop_SI_InFlame{tag}", col, (0.012, 0.012, 0.02), f, (0, 0, 0.165), parent=piv)
    elif what == "key":
        gm = _m(C, "InKey", "gold", 0.35, emit=0.3)
        # a big, clearly key-shaped key (shaft + two teeth + head), so it never reads as a wand
        P["in_a"] = C.box(f"Prop_SI_InKeyShaft{tag}", col, (0.026, 0.016, 0.2), gm, (0, 0, 0.1), outline=0.003, parent=piv)
        P["in_t1"] = C.box(f"Prop_SI_InKeyTooth1{tag}", col, (0.045, 0.016, 0.022), gm, (0.03, 0, 0.02), outline=0.002, parent=piv)
        P["in_t2"] = C.box(f"Prop_SI_InKeyTooth2{tag}", col, (0.03, 0.016, 0.02), gm, (0.024, 0, 0.06), outline=0.002, parent=piv)
        P["in_b"] = S.star(f"Prop_SI_InKeyHead{tag}", col, 0.075, 0.02, gm, inner=0.5, loc=(0, 0, 0.255), outline=0.003, parent=piv)
    elif what == "gift":
        P["in_a"] = C.box(f"Prop_SI_InGift{tag}", col, (0.12, 0.12, 0.12), _m(C, "InGift", "mint", 0.5), (0, 0, 0.06), bevel=0.006, outline=0.003, parent=piv)
        P["in_b"] = C.box(f"Prop_SI_InRibbon{tag}", col, (0.03, 0.125, 0.125), _m(C, "InRib", "red", 0.5), (0, 0, 0.06), parent=piv)
    elif what in ("cookies", "crumbs"):
        ck, chip = _m(C, "InCookie", "cookie", 0.7), _m(C, "InChip", "chip", 0.7)
        if what == "cookies":
            jar = P.get("_item") == "cookie_jar"   # big round chip cookies, resting in the jar's mouth (not floating)
            r = 0.052 if jar else 0.035
            spots = (((-0.045, 0.0), (0.045, 0.005), (0.0, 0.04)) if jar else ((-0.03, 0.06), (0.03, 0.065), (0.0, 0.085)))
            for i, (x, z) in enumerate(spots):
                y = -0.014 * i
                P[f"in_c{i}"] = C.cylinder(f"Prop_SI_InCookie{tag}{i}", col, r, 0.012, ck, (x, y, z), rot=(D(90), 0, 0), seg=28, outline=0.003, parent=piv)
                for j, (a, b) in enumerate(((-0.4, 0.3), (0.35, 0.4), (0.05, -0.1), (-0.25, -0.45), (0.45, -0.3))):
                    P[f"in_h{i}{j}"] = C.ellipsoid(f"Prop_SI_InCookieChip{tag}{i}{j}", col, (r * 0.14, 0.004, r * 0.14), chip,
                                                   (x + a * r, y - 0.008, z + b * r), parent=piv)
        else:
            for i in range(7):
                P[f"in_c{i}"] = C.ellipsoid(f"Prop_SI_InCrumb{tag}{i}", col, (0.009, 0.009, 0.007), ck if i % 2 else chip,
                                            (-0.045 + 0.015 * i, -0.01 * (i % 3), 0.02 + 0.004 * (i % 2)), parent=piv)
    elif what == "toys":
        P["in_a"] = C.ellipsoid(f"Prop_SI_InBall{tag}", col, (0.05, 0.05, 0.05), _m(C, "InBall", "red", 0.4), (-0.03, 0, 0.05), outline=0.003, parent=piv)
        P["in_b"] = C.box(f"Prop_SI_InBlock{tag}", col, (0.06, 0.06, 0.06), _m(C, "InBlock", "blue", 0.5), (0.05, 0, 0.04), bevel=0.005, outline=0.003, parent=piv)
        # "a box of toys" reads as MANY toys: four, in different colours and shapes, all poking above the rim
        P["in_c"] = C.ellipsoid(f"Prop_SI_InBall2{tag}", col, (0.035, 0.035, 0.035), _m(C, "InBall2", "gold", 0.4), (0.09, -0.03, 0.085), outline=0.003, parent=piv)
        P["in_d"] = C.box(f"Prop_SI_InBlock2{tag}", col, (0.05, 0.05, 0.05), _m(C, "InBlock2", "green", 0.5), (-0.08, -0.02, 0.09), rot=(0, D(25), D(20)), bevel=0.005, outline=0.003, parent=piv)
    return piv


def build(ctx, spec):
    C, S, D, col = ctx["C"], ctx["S"], ctx["D"], ctx["coll"]
    item = spec.get("item", "note")
    tag = str(spec.get("tag", "a")) + item
    place = spec.get("place") or {"window": "wall", "tiles": "wall", "gift_box": "floor", "box": "floor"}.get(item, "table")
    shape = spec.get("shape") or {"key": "star", "window": "square", "tiles": "square", "tray": "square",
                                  "box": "square", "cake": "round"}.get(item, "square")
    hx, hy = ctx["host_xy"]
    dx = spec.get("dx", 0.0 if place in ("wall", "hand", "paws") else -0.45)
    dy = spec.get("dy", 0.55 if place == "wall" else -0.1)
    if place in ("table", "floor") and "reach" in (ctx.get("host_actions") or []):
        dy = max(float(dy), 0.08)     # reached for: a little behind the host's paw, so the stretched paw is in front of it
    P = {"_place": place, "_item": item}
    root = P["root"] = C.empty(f"Prop_SI_Root{tag}", col, (hx + dx, hy + dy, 0))
    body = P["body"] = C.empty(f"Prop_SI_Body{tag}", col, (0, 0, 0), parent=root)   # item on top of its base
    base_z = {"table": 0.32, "floor": 0.0, "wall": spec.get("z", 0.62), "hand": 0.0, "paws": 0.0}[place]
    if place == "table":
        for i, o in enumerate(_table(C, col, tag, root)):
            P[f"table{i}"] = o
    body.location = (0, 0, base_z)
    P["_base_z"] = base_z
    pic = spec.get("picture", "paw" if item == "note" else "frog")

    if item == "cookie_jar":
        jar, lid = _m(C, "Jar", spec.get("color", "jar"), 0.35), _m(C, "JarLid", "lilac", 0.5)
        P["jar"] = C.cylinder(f"Prop_SI_Jar{tag}", col, 0.085, 0.17, jar, (0, 0, 0.085), seg=28, outline=0.004, parent=body)
        P["rim"] = C.cylinder(f"Prop_SI_JarRim{tag}", col, 0.07, 0.02, jar, (0, 0, 0.175), seg=28, outline=0.003, parent=body)
        ck, chip = _m(C, "Cookie", "cookie", 0.7), _m(C, "Chip", "chip", 0.7)
        P["face"] = C.cylinder(f"Prop_SI_JarCookie{tag}", col, 0.045, 0.01, ck, (0, -0.085, 0.085), rot=(D(90), 0, 0), seg=24, outline=0.002, parent=body)
        for i, (a, b) in enumerate(((-0.015, 0.1), (0.018, 0.09), (0.0, 0.07), (-0.02, 0.07), (0.02, 0.065))):
            P[f"chip{i}"] = C.ellipsoid(f"Prop_SI_JarChip{tag}{i}", col, (0.007, 0.004, 0.007), chip, (a, -0.092, b), parent=body)
        hinge = P["lid"] = C.empty(f"Prop_SI_JarLidPivot{tag}", col, (0.0, 0.07, 0.185), parent=body)
        P["lidtop"] = C.cylinder(f"Prop_SI_JarLid{tag}", col, 0.08, 0.025, lid, (0, -0.07, 0.0), seg=28, outline=0.003, parent=hinge)
        P["knob"] = C.ellipsoid(f"Prop_SI_JarKnob{tag}", col, (0.02, 0.02, 0.018), lid, (0, -0.07, 0.025), outline=0.002, parent=hinge)
        what = spec.get("contents", "cookies")
        if what == "crumbs":   # broken cookie pieces heaped in front of the jar: seen from the camera
            ckm, chm = _m(C, "Crumb", (232, 172, 98), 0.8), _m(C, "CrumbChip", "chip", 0.7)
            # a big broken half cookie with a jagged edge, leaning against the jar
            half = [(-0.06, 0.0), (0.045, 0.0), (0.02, 0.022), (0.05, 0.038), (0.012, 0.052), (0.03, 0.078),
                    (-0.012, 0.085), (-0.045, 0.07), (-0.066, 0.038)]
            P["half"] = S.prism(f"Prop_SI_HalfCookie{tag}", col, half, 0.018, ckm, loc=(-0.07, -0.105, 0.0), outline=0.003, parent=body)
            for i, (a, b) in enumerate(((-0.11, 0.035), (-0.08, 0.06), (-0.075, 0.022))):
                P[f"hchip{i}"] = C.ellipsoid(f"Prop_SI_HalfChip{tag}{i}", col, (0.008, 0.004, 0.008), chm, (a, -0.117, b), parent=body)
            # many small jagged bits of different sizes, in an uneven heap (never a neat row of balls)
            bits = ((-0.005, 0.0, 1.0), (0.024, 0.0, 1.35), (0.06, 0.0, 0.8), (0.09, 0.0, 1.15), (0.038, 0.022, 0.9),
                    (0.072, 0.02, 0.6), (0.012, 0.02, 0.55), (0.118, 0.0, 0.55), (-0.13, 0.0, 0.6), (0.05, 0.038, 0.55))
            shard = [(-0.022, 0.0), (0.018, 0.0), (0.024, 0.014), (0.004, 0.012), (0.006, 0.03), (-0.016, 0.022)]
            for i, (x, z, k) in enumerate(bits):
                flip = -1 if i % 2 else 1
                pts = [(x_ * k * flip, z_ * k) for x_, z_ in shard]
                if flip < 0:
                    pts.reverse()
                P[f"crumb{i}"] = S.prism(f"Prop_SI_Crumb{tag}{i}", col, pts, 0.016, chm if i in (4, 8) else ckm,
                                         loc=(x, -0.11 - 0.004 * (i % 3), z), outline=0.002, parent=body)
            what = "none"
        _contents(C, S, D, col, tag, what, body, P); P["inside"].location = (0, 0, 0.16)
    elif item == "note":
        paper = _m(C, "Paper", "paper", 0.8)
        card = P["card"] = C.empty(f"Prop_SI_NoteCard{tag}", col, (0, 0, 0.12 if place != "hand" else 0.0), parent=body)
        P["paper"] = C.box(f"Prop_SI_Note{tag}", col, (0.24, 0.008, 0.18), paper, (0, 0, 0), bevel=0.003, outline=0.003, parent=card)
        plain = spec.get("lines") is False   # drawing only, centred and large: no fold or "writing" (reads as furniture)
        if pic not in ("five", "cake", "up") and not plain:
            P["fold"] = C.box(f"Prop_SI_NoteFold{tag}", col, (0.24, 0.004, 0.006), _m(C, "Fold", (225, 215, 195), 0.8), (0, -0.006, 0.0), parent=card)
        # the picture is the point of a note: big and centred-left, the "writing" just two short lines
        for i, o in enumerate(_picture(C, S, D, col, f"N{tag}", pic, 0.085 if pic == "cake" or plain else 0.075, (0.0 if pic in ("five", "cake", "up") or plain else -0.035, -0.008, 0.0), card)):
            P[f"pic{i}"] = o
        for i in range(0 if pic in ("key", "five", "cake", "up") or plain else 2):   # a key drawing fills the note: no "writing" dashes
            P[f"line{i}"] = C.box(f"Prop_SI_NoteLine{tag}{i}", col, (0.05 - 0.015 * i, 0.006, 0.008), _m(C, "Ink", "ink", 0.5),
                                  (0.08, -0.008, 0.025 - 0.045 * i), parent=card)
        if place == "hand":     # held up to the camera: a bigger card reads at phone size
            card.scale = (1.4, 1.4, 1.4)
        if place != "hand":   # leaning on a little stand so the camera sees it
            card.rotation_euler = (D(-12), 0, 0)
            P["stand"] = C.box(f"Prop_SI_NoteStand{tag}", col, (0.08, 0.06, 0.03), _m(C, "Stand", "wood", 0.7), (0, 0.03, 0.015), outline=0.003, parent=body)
    elif item == "book":
        cover, page = _m(C, "Cover", spec.get("color", "mint"), 0.6), _m(C, "Page", "paper", 0.85)
        bk = P["book"] = C.empty(f"Prop_SI_Book{tag}", col, (0, 0, 0.1 if place == "table" else 0.0), parent=body)
        bk.rotation_euler = (D(62 if place == "table" else 78), 0, 0)   # page side (+Z) tilted to the camera
        P["spine"] = C.cylinder(f"Prop_SI_BookSpine{tag}", col, 0.012, 0.22, cover, (0, 0, 0), rot=(D(90), 0, 0), outline=0.003, parent=bk)
        for s in (-1, 1):
            cv = P[f"cv{s}"] = C.empty(f"Prop_SI_BookHalf{tag}{s}", col, (0, 0, 0), parent=bk)
            P[f"cover{s}"] = C.box(f"Prop_SI_BookCover{tag}{s}", col, (0.17, 0.22, 0.012), cover, (s * 0.088, 0, 0), bevel=0.004, outline=0.003, parent=cv)
            P[f"page{s}"] = C.box(f"Prop_SI_BookPage{tag}{s}", col, (0.155, 0.205, 0.008), page, (s * 0.084, 0, 0.009), parent=cv)
        for s_, nm in ((1, "R"), (-1, "L")):   # pivots lying in each page: local -Y = page normal, +Z = page top
            P[f"pg{nm}"] = C.empty(f"Prop_SI_BookPg{tag}{nm}", col, (s_ * 0.085, 0.0, 0.016), parent=P[f"cv{s_}"])
            P[f"pg{nm}"].rotation_euler = (D(-90), 0, 0)
        for i, o in enumerate(_picture(C, S, D, col, f"B{tag}", pic, 0.078 if pic == "cake" else 0.068, (0.0, -0.002, 0.0), P["pgR"])):
            P[f"pic{i}"] = o
        for i in range(3):
            P[f"txt{i}"] = C.box(f"Prop_SI_BookTxt{tag}{i}", col, (0.1, 0.006, 0.008), _m(C, "Ink", "ink", 0.5),
                                 (0.0, -0.004, 0.05 - 0.04 * i), parent=P["pgL"])
    elif item == "key":
        gm = _m(C, "Key", "gold", 0.3, emit=0.15)
        k = P["key"] = C.empty(f"Prop_SI_Key{tag}", col, (0, 0, 0.12 if place != "hand" else 0.02), parent=body)
        P["shaft"] = C.box(f"Prop_SI_KeyShaft{tag}", col, (0.022, 0.016, 0.16), gm, (0, 0, 0), bevel=0.004, outline=0.003, parent=k)
        for i in range(2):
            P[f"tooth{i}"] = C.box(f"Prop_SI_KeyTooth{tag}{i}", col, (0.04, 0.014, 0.018), gm, (0.025, 0, -0.07 + 0.035 * i), outline=0.002, parent=k)
        for i, o in enumerate(_flat(C, S, D, col, f"K{tag}", shape, 0.06, 0.02, gm, (0, 0, 0.11), k)):   # the shaft runs into the head
            P[f"head{i}"] = o
        P["glint"] = C.ellipsoid(f"Prop_SI_KeyGlint{tag}", col, (0.015, 0.006, 0.015), _m(C, "Glint", "white", 0.2, emit=1.5),
                                 (0.03, -0.02, 0.16), parent=k)
        if place == "wall":
            P["hook"] = C.cylinder(f"Prop_SI_KeyHook{tag}", col, 0.01, 0.05, _m(C, "Hook", "wood", 0.6), (0, 0.01, 0.22), rot=(D(90), 0, 0), parent=body)
            P["board"] = C.box(f"Prop_SI_KeyBoard{tag}", col, (0.2, 0.02, 0.32), _m(C, "KeyBoard", "wood", 0.7), (0, 0.035, 0.13), bevel=0.008, outline=0.003, parent=body)
    elif item == "cake":
        p, c = _m(C, "Cake", spec.get("color", "pink"), 0.6), _m(C, "Icing", "cream", 0.6)
        if shape == "square":
            P["cake"] = C.box(f"Prop_SI_Cake{tag}", col, (0.22, 0.22, 0.1), p, (0, 0, 0.05), bevel=0.01, outline=0.004, parent=body)
            P["icing"] = C.box(f"Prop_SI_Icing{tag}", col, (0.225, 0.225, 0.03), c, (0, 0, 0.105), bevel=0.01, outline=0.003, parent=body)
        else:
            P["cake"] = C.cylinder(f"Prop_SI_Cake{tag}", col, 0.12, 0.1, p, (0, 0, 0.05), seg=32, outline=0.004, parent=body)
            P["icing"] = C.cylinder(f"Prop_SI_Icing{tag}", col, 0.125, 0.03, c, (0, 0, 0.105), seg=32, outline=0.003, parent=body)
        top = spec.get("topper", "candles")
        if top == "candles":
            fl = _m(C, "Flame", "gold", 0.4, emit=1.2)
            count = int(spec.get("candles", 3))
            for i, x in enumerate([(j - (count - 1) / 2) * (0.05 if count <= 3 else 0.042) for j in range(count)]):
                P[f"candle{i}"] = C.cylinder(f"Prop_SI_Candle{tag}{i}", col, 0.009, 0.06, _m(C, f"Candle{i}", ("blue", "mint", "lilac")[i % 3], 0.5),
                                             (x, 0, 0.15), outline=0.002, parent=body)
                P[f"flame{i}"] = C.ellipsoid(f"Prop_SI_Flame{tag}{i}", col, (0.011, 0.011, 0.02), fl, (x, 0, 0.195), parent=body)
        elif top in ("star", "heart", "square", "circle", "triangle"):
            for i, o in enumerate(_flat(C, S, D, col, f"T{tag}", top, 0.05, 0.02, _m(C, "Topper", "gold", 0.4, emit=0.3), (0, 0, 0.19), body)):
                P[f"top{i}"] = o
    elif item in ("gift_box", "box"):
        wall = _m(C, "Box", spec.get("color", "lilac" if item == "gift_box" else "orange"), 0.6)
        w, h = 0.24, 0.18
        if shape in ("round", "circle"):
            P["box"] = C.cylinder(f"Prop_SI_Box{tag}", col, w / 2, h, wall, (0, 0, h / 2), seg=32, outline=0.004, parent=body)
        elif spec.get("hollow"):   # open-topped: the camera sees an (empty) inside, not a solid block
            floor, shade = _m(C, "BoxFloor", (150, 90, 50), 0.9), _m(C, "BoxInner", (190, 115, 55), 0.9)
            P["box"] = C.box(f"Prop_SI_Box{tag}", col, (w, w, 0.02), floor, (0, 0, 0.01), outline=0.004, parent=body)
            for i, (sx, sy, x, y, m_) in enumerate(((w, 0.018, 0, -w / 2, wall), (w, 0.018, 0, w / 2, shade),
                                                    (0.018, w, -w / 2, 0, wall), (0.018, w, w / 2, 0, wall))):
                P[f"side{i}"] = C.box(f"Prop_SI_BoxSide{tag}{i}", col, (sx, sy, h * 0.75), m_, (x, y, h * 0.375), outline=0.004, parent=body)
            h = h * 0.75
            body.rotation_euler = (D(32), 0, 0)   # tipped towards the camera
            body.location = (0, 0, base_z + 0.07)
        else:
            P["box"] = C.box(f"Prop_SI_Box{tag}", col, (w, w, h), wall, (0, 0, h / 2), bevel=0.008, outline=0.004, parent=body)
        hinge = P["lid"] = C.empty(f"Prop_SI_BoxLidPivot{tag}", col, (0, w / 2, h), parent=body)
        if shape in ("round", "circle"):
            P["lidtop"] = C.cylinder(f"Prop_SI_BoxLid{tag}", col, w / 2 + 0.012, 0.035, wall, (0, -w / 2, 0.017), seg=32, outline=0.004, parent=hinge)
        else:
            P["lidtop"] = C.box(f"Prop_SI_BoxLid{tag}", col, (w + 0.02, w + 0.02, 0.035), wall, (0, -w / 2, 0.017), bevel=0.008, outline=0.004, parent=hinge)
        if item == "gift_box":
            rib = _m(C, "Ribbon", spec.get("ribbon", "red"), 0.45)
            P["rib1"] = C.box(f"Prop_SI_Rib1{tag}", col, (0.04, w + 0.006, h + 0.002), rib, (0, 0, h / 2), parent=body)
            P["rib2"] = C.box(f"Prop_SI_Rib2{tag}", col, (w + 0.006, 0.04, h + 0.002), rib, (0, 0, h / 2), parent=body)
            for s in (-1, 1):
                P[f"bow{s}"] = C.ellipsoid(f"Prop_SI_Bow{tag}{s}", col, (0.05, 0.025, 0.035), rib, (s * 0.04, -w / 2, 0.06), rot=(0, D(s * 25), 0), outline=0.003, parent=hinge)
        elif spec.get("emblem"):
            for i, o in enumerate(_flat(C, S, D, col, f"E{tag}", spec["emblem"], 0.045, 0.01, _m(C, "Emblem", "white", 0.5), (0, -w / 2 - 0.006, h / 2), body)):
                P[f"emb{i}"] = o
        _contents(C, S, D, col, tag, spec.get("contents", "none"), body, P)
    elif item == "window":
        frame, sky, cloud = _m(C, "WinFrame", "white", 0.5), _m(C, "WinSky", "sky", 0.4, emit=0.35), _m(C, "WinCloud", "white", 0.5, emit=0.2)
        r = 0.26
        if shape in ("round", "circle"):
            P["sky"] = C.cylinder(f"Prop_SI_WinSky{tag}", col, r, 0.02, sky, (0, 0, r), rot=(D(90), 0, 0), seg=40, parent=body)
            P["frame"] = C.torus(f"Prop_SI_WinFrame{tag}", col, r, 0.025, frame, (0, -0.012, r), rot=(D(90), 0, 0), outline=0.004, parent=body)
            P["barv"] = C.box(f"Prop_SI_WinBarV{tag}", col, (0.025, 0.02, 2 * r), frame, (0, -0.014, r), parent=body)
            P["barh"] = C.box(f"Prop_SI_WinBarH{tag}", col, (2 * r, 0.02, 0.025), frame, (0, -0.014, r), parent=body)
        elif shape == "triangle":
            P["sky"] = S.prism(f"Prop_SI_WinSky{tag}", col, [(-r, 0), (r, 0), (0, 1.6 * r)], 0.02, sky, loc=(0, 0, 0.0), outline=0.006, parent=body)
        else:
            P["sky"] = C.box(f"Prop_SI_WinSky{tag}", col, (2 * r, 0.02, 2 * r), sky, (0, 0, r), parent=body)
            for i, (sx, sz, x, z) in enumerate(((2 * r + 0.06, 0.05, 0, 0), (2 * r + 0.06, 0.05, 0, 2 * r), (0.05, 2 * r, -r, r),
                                                (0.05, 2 * r, r, r), (0.03, 2 * r, 0, r), (2 * r, 0.03, 0, r))):
                P[f"fr{i}"] = C.box(f"Prop_SI_WinFr{tag}{i}", col, (sx, 0.04, sz), frame, (x, -0.015, z), outline=0.004, parent=body)
        P["cloud"] = C.ellipsoid(f"Prop_SI_WinCloud{tag}", col, (0.08, 0.01, 0.035), cloud, (-0.1, -0.012, r * 1.35), parent=body)
    elif item == "tiles":
        a, b = _m(C, "TileA", spec.get("color", "tile"), 0.35), _m(C, "TileB", "white", 0.35)
        floor = place == "floor"
        for i in range(3):
            for j in range(3):
                m_ = a if (i + j) % 2 == 0 else b
                x, z = (i - 1) * 0.15, j * 0.15 + 0.075
                loc = (x, -0.25 + j * 0.15, 0.005) if floor else (x, 0, z)
                if shape == "square" or floor:
                    o = C.box(f"Prop_SI_Tile{tag}{i}{j}", col, (0.14, 0.14 if floor else 0.02, 0.01 if floor else 0.14), m_, loc, bevel=0.004, outline=0.003, parent=body)
                    P[f"t{i}{j}"] = o
                else:
                    P[f"bg{i}{j}"] = C.box(f"Prop_SI_TileBg{tag}{i}{j}", col, (0.145, 0.015, 0.145), b, (x, 0.01, z), parent=body)
                    for k, o in enumerate(_flat(C, S, D, col, f"Ti{tag}{i}{j}", shape, 0.06, 0.02, a, (x, -0.005, z), body)):
                        P[f"t{i}{j}{k}"] = o
    elif item == "tray":
        tm = _m(C, "Tray", spec.get("color", "mint"), 0.5)
        if shape in ("round", "circle"):
            P["tray"] = C.cylinder(f"Prop_SI_Tray{tag}", col, 0.15, 0.025, tm, (0, 0, 0.012), seg=36, outline=0.004, parent=body)
        else:
            P["tray"] = C.box(f"Prop_SI_Tray{tag}", col, (0.3, 0.22, 0.015), tm, (0, 0, 0.008), bevel=0.004, outline=0.004, parent=body)
            for i, (sx, sy, x, y) in enumerate(((0.3, 0.015, 0, -0.11), (0.3, 0.015, 0, 0.11), (0.015, 0.22, -0.15, 0), (0.015, 0.22, 0.15, 0))):
                P[f"rim{i}"] = C.box(f"Prop_SI_TrayRim{tag}{i}", col, (sx, sy, 0.035), tm, (x, y, 0.02), outline=0.003, parent=body)
        ck, chip = _m(C, "TCookie", "cookie", 0.7), _m(C, "TChip", "chip", 0.7)
        for i, (x, y) in enumerate(((-0.07, -0.045), (0.07, -0.045), (-0.07, 0.05), (0.07, 0.05))):
            P[f"ck{i}"] = C.cylinder(f"Prop_SI_TrayCookie{tag}{i}", col, 0.045, 0.014, ck, (x, y, 0.03), seg=20, outline=0.002, parent=body)
            P[f"ch{i}"] = C.ellipsoid(f"Prop_SI_TrayChip{tag}{i}", col, (0.008, 0.008, 0.005), chip, (x + 0.01, y - 0.01, 0.039), parent=body)
        if place == "table":
            body.rotation_euler = (D(28), 0, 0)   # tilted towards the camera so the shape reads
    else:
        raise ValueError(f"story_item: unknown item '{item}'")

    if item == "cookie_jar" and spec.get("lid_in_paw"):   # the lid comes off in the host's raised right paw
        bpy = ctx["bpy"]; sc = bpy.context.scene
        sc.frame_set(max(1, ctx["n"] // 2)); bpy.context.view_layer.update()
        hand = ctx["hand"]("R"); hw = hand.matrix_world.copy()
        wpos = hw.translation + ctx["Vector"]((0.04, -0.07, 0.08))
        held = P["held"] = C.empty(f"Prop_SI_HeldLid{tag}", col, tuple(wpos))
        held.parent = hand; held.matrix_parent_inverse = hw.inverted()
        held.rotation_euler = (D(50), D(-18), 0)      # top and knob towards the camera: reads as the jar's lid
        lm = _m(C, "JarLid", "lilac", 0.5)
        P["held_top"] = C.cylinder(f"Prop_SI_HeldLidTop{tag}", col, 0.095, 0.03, lm, (0, 0, 0), seg=28, outline=0.004, parent=held)
        P["held_knob"] = C.ellipsoid(f"Prop_SI_HeldLidKnob{tag}", col, (0.025, 0.025, 0.022), lm, (0, 0, 0.03), outline=0.003, parent=held)

    if item in ("gift_box", "box") and spec.get("lid_in_paw"):   # lifted lid in the host's raised right paw
        bpy = ctx["bpy"]; sc = bpy.context.scene
        sc.frame_set(max(1, ctx["n"] // 2)); bpy.context.view_layer.update()
        hand = ctx["hand"]("R"); hw = hand.matrix_world.copy()
        wpos = hw.translation + ctx["Vector"]((0.07, -0.07, 0.09))
        held = P["held"] = C.empty(f"Prop_SI_HeldLid{tag}", col, tuple(wpos))
        held.parent = hand; held.matrix_parent_inverse = hw.inverted()
        held.rotation_euler = (D(40), D(20), 0)      # top towards the camera, tipped: reads as a lid
        lm = _m(C, "Box", spec.get("color", "lilac" if item == "gift_box" else "orange"), 0.6)
        P["held_top"] = C.box(f"Prop_SI_HeldLidTop{tag}", col, (0.25, 0.25, 0.05), lm, (0, 0, 0), bevel=0.008, outline=0.004, parent=held)
        if item == "gift_box":
            rib = _m(C, "Ribbon", spec.get("ribbon", "red"), 0.45)
            P["held_r1"] = C.box(f"Prop_SI_HeldRib1{tag}", col, (0.045, 0.256, 0.056), rib, (0, 0, 0), parent=held)
            P["held_r2"] = C.box(f"Prop_SI_HeldRib2{tag}", col, (0.256, 0.045, 0.056), rib, (0, 0, 0), parent=held)
            for s_ in (-1, 1):
                P[f"held_bow{s_}"] = C.ellipsoid(f"Prop_SI_HeldBow{tag}{s_}", col, (0.05, 0.03, 0.03), rib, (s_ * 0.04, 0, 0.045), rot=(0, D(s_ * 25), 0), outline=0.003, parent=held)

    if place in ("hand", "paws"):   # follow the host's paw(s): parent to the hand / the host root at the paws
        bpy = ctx["bpy"]; sc = bpy.context.scene
        sc.frame_set(max(1, ctx["n"] // 2)); bpy.context.view_layer.update()
        if place == "hand":
            hand = ctx["hand"]("R"); hw = hand.matrix_world.copy()
            off = {"key": (0.0, -0.05, 0.05), "note": (0.0, 0.03, 0.075)}.get(item, (0.0, -0.05, 0.03))
            cl = lambda k, m: max(-m, min(m, float(spec.get(k, 0.0) or 0.0)))   # small nudges only: a held thing
            wpos = hw.translation + ctx["Vector"](off) + ctx["Vector"]((cl("shift", 0.05), -cl("front", 0.06), cl("lift", 0.04)))   # stays IN the paw (no gap)   # shift / lift / front: off the face, paw shown
            if item == "note" and "read" in (ctx.get("host_actions") or []) and not spec.get("give_to"):
                # read: the note is held up between both paws in front of the chest, facing the camera, big
                hl = ctx["hand"]("L").matrix_world.translation
                fwd = ctx["rig"]["Bibi"].matrix_world.to_3x3() @ ctx["Vector"]((0, -1, 0))
                # the paws hold its top edge: the note hangs in front of the chest, the face above it stays clear
                wpos = (hl + hw.translation) / 2 + fwd.normalized() * 0.07 + ctx["Vector"]((0, 0, -0.13))
                P["_read"] = True
            if spec.get("give_to"):   # handed over: not parented, animate() moves it from the paw to the friend
                g = spec["give_to"]
                P["_give"] = (hx + g["dx"], hy + g["dy"], g["z"])
                track = []            # the paw's place every frame: it rides in the paw (walking, for "bring") first
                for f in range(1, ctx["n"] + 1):
                    sc.frame_set(f); bpy.context.view_layer.update()
                    track.append(tuple(hand.matrix_world.translation + (wpos - hw.translation)))
                sc.frame_set(max(1, ctx["n"] // 2)); bpy.context.view_layer.update()
                P["_track"] = track
            else:
                root.parent = hand; root.matrix_parent_inverse = hw.inverted()
        else:
            host = ctx["rig"]["Bibi"]; hw = host.matrix_world.copy()
            wpos = ctx["hands_mid"] + ctx["Vector"]((0, -0.08, -0.02 if item == "tray" else
                                                     (-0.06 if item == "book" and "read" in (ctx.get("host_actions") or []) else 0.0)))
            root.parent = host; root.matrix_parent_inverse = hw.inverted()
            if item == "book":   # read: pages tilted up towards the host's face (it reads into the book)
                P["book"].rotation_euler = (D(80), 0, 0)   # pages to the camera (read too: the picture must read)
            if item == "tray":
                P["body"].rotation_euler = (D(35), 0, 0)
        P["_loc"] = tuple(wpos)
        P["_scale"] = {"key": 1.3, "note": 1.2 if P.get("_read") else 0.9, "book": 0.85, "tray": 0.75}.get(item, 0.8)
    else:
        P["_loc"] = (hx + dx, hy + dy, 0.0)
        P["_scale"] = 1.0
        if item == "book" and place == "table":   # a picture book on a table is big and open: it reads at phone size
            P["book"].scale = (1.45, 1.45, 1.45)
            P["book"].location = (0, 0, 0.16)
    return P


LEAN_SIGN = -1


def _ease(k):
    k = max(0.0, min(1.0, k)); return k * k * (3 - 2 * k)


def _open_at(keys, t):
    keys = sorted(keys or [[0, 0]], key=lambda k: k[0])
    v = float(keys[0][1])
    for i in range(1, len(keys)):
        t0, a = keys[i]
        if t >= t0:
            v = float(keys[i - 1][1]) + (float(a) - float(keys[i - 1][1])) * _ease((t - t0) / 0.5)
    return v


def animate(P, t, ctx, spec):
    D = ctx["D"]
    k = float(spec.get("size", 1.0)) * P["_scale"]
    at = float(spec.get("at", 0.0))
    u = 1.0 if at <= 0 else _ease((t - at) / 0.35)
    pop = k * u * (1.0 + (0.18 * math.sin(math.pi * u) if 0 < u < 1 else 0.0))
    P["root"].location = P["_loc"]
    if P["_place"] == "paws" and "pick_up" in (ctx.get("host_actions") or []):
        # picked up: lies on the floor in front of the host until the paws lift it (pick_up: low to 1.3 s, up by 1.9 s)
        q = 0.0 if t < 1.3 else _ease((t - 1.3) / 0.6)
        lx, ly, lz = P["_loc"]
        P["root"].location = (lx, ly - 0.2 * (1 - q), lz - (lz - 0.15 - 0.07 * _ease(min(1.0, t / 1.0))) * (1 - q))   # +0.1: the host's bend lowers it
        lean = 40 * _ease(min(1.0, t / 1.0)) * (1 - q)          # undo the host's forward lean: pages keep facing the camera
        P["root"].rotation_euler = (D(LEAN_SIGN * lean), 0, 0)
    P["root"].scale = (pop, pop, pop)
    if "_give" in P:
        g = spec["give_to"]
        tr = P.get("_track")
        at_g = float(g.get("at", 0.7))
        start = tr[max(0, min(len(tr) - 1, int(round(at_g * ctx["fps"]))))] if tr else P["_loc"]
        here = tr[max(0, min(len(tr) - 1, int(round(t * ctx["fps"]))))] if tr else P["_loc"]
        q = _ease((t - at_g) / g.get("dur", 0.8))
        if t < at_g:
            P["root"].location = here                     # still in the giver's paw
        else:                                             # a little arc over to the friend, and it stays there
            P["root"].location = tuple(a + (b - a) * q for a, b in zip(start, P["_give"]))
            P["root"].location.z += 0.08 * math.sin(math.pi * q)
        P["root"].scale = (pop * (1 - 0.15 * q),) * 3
    item = P["_item"]
    o = _open_at(spec.get("keys"), t)
    if item == "cookie_jar":
        # lifted off and set down tilted beside the jar (away from the host): a hinged lid swung back reads as
        # "still closed" from the front
        P["lid"].location = (0.17 * o, 0.07, 0.185 + (0.1 - 0.185) * o + 0.1 * math.sin(math.pi * min(o, 1.0)))
        P["lid"].rotation_euler = (0, D(-62 * o), 0)
        if "held" in P:     # on the jar for a moment, then in the raised paw
            off_jar = t >= 0.25
            P["lid"].scale = (0.001,) * 3 if off_jar else (1, 1, 1)
            P["held"].scale = (1, 1, 1) if off_jar else (0.001,) * 3
    elif "lid" in P and spec.get("pop"):   # pops open: the lid leaps off, up and to the side, and hangs there tipped
        if "_lid" not in P:
            P["_lid"] = tuple(P["lid"].location)
        lx, ly, lz = P["_lid"]
        P["lid"].location = (lx + 0.2 * o, ly, lz + 0.32 * o + 0.012 * math.sin(t * 4.0) * o)
        P["lid"].rotation_euler = (0, D(38 * o), 0)
    elif "lid" in P:
        P["lid"].rotation_euler = (D(-105 * o), 0, 0)    # hinged at the back: swings up and away
        if "held" in P:     # on the box for a moment, then in the raised paw
            off_box = t >= 0.45
            P["lid"].scale = (0.001,) * 3 if off_box else (1, 1, 1)   # the gift bows hang from the hinge: hidden with it
            P["held"].scale = (1, 1, 1) if off_box else (0.001,) * 3
    if "inside" in P:
        s = _ease((o - 0.3) / 0.7)
        P["inside"].scale = (s, s, s)
        base = 0.16 if item == "cookie_jar" else 0.05
        P["inside"].location = (0, 0, base + (0.12 if item != "cookie_jar" else 0.05) * s)   # pokes above the rim
        P["inside"].rotation_euler = (0, 0, D(20 * math.sin(t * 1.5)) * s)
    if item == "book":
        a = 85 * (1 - o) if spec.get("keys") else 0.0     # closed = halves folded up
        for s in (-1, 1):
            P[f"cv{s}"].rotation_euler = (0, D(-s * (12 + a)), 0)
    if item == "key":
        P["key"].rotation_euler = (0, D(6 * math.sin(t * 2.0)), D(8 * math.sin(t * 1.3)))
        g = 0.6 + 0.4 * (0.5 + 0.5 * math.sin(t * 3.0))
        P["glint"].scale = (g, g, g)
    if item == "note" and P["_place"] == "hand":
        P["card"].rotation_euler = (D(-8 + 4 * math.sin(t * 2.0)), 0, 0)
