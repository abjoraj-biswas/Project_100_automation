"""Doctor Bruno the bear (3D stage prop "doctor"). Spec: {"name": "doctor", "move": "idle", "dx": 0.56, "dy": -0.02}
A friendly brown bear in a white coat with a stethoscope, ~0.85 m tall, beside the host.
move: idle | wave | ear (shines a little light at the host's ear) | listen (stethoscope on the host's tummy)."""
import math

KIND = "prop"


def build(ctx, spec):
    C, col, V = ctx["C"], ctx["coll"], ctx["Vector"]
    hx, hy = ctx["host_xy"]
    hz = ctx["head_z"]
    x, y = hx + spec.get("dx", 0.56), hy + spec.get("dy", -0.02)
    move = spec.get("move", "idle")
    fur = C.mat("Prop_DocFur", (196, 146, 104), 0.7, 0.1)
    muz = C.mat("Prop_DocMuzzle", (244, 218, 186), 0.7, 0.1)
    coat = C.mat("Prop_DocCoat", (250, 250, 255), 0.6, 0.15)
    ink = C.mat("Prop_DocInk", (40, 30, 50), 0.3, 0.5)
    pink = C.mat("Prop_DocPink", (250, 150, 170), 0.6, 0.1)
    teal = C.mat("Prop_DocTeal", (60, 170, 180), 0.4, 0.4)
    silver = C.mat("Prop_DocSilver", (205, 215, 230), 0.25, 0.6, 0.6)
    glowm = C.mat("Prop_DocGlow", (255, 232, 130), 0.4, 0.2, emit=0.9)
    P = {"_move": move}
    root = P["root"] = C.empty("Prop_DocRoot", col, (x, y, 0))

    def ell(name, r, m, loc, ol=0.004, parent=root):
        P[name] = C.ellipsoid("Prop_Doc_" + name, col, r, m, loc, outline=ol, parent=parent)
        return P[name]

    for s in (-1, 1):
        ell(f"foot{s}", (0.075, 0.095, 0.05), fur, (s * 0.085, -0.03, 0.05))
    ell("body", (0.175, 0.13, 0.22), coat, (0, 0, 0.27))
    ell("shirt", (0.05, 0.02, 0.09), teal, (0, -0.118, 0.37), 0.0)
    for k in range(3):
        ell(f"button{k}", (0.012, 0.008, 0.012), teal, (0, -0.133, 0.24 - 0.055 * k), 0.0)
    head = P["head"] = C.empty("Prop_DocHeadPivot", col, (0, 0, 0.62), parent=root)
    ell("skull", (0.17, 0.14, 0.155), fur, (0, 0, 0), parent=head)
    for s in (-1, 1):
        ell(f"ear{s}", (0.062, 0.04, 0.062), fur, (s * 0.125, 0.01, 0.125), parent=head)
        ell(f"earin{s}", (0.033, 0.012, 0.033), pink, (s * 0.125, -0.032, 0.125), 0.0, head)
        ell(f"eye{s}", (0.021, 0.012, 0.027), ink, (s * 0.06, -0.135, 0.025), 0.0, head)
        ell(f"shine{s}", (0.007, 0.005, 0.008), coat, (s * 0.06 - 0.006, -0.147, 0.035), 0.0, head)
        ell(f"cheek{s}", (0.026, 0.008, 0.018), pink, (s * 0.108, -0.118, -0.025), 0.0, head)
        P[f"ring{s}"] = C.limb(f"Prop_DocTube{s}", col, (s * 0.1, -0.075, 0.45), (0, -0.15, 0.32), 0.011, teal,
                               parent=root)
    ell("muzzle", (0.075, 0.045, 0.055), muz, (0, -0.125, -0.045), 0.003, head)
    ell("nose", (0.028, 0.018, 0.02), ink, (0, -0.17, -0.025), 0.0, head)
    ell("smile", (0.025, 0.008, 0.008), ink, (0, -0.17, -0.068), 0.0, head)
    ell("chest", (0.032, 0.014, 0.032), silver, (0, -0.155, 0.3), 0.003)

    def arm(name, a, b):
        P[name] = C.limb("Prop_Doc_" + name, col, a, b, 0.045, coat, outline=0.004)
        ell(name + "paw", (0.05, 0.045, 0.05), fur, b, parent=None)

    left = V((x - 0.14, y - 0.01, 0.40))          # shoulder nearest the host
    right = V((x + 0.14, y - 0.01, 0.40))
    arm("armR", right, right + V((0.08, -0.03, -0.17)))
    if move == "wave":
        wave = P["wavepivot"] = C.empty("Prop_DocWavePivot", col, left)
        P["wavearm"] = C.limb("Prop_DocWaveArm", col, (0, 0, 0), (-0.09, -0.05, 0.17), 0.045, coat, outline=0.004,
                              parent=wave)
        ell("wavepaw", (0.055, 0.045, 0.055), fur, (-0.1, -0.055, 0.2), parent=wave)
    elif move in ("ear", "listen"):
        if move == "ear":
            tip = V((hx + 0.15, hy - 0.09, hz + 0.19))
            paw = tip + V((0.12, -0.04, -0.05))
        else:
            tip = V((hx + 0.04, hy - 0.2, hz * 0.50))
            paw = tip + V((0.11, -0.02, 0.0))
        elbow = (left + paw) * 0.5 + V((0, -0.08, -0.07))
        P["upper"] = C.limb("Prop_DocUpper", col, left, elbow, 0.045, coat, outline=0.004)
        arm("fore", elbow, paw)
        P["handle"] = C.limb("Prop_DocHandle", col, paw, tip, 0.014, teal, outline=0.003)
        if move == "ear":
            ell("lamp", (0.043, 0.043, 0.043), glowm, tip, 0.003, None)
        else:
            ell("disc", (0.05, 0.022, 0.05), silver, tip, 0.004, None)
    else:
        arm("armL", left, left + V((-0.08, -0.03, -0.17)))
    return P


def animate(P, t, ctx, spec):
    D = ctx["D"]
    P["head"].rotation_euler = (D(4 * math.sin(t * 2.0)), D(3 * math.sin(t * 1.3)), D(-12))
    blink = (t % 3.3) > 3.3 - 0.13
    for s in (-1, 1):
        P[f"eye{s}"].scale = (1, 1, 0.15 if blink else 1.0)
    if "wavepivot" in P:
        P["wavepivot"].rotation_euler = (0, D(18 * math.sin(t * 7.0)), 0)
    for key in ("lamp", "disc"):
        if key in P:
            k = 1.0 + 0.12 * math.sin(t * 5.0)
            P[key].scale = (k, k, k)
