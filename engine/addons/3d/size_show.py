"""Big-and-small items (3D stage prop "size_show"): cute things shown large or tiny, with the word and a count.
Spec: {"name": "size_show", "item": "mouse", "places": [[0.5, 0.3, 0.8, 1.0]], "word": "SMALL", "word_at": [0.6, 0.95],
"num": 2, "ring": [0, 3.0], "dy": -0.1, "tag": "a"}
item: elephant | mouse | balloon | apple | teddy. places: [dx, z_bottom, k, pop_s] per thing, at host + dx m; k 1 = 0.2 m
tall (big ~2.4, small ~0.8). word: big word centred at host + word_at [dx, z]; "num" puts that digit before it.
ring: [index, from_s] = soft stars circle that thing (quiz answer)."""
import math

KIND = "prop"
NO_SHADOW = True

BALLOONS = ["red", "blue", "yellow", "green", "pink"]


def _text(ctx, name, body, size, mat, parent, loc):
    bpy = ctx["bpy"]
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = size
    cu.extrude = size * 0.08
    cu.offset = size * 0.018
    cu.bevel_depth = size * 0.012
    ob = bpy.data.objects.new(name, cu)
    ctx["coll"].objects.link(ob)
    cu.materials.append(mat)
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = (ctx["D"](90), 0, 0)
    return ob


def _thing(ctx, P, key, kind, g, M, idx):
    """Build one thing under empty g: bottom at z=0, about 0.2 m tall, facing -Y."""
    C, col = ctx["C"], ctx["coll"]
    nm = "Prop_Size" + key

    def ball(tag, r, mat, loc, ol=0.003):
        P[key + tag] = C.ellipsoid(nm + tag, col, r, mat, loc, outline=ol, parent=g)

    def limb(tag, a, b, r, mat, ol=0.0):
        P[key + tag] = C.limb(nm + tag, col, a, b, r, mat, outline=ol, parent=g)

    def eyes(x, y, z):
        for s in (-1, 1):
            ball(f"eye{s}", (0.008, 0.005, 0.011), M["ink"], (s * x, y, z), 0.0)
            ball(f"shine{s}", (0.003, 0.002, 0.003), M["white"], (s * x + 0.003, y - 0.005, z + 0.004), 0.0)
            ball(f"cheek{s}", (0.012, 0.004, 0.007), M["pink"], (s * (x + 0.018), y + 0.004, z - 0.022), 0.0)

    if kind == "elephant":
        for s in (-1, 1):
            ball(f"leg{s}", (0.026, 0.026, 0.04), M["ele"], (s * 0.045, -0.01, 0.036))
            ball(f"ear{s}", (0.052, 0.014, 0.062), M["ele"], (s * 0.078, 0.0, 0.14))
            ball(f"inner{s}", (0.034, 0.008, 0.042), M["pink"], (s * 0.085, -0.012, 0.14), 0.0)
        ball("body", (0.085, 0.06, 0.065), M["ele"], (0, 0.025, 0.085))
        ball("head", (0.062, 0.052, 0.06), M["ele"], (0, -0.025, 0.14))
        limb("trunk1", (0, -0.075, 0.125), (0, -0.092, 0.08), 0.016, M["ele"], 0.002)
        limb("trunk2", (0, -0.092, 0.08), (0.03, -0.098, 0.062), 0.013, M["ele"], 0.002)
        eyes(0.026, -0.075, 0.153)
    elif kind == "mouse":
        for s in (-1, 1):
            ball(f"foot{s}", (0.022, 0.028, 0.012), M["pink"], (s * 0.032, -0.03, 0.012))
            ball(f"ear{s}", (0.042, 0.012, 0.042), M["mouse"], (s * 0.052, 0.0, 0.168))
            ball(f"inner{s}", (0.027, 0.006, 0.027), M["pink"], (s * 0.052, -0.012, 0.168), 0.0)
        ball("body", (0.052, 0.045, 0.056), M["mouse"], (0, 0.01, 0.062))
        ball("head", (0.056, 0.048, 0.05), M["mouse"], (0, -0.012, 0.122))
        ball("nose", (0.012, 0.01, 0.009), M["pink"], (0, -0.062, 0.11))
        limb("tail1", (0.035, 0.02, 0.035), (0.095, 0.0, 0.025), 0.006, M["pink"])
        limb("tail2", (0.095, 0.0, 0.025), (0.115, 0.0, 0.07), 0.005, M["pink"])
        eyes(0.023, -0.058, 0.135)
    elif kind == "balloon":
        mat = M[BALLOONS[idx % 5]]
        ball("b", (0.07, 0.065, 0.082), mat, (0, 0, 0.14), 0.004)
        ball("h", (0.014, 0.006, 0.022), M["white"], (-0.032, -0.062, 0.17), 0.0)
        P[key + "k"] = C.cylinder(nm + "k", col, 0.014, 0.016, mat, (0, 0, 0.052), r2=0.004, parent=g)
        limb("s1", (0, 0, 0.045), (0.012, 0, 0.022), 0.0022, M["ink"])
        limb("s2", (0.012, 0, 0.022), (-0.004, 0, 0.0), 0.0022, M["ink"])
    elif kind == "apple":
        ball("a", (0.09, 0.078, 0.082), M["red"], (0, 0, 0.082), 0.004)
        ball("h", (0.016, 0.006, 0.024), M["white"], (-0.045, -0.07, 0.11), 0.0)
        limb("stem", (0, 0, 0.155), (0.008, 0, 0.195), 0.008, M["brown"])
        ball("leaf", (0.032, 0.008, 0.016), M["green"], (0.036, 0, 0.184))
    else:   # teddy
        for s in (-1, 1):
            ball(f"leg{s}", (0.028, 0.034, 0.025), M["teddy"], (s * 0.04, -0.03, 0.025))
            ball(f"arm{s}", (0.022, 0.022, 0.038), M["teddy"], (s * 0.058, -0.012, 0.072))
            ball(f"ear{s}", (0.026, 0.012, 0.026), M["teddy"], (s * 0.045, 0.0, 0.18))
            ball(f"inner{s}", (0.014, 0.006, 0.014), M["tan"], (s * 0.045, -0.012, 0.18), 0.0)
        ball("body", (0.052, 0.042, 0.054), M["teddy"], (0, 0, 0.062))
        ball("tummy", (0.032, 0.012, 0.034), M["tan"], (0, -0.036, 0.062), 0.0)
        ball("head", (0.058, 0.048, 0.052), M["teddy"], (0, -0.004, 0.14))
        ball("muzzle", (0.028, 0.018, 0.02), M["tan"], (0, -0.048, 0.123), 0.0)
        ball("nose", (0.009, 0.006, 0.007), M["ink"], (0, -0.067, 0.132), 0.0)
        eyes(0.023, -0.052, 0.153)


def build(ctx, spec):
    C, S, col = ctx["C"], ctx["S"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    tag = str(spec.get("tag", "a"))
    M = {k: C.mat("Prop_SizeMat" + k, v, 0.55, 0.15, emit=e) for k, v, e in (
        ("ele", (150, 180, 228), 0.03), ("mouse", (190, 184, 202), 0.03), ("pink", (255, 150, 180), 0.05),
        ("ink", (60, 45, 80), 0.0), ("white", (255, 255, 255), 0.2), ("red", (240, 80, 90), 0.05),
        ("blue", (60, 150, 232), 0.08), ("yellow", (255, 200, 40), 0.1), ("green", (100, 190, 100), 0.0),
        ("brown", (140, 95, 65), 0.0), ("teddy", (202, 138, 84), 0.0), ("tan", (246, 214, 170), 0.0),
        ("word", (30, 105, 215), 0.25), ("card", (255, 255, 255), 0.35))}
    y0 = hy + spec.get("dy", -0.1)
    P = {"_y0": y0, "_items": [], "_ring": []}
    for i, (dx, z, k, at) in enumerate(spec.get("places", [])):
        key = f"{tag}{i}"
        g = P["g" + key] = C.empty(f"Prop_Size{key}Root", col, (hx + dx, y0, z))
        _thing(ctx, P, key, spec.get("item", "apple"), g, M, i + int(spec.get("color", 0)))
        P["_items"].append(("g" + key, hx + dx, z, float(k), float(at)))

    word = spec.get("word")
    if word:
        wdx, wz = spec.get("word_at", [0.6, 0.95])
        text = f"{spec['num']}  {word}" if spec.get("num") else word
        size = 0.15
        wroot = P["word"] = C.empty(f"Prop_Size{tag}Word", col, (hx + wdx, y0, wz))
        P["card"] = C.box(f"Prop_Size{tag}Card", col, (size * 0.68 * len(text) + 0.08, 0.03, size * 1.35), M["card"],
                          (0, 0.03, 0), bevel=0.012, outline=0.004, parent=wroot)
        _text(ctx, f"Prop_Size{tag}Text", text, size, M["word"], wroot, (0, 0, 0))

    ring = spec.get("ring")
    if ring:
        dx, z, k, _ = spec["places"][int(ring[0])]
        r = 0.12 * k + 0.07
        cx, cz = hx + dx, z + 0.1 * k
        for j in range(8):
            a = 2 * math.pi * j / 8
            key = f"ring{tag}{j}"
            P[key] = S.star(f"Prop_Size{key}", col, 0.032, 0.015, M["yellow"], inner=0.5)
            P["_ring"].append((key, cx + r * math.sin(a), cz + r * math.cos(a), float(ring[1]) + 0.08 * j))
    return P


def _pop(t, at):
    u = max(0.0, min(1.0, (t - at) / 0.4))
    return max(0.001, u * u * (3 - 2 * u) + 0.15 * math.sin(math.pi * u))


def animate(P, t, ctx, spec):
    for i, (key, x, z, k, at) in enumerate(P["_items"]):
        P[key].location = (x, P["_y0"], z + 0.012 * math.sin(t * 1.8 + i * 1.3))
        P[key].scale = (k * _pop(t, at),) * 3
        P[key].rotation_euler = (0, ctx["D"](3 * math.sin(t * 1.4 + i)), 0)
    for key, x, z, at in P["_ring"]:
        s = _pop(t, at) * (1.0 + 0.12 * math.sin(t * 2.5 + x * 9))
        P[key].location = (x, P["_y0"] - 0.05, z)
        P[key].scale = (s, s, s)
