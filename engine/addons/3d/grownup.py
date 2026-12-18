"""A grown-up who goes along on outings (3D stage prop "grownup"). Spec: {"name": "grownup", "who": "mama_bunny", "dx": 0.55, "dy": 0.04, "move": "idle"}
who: mama_bunny (Bibi's mum: a tall white bunny in a lavender dress with a white apron, kids-cartoon) | grandpa_owl
(Hoot's grandpa: a tall brown owl in a green cardigan, kids-education). ~1.0 m tall (clearly bigger than the host),
standing beside the host at host + (dx, dy) m, facing the camera. move: idle | wave | smile (a big open grin grows, happy head tilt) | hug (stands close, her arm round the child's
shoulders, big grin; set by the engine when the host hugs her) | look_up (head back, pointing up) | hold_paw (her near arm reaches
down to the host's nearest paw: use a calm host action such as idle, nod or hello_wave). Use it in every scene away
from home (beach, park, farm, rainy_street, bakery, library) so a grown-up is SHOWN with the child."""
import math

KIND = "prop"
CALM = {"idle", "nod", "walk", "hop", "tiptoe", "run", "think", "look_far", "look_around", "listen", None}   # host actions that leave a paw free to hold
NO_SHADOW = False


def build(ctx, spec):
    C, col, V, D = ctx["C"], ctx["coll"], ctx["Vector"], ctx["D"]
    hx, hy = ctx["host_xy"]
    hz = ctx["head_z"]
    dx = spec.get("dx", 0.55)
    if spec.get("move") == "hold_paw" and any(a not in CALM for a in ctx.get("host_actions") or []):
        spec = dict(spec, move="idle")      # the host needs its paws (reach, hold_up, point, jump...): she lets go
    if spec.get("move") == "hold_paw":      # holding the paw: close enough for a natural arm
        dx = max(-0.45, min(0.45, dx)) if abs(dx) > 0.3 else (0.38 if dx >= 0 else -0.38)
    if spec.get("move") == "hug":           # hugging the child: right beside it
        dx = 0.44 if dx >= 0 else -0.44
    x, y = hx + dx, hy + spec.get("dy", 0.04)
    if spec.get("move") == "hold_paw":      # she walks along with the host: placed where the host is at mid-scene
        off = ctx.get("host_offset", lambda t: (0.0, 0.0))
        mid = off((ctx["n"] // 2 - 1) / ctx["fps"])
        x, y = x + mid[0], y + mid[1]
    side = 1 if dx >= 0 else -1             # which side of the host she stands on (+1 = screen right)
    who = spec.get("who", "mama_bunny")
    move = spec.get("move", "idle")
    # a grown-up, clearly taller than the host: Mama ~1.47 m with ears (Bibi ~1 m), Grandpa Owl ~1.18 m (Hoot 0.84 m)
    k = (0.95 if who == "grandpa_owl" else 1.15) * spec.get("size", 1.0)
    ink = C.mat("Prop_GrownInk", (40, 30, 50), 0.3, 0.5)
    shine = C.mat("Prop_GrownShine", (255, 255, 255), 0.4, 0.3, emit=0.5)
    pink = C.mat("Prop_GrownPink", (250, 150, 170), 0.6, 0.1)
    if who == "grandpa_owl":
        fur = C.mat("Prop_GrownOwlFeather", (150, 112, 86), 0.7, 0.08)
        cloth = C.mat("Prop_GrownOwlCardigan", (120, 186, 140), 0.65, 0.1)
        front = C.mat("Prop_GrownOwlBelly", (246, 226, 196), 0.7, 0.08)
        paw_m = C.mat("Prop_GrownOwlFeet", (240, 170, 90), 0.5, 0.2)
    else:
        fur = C.mat("Prop_GrownBunnyFur", (250, 247, 252), 0.7, 0.08)
        cloth = C.mat("Prop_GrownBunnyDress", (190, 160, 230), 0.65, 0.1)
        front = C.mat("Prop_GrownBunnyApron", (255, 255, 255), 0.6, 0.1)
        paw_m = fur
    P = {"_move": move}
    root = P["root"] = C.empty("Prop_GrownRoot", col, (x, y, 0))

    def ell(name, r, m, loc, ol=0.004, parent=root, rot=(0, 0, 0)):
        P[name] = C.ellipsoid("Prop_Grown_" + name, col, r, m, loc, rot, outline=ol, parent=parent)
        return P[name]

    for s in (-1, 1):
        ell(f"foot{s}", (0.07, 0.1, 0.045), paw_m, (s * 0.09, -0.03, 0.045))
    ell("body", (0.22, 0.165, 0.33), cloth, (0, 0, 0.40))
    ell("front", (0.13, 0.05, 0.22), front, (0, -0.135, 0.36), 0.003)
    if who == "grandpa_owl":
        for j in range(3):
            ell(f"button{j}", (0.016, 0.01, 0.016), ink, (0.07, -0.16, 0.48 - 0.09 * j), 0.0)
    else:
        ell("pocket", (0.045, 0.012, 0.035), pink, (0.0, -0.183, 0.30), 0.0)
    head = P["head"] = C.empty("Prop_GrownHeadPivot", col, (0, 0, 0.86), parent=root)
    if who == "grandpa_owl":
        ell("skull", (0.18, 0.15, 0.16), fur, (0, 0, 0), parent=head)
        for s in (-1, 1):
            ell(f"tuft{s}", (0.035, 0.03, 0.07), fur, (s * 0.12, 0.0, 0.15), parent=head, rot=(0, D(-s * 25), 0))
            ell(f"disc{s}", (0.07, 0.02, 0.07), front, (s * 0.075, -0.13, 0.02), 0.003, head)
            ell(f"eye{s}", (0.026, 0.012, 0.032), ink, (s * 0.075, -0.15, 0.02), 0.0, head)
            ell(f"shine{s}", (0.008, 0.005, 0.009), shine, (s * 0.075 - 0.008, -0.163, 0.033), 0.0, head)
            ell(f"brow{s}", (0.05, 0.012, 0.012), front, (s * 0.075, -0.14, 0.095), 0.0, head)
        ell("beak", (0.025, 0.03, 0.035), paw_m, (0, -0.16, -0.04), 0.003, head)
    else:
        ell("skull", (0.16, 0.14, 0.15), fur, (0, 0, 0), parent=head)
        for s in (-1, 1):
            ell(f"ear{s}", (0.045, 0.028, 0.17), fur, (s * 0.065, 0.01, 0.27), parent=head, rot=(0, D(s * 8), 0))
            ell(f"earin{s}", (0.022, 0.01, 0.12), pink, (s * 0.066, -0.02, 0.27), 0.0, head, rot=(0, D(s * 8), 0))
            ell(f"eye{s}", (0.021, 0.012, 0.027), ink, (s * 0.058, -0.133, 0.03), 0.0, head)
            ell(f"shine{s}", (0.007, 0.005, 0.008), shine, (s * 0.058 - 0.006, -0.145, 0.04), 0.0, head)
            ell(f"cheek{s}", (0.026, 0.008, 0.018), pink, (s * 0.1, -0.115, -0.03), 0.0, head)
        ell("nose", (0.02, 0.014, 0.015), pink, (0, -0.15, -0.015), 0.0, head)
        for i in range(5):     # a curved smile
            a = (i - 2) / 2.0
            ell(f"smile{i}", (0.009, 0.007, 0.007), ink, (a * 0.028, -0.138, -0.055 + 0.013 * a * a), 0.0, head)
        ell("bow", (0.05, 0.02, 0.03), cloth, (0.0, 0.02, 0.15), 0.003, head)

    if move in ("smile", "hug"):      # a big open grin grows under the nose / beak, the cheeks round up (animate)
        bpy = ctx["bpy"]
        gm = C.mat("Prop_GrownGrin", (110, 45, 60), 0.6, 0.1); tm = C.mat("Prop_GrownTongue", (255, 130, 150), 0.6, 0.1)
        zc = -0.085 if who == "grandpa_owl" else -0.06
        yc = -0.165 if who == "grandpa_owl" else -0.142
        grin = P["grin"] = C.empty("Prop_GrownGrinRoot", col, (0, yc, zc + 0.012), parent=head)
        for nm_, m_, sx, sz, dz, dy in (("GrinMouth", gm, 0.042, 0.03, 0.0, 0.0), ("GrinTongue", tm, 0.022, 0.014, -0.014, -0.002)):
            pts = [(sx * math.cos(math.pi * i / 16), -sz * math.sin(math.pi * i / 16) + dz) for i in range(17)]
            n_ = len(pts); verts = [(a, dy - 0.002, b) for a, b in pts] + [(a, dy + 0.002, b) for a, b in pts]
            faces = [list(range(n_)), list(range(2 * n_ - 1, n_ - 1, -1))] + [[i, i + n_, (i + 1) % n_ + n_, (i + 1) % n_] for i in range(n_)]
            me = bpy.data.meshes.new("Prop_Grown" + nm_); me.from_pydata(verts, [], faces); me.materials.append(m_)
            ob = bpy.data.objects.new("Prop_Grown" + nm_, me); col.objects.link(ob); ob.parent = grin
            ob.visible_shadow = False

    def arm(name, a, b):     # a, b in the grown-up's own (unscaled) space
        P[name] = C.limb("Prop_Grown_" + name, col, a, b, 0.048, cloth if who == "mama_bunny" else fur, outline=0.004,
                         parent=root)
        ell(name + "paw", (0.05, 0.045, 0.05), paw_m if who == "grandpa_owl" else fur, b)

    near = V((-side * 0.19, -0.01, 0.6))      # shoulder on the host's side
    far = V((side * 0.19, -0.01, 0.6))
    arm("armFar", far, far + V((side * 0.09, -0.03, -0.24)))
    if move == "wave":
        wave = P["wavepivot"] = C.empty("Prop_GrownWavePivot", col, far, parent=root)
        P["wavearm"] = C.limb("Prop_GrownWaveArm", col, (0, 0, 0), (side * 0.1, -0.05, 0.2), 0.048,
                              cloth if who == "mama_bunny" else fur, outline=0.004, parent=wave)
        ell("wavepaw", (0.055, 0.045, 0.055), fur if who == "mama_bunny" else paw_m, (side * 0.11, -0.055, 0.23), parent=wave)
    if move == "hold_paw":
        try:
            hands = [ctx["hand"](h).matrix_world.translation.copy() for h in ("L", "R")]
            tip = min(hands, key=lambda v: abs(v.x - x))          # the host's paw nearest to her
        except Exception:
            tip = V((hx + side * 0.2, hy - 0.05, hz * 0.55))
        tip = (tip + V((side * 0.03, 0.0, 0.03)) - V((x, y, 0))) / k   # world -> her scaled local space
        elbow = (near + tip) * 0.5 + V((0, -0.06, -0.04))
        P["upper"] = C.limb("Prop_GrownUpper", col, near, elbow, 0.048, cloth if who == "mama_bunny" else fur,
                            outline=0.004, parent=root)
        arm("fore", elbow, tip)
    elif move == "hug":         # her near arm round the child's shoulders, the paw on its far shoulder
        bpy = ctx["bpy"]; sc_ = bpy.context.scene
        sc_.frame_set(max(1, int(ctx["n"] * 0.7))); bpy.context.view_layer.update()
        hp_ = ctx["rig"]["Bibi"].matrix_world.translation.copy()
        tip = V((hp_.x - side * 0.15, hp_.y - 0.09, hz * 0.68))      # on the far shoulder, in front, under the face
        tip = (tip - V((x, y, 0))) / k
        elbow = (near + tip) * 0.5 + V((0, -0.04, 0.08))
        P["upper"] = C.limb("Prop_GrownUpper", col, near, elbow, 0.048, cloth if who == "mama_bunny" else fur,
                            outline=0.004, parent=root)
        arm("fore", elbow, tip)
    elif move == "look_up":     # the arm on the host's side raised high, pointing up
        arm("armNear", near, near + V((-side * 0.19, -0.09, 0.38)))
    else:
        arm("armNear", near, near + V((-side * 0.09, -0.03, -0.24)))
    P["_side"] = side; P["_k"] = k; P["_xy"] = (x, y)
    root.scale = (k, k, k)
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]
    side = P["_side"]
    P["root"].scale = (P["_k"],) * 3
    if P["_move"] == "hold_paw" and "host_offset" in ctx:   # walks along: same offset as the host, relative to mid-scene
        o, m = ctx["host_offset"](t), ctx["host_offset"]((ctx["n"] // 2 - 1) / ctx["fps"])
        P["root"].location = (P["_xy"][0] + o[0] - m[0], P["_xy"][1] + o[1] - m[1], 0)
    tilt = -side * 9 if P["_move"] in ("hold_paw", "hug") else 0          # looks down towards the child
    P["head"].rotation_euler = (D(3 * math.sin(t * 1.8) + (6 if P["_move"] == "hold_paw" else 0)),
                                D(2 * math.sin(t * 1.2)), D(tilt))
    if P["_move"] == "look_up":     # head tipped back and turned towards what is up there
        P["head"].rotation_euler = (D(-24), 0, D(-side * 22))
    blink = (t % 3.6) > 3.6 - 0.13
    for s in (-1, 1):
        P[f"eye{s}"].scale = (1, 1, 0.15 if blink else 1.0)
    if "grin" in P:       # smile: closed -> open grin over ~0.5 s, a happy head tilt
        g = max(0.0, min(1.0, (t - 0.2) / 0.5)); g = g * g * (3 - 2 * g)
        P["grin"].scale = (max(0.001, 0.4 + 0.6 * g) if g > 0 else 0.001, 1, max(0.001, g))
        P["head"].rotation_euler = (D(-4 * g), D(-side * 8 * g), D(2 * math.sin(t * 1.2)))
    if "wavepivot" in P:
        P["wavepivot"].rotation_euler = (0, D(side * 18 * math.sin(t * 6.5)), 0)
