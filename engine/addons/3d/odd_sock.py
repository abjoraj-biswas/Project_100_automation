"""One single sock (3D stage prop "odd_sock"): the lonely sock of a missing-sock story.
Spec: {"name": "odd_sock", "dx": 0.45, "dy": -0.1, "z": 0.05, "color": "red", "at": 0.0, "size": 1.0}
color: red | blue | green | yellow. A flat cartoon sock with a toe, two white stripes and an ink outline, ~0.32 m tall,
standing at host + (dx, dy) m, facing the camera, bobbing a little. "at": seconds it pops in (0 = there from the start)."""
import math

KIND = "prop"
NO_SHADOW = True

COLS = {"red": (240, 90, 110), "blue": (70, 140, 235), "green": (90, 185, 100), "yellow": (250, 200, 70)}
SOCK = [(-0.25, 0.5), (0.17, 0.5), (0.17, 0.0), (0.22, -0.1), (0.42, -0.17), (0.52, -0.3), (0.5, -0.43),
        (0.38, -0.5), (0.1, -0.5), (-0.12, -0.45), (-0.24, -0.33), (-0.27, -0.15), (-0.25, 0.05)]


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    bpy = ctx["bpy"]
    hx, hy = ctx["host_xy"]
    x0, y0 = hx + spec.get("dx", 0.45), hy + spec.get("dy", -0.1)
    h = 0.32 * float(spec.get("size", 1.0))
    rgb = COLS.get(spec.get("color", "red"), COLS["red"])
    mat = C.mat("Prop_OddSockMat" + str(spec.get("color", "red")), rgb, 0.65, 0.1, emit=0.05)
    white = C.mat("Prop_OddSockWhite", (255, 255, 255), 0.5, 0.1, emit=0.1)
    ink = C.mat("Prop_OddSockInk", (70, 55, 90), 0.5, 0.0)
    z0 = float(spec.get("z", 0.05)) + 0.5 * h
    P = {"_x0": x0, "_y0": y0, "_z0": z0, "_at": float(spec.get("at", 0.0))}
    root = P["root"] = C.empty("Prop_OddSockRoot", col, (x0, y0, z0))
    pts = [(x * h, z * h) for x, z in SOCK]
    n, d = len(pts), 0.03
    verts = [(x, -d / 2, z) for x, z in pts] + [(x, d / 2, z) for x, z in pts]
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    faces += [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)]
    me = bpy.data.meshes.new("Prop_OddSockMesh")
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    body = bpy.data.objects.new("Prop_OddSockBody", me)
    col.objects.link(body)
    body.parent = root
    for i in range(n):
        (ax, az), (bx, bz) = pts[i], pts[(i + 1) % n]
        C.limb(f"Prop_OddSockEdge{i}", col, (ax, -d / 2, az), (bx, -d / 2, bz), 0.0045, ink, parent=root)
    for k, z in enumerate((0.34, 0.2)):
        C.box(f"Prop_OddSockStripe{k}", col, (0.39 * h, 0.006, 0.065 * h), white, (-0.04 * h, -d / 2 - 0.002, z * h),
              parent=root)
    return P


def animate(P, t, ctx, spec):
    u = max(0.0, min(1.0, (t - P["_at"]) / 0.35))
    s = max(0.001, u * u * (3 - 2 * u) + 0.15 * math.sin(math.pi * u))
    P["root"].scale = (s, s, s)
    P["root"].location = (P["_x0"], P["_y0"], P["_z0"] + 0.01 * math.sin(t * 1.7))
    P["root"].rotation_euler = (0, math.radians(4 * math.sin(t * 1.3)), 0)
