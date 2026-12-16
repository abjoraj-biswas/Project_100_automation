"""Evening sky for outdoor sets (3D stage prop "dusk_sky"). Spec: {"name": "dusk_sky", "depth": 22.0}
A big deep-blue backdrop with small slowly twinkling stars, "depth" m behind the host, so a sunny outdoor set reads as night (hide the sun and clouds; use with night_dim). Nothing is saved to the set."""
import math
import random

KIND = "prop"
NO_SHADOW = True


def build(ctx, spec):
    C, col = ctx["C"], ctx["coll"]
    hx, hy = ctx["host_xy"]
    y = hy + spec.get("depth", 22.0)
    sky = C.mat("Prop_DuskSky", (6, 8, 20), 1.0, 0.0, emit=0.0)
    node = sky.node_tree.nodes.get("Principled BSDF") if sky.node_tree else None
    if node is not None:
        # flat, even colour that does not depend on the set's lights
        lin = tuple((v / 255.0) ** 2.2 for v in (52, 60, 120)) + (1.0,)
        for name, value in (("Emission Color", lin), ("Emission Strength", 1.0)):
            sock = node.inputs.get(name)
            if sock is not None:
                sock.default_value = value
    star = C.mat("Prop_DuskStar", (255, 240, 180), 0.6, 0.0, emit=1.4)
    P = {"back": C.box("Prop_DuskBackdrop", col, (90.0, 0.05, 40.0), sky, (hx, y, 18.0))}
    rnd = random.Random(7)
    P["_stars"] = []
    for i in range(70):
        pos = (hx + rnd.uniform(-12, 12), y - 0.2, rnd.uniform(0.6, 8.0))
        P[f"star{i}"] = C.ellipsoid(f"Prop_DuskStarDot{i}", col, (0.045, 0.02, 0.045), star, pos, seg=8, rings=5)
        P["_stars"].append(rnd.uniform(0, 6.28))
    return P


def animate(P, t, ctx, spec):
    for i, ph in enumerate(P["_stars"]):
        k = 0.85 + 0.25 * math.sin(t * 1.1 + ph)
        P[f"star{i}"].scale = (k, k, k)
