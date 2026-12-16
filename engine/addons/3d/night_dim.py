"""Bedtime lights-down (3D stage prop "night_dim"). Spec: {"name": "night_dim", "level": 0.4}
Softly lowers the room lights for this scene only: level 0 = unchanged, 0.7 = very dim. Nothing is saved to the set."""

KIND = "prop"
NO_SHADOW = True


def build(ctx, spec):
    bpy = ctx["bpy"] if "bpy" in ctx else __import__("bpy")
    keep = 1.0 - max(0.0, min(0.8, spec.get("level", 0.4)))
    for light in bpy.data.lights:
        base = light.get("night_dim_base", light.energy)
        light["night_dim_base"] = base
        light.energy = base * keep
    world = bpy.context.scene.world
    node = world.node_tree.nodes.get("Background") if world and world.node_tree else None
    if node is not None:
        sock = node.inputs["Strength"]
        base = world.get("night_dim_base", sock.default_value)
        world["night_dim_base"] = base
        sock.default_value = base * keep
    return {}


def animate(P, t, ctx, spec):
    pass
