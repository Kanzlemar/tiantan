"""Hybrid daylight and shaped fill. Preserve the real sun direction and exposure."""
import math

import bpy
from mathutils import Vector


def _background_branch(world, dest, x=4370, y=-920):
    """Bring the original sky colour network into a fresh Dynamic Sky world.

    Accept the simple HDR/environment or constant backgrounds used in this
    study. Decline unrecognised graphs instead of losing drivers or links.
    """
    source = world.node_tree
    if source.animation_data:
        raise ValueError("Bake animated worlds before running the static study.")
    (background,) = [n for n in source.nodes if n.type == "BACKGROUND"]
    level = background.inputs["Strength"]
    if level.is_linked:
        raise ValueError("Expected a constant world intensity")
    nt = dest.node_tree
    copies = {}
    allowed = {
        "BACKGROUND",
        "TEX_COORD",
        "TEX_ENVIRONMENT",
        "VECTOR_ROTATE",
        "HUE_SAT",
        "MIX_RGB",
        "VECT_MATH",
        "LIGHT_PATH",
        "RGB",
        "MATH",
        "VALUE",
    }

    def copy_node(old):
        if old.name in copies:
            return copies[old.name]
        if old.type not in allowed:
            raise ValueError(f"Unsupported background node {old.type}")
        node = nt.nodes.new(old.bl_idname)
        copies[old.name] = node
        node.location = old.location.x + x, old.location.y + y
        for prop in (
            "rotation_type",
            "operation",
            "blend_type",
            "use_clamp",
            "invert",
            "projection",
            "interpolation",
            "image",
        ):
            if hasattr(old, prop):
                setattr(node, prop, getattr(old, prop))
        if old.type in ("RGB", "VALUE"):
            node.outputs[0].default_value = old.outputs[0].default_value
        for src, dst in zip(old.inputs, node.inputs, strict=True):
            if src.is_linked:
                link = src.links[0]
                peer = copy_node(link.from_node)
                port = list(link.from_node.outputs).index(link.from_socket)
                nt.links.new(peer.outputs[port], dst)
            elif hasattr(src, "default_value"):
                dst.default_value = src.default_value
        return node

    old_color = background.inputs["Color"]
    if old_color.is_linked:
        wire = old_color.links[0]
        original = copy_node(wire.from_node).outputs[
            list(wire.from_node.outputs).index(wire.from_socket)
        ]
    else:
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.location = x, y
        rgb.outputs[0].default_value = old_color.default_value
        original = rgb.outputs[0]
    return original, level.default_value


def daylight(original, direction, amount=0.46, sky_power=1.0, camera_amount=0.24, clouds=0.42):
    """Use one sun. Blend the procedural sky as radiance before colour management."""
    sun = Vector(direction)
    if sun.length < 1.0e-7 or not all(math.isfinite(v) for v in sun):
        raise ValueError("Missing sun vector")
    if not all(0 <= v <= 1 for v in (amount, camera_amount, clouds)) or not 0 < sky_power < 10:
        raise ValueError("Invalid strength")
    world = bpy.data.worlds["TT.sky"].copy()
    world.use_fake_user = False
    world.name = "Courtyard daylight"
    nt = world.node_tree
    nodes = nt.nodes
    link = nt.links.new
    source, power = _background_branch(original, world)
    nodes["Sky_normal"].outputs[0].default_value = sun.normalized()
    nodes["Sky_and_Horizon_colors"].inputs[1].default_value = (0.195, 0.425, 0.86, 1.0)
    nodes["Sky_and_Horizon_colors"].inputs[2].default_value = (0.835, 0.888, 0.983, 1.0)
    nodes["Cloud_mapping"].inputs[3].default_value = (2.5, 2.8, 9.5)
    nodes["Cloud_coverage"].inputs[1].default_value = -0.08
    nodes["Cloud_opacity"].inputs[0].default_value = clouds
    nodes["Cloud_color"].inputs[1].default_value = (1.08, 1.075, 1.048, 1.0)
    # Take the cloud / atmosphere socket before the synthetic sun disc.
    # Otherwise a second hard shadow can appear next to the actual Sun lamp.
    light = nodes.new("ShaderNodeLightPath")
    light.location = 5560, -710
    balance = nodes.new("ShaderNodeMapRange")
    balance.location = 5890, -755
    balance.label = "Scene / camera sky mix"
    balance.inputs[3].default_value = 1 - amount
    balance.inputs[4].default_value = 1 - camera_amount
    link(light.outputs["Is Camera Ray"], balance.inputs[0])
    gain = nodes.new("ShaderNodeVectorMath")
    gain.operation = "SCALE"
    gain.location = 5970, -325
    gain.label = "Diffuse dome"
    gain.inputs["Scale"].default_value = sky_power
    link(nodes["Cloud_opacity"].outputs[0], gain.inputs[0])
    mix = nodes["Sky_HDRI_blend"]
    link(balance.outputs[0], mix.inputs[0])
    link(gain.outputs[0], mix.inputs[1])
    link(source, mix.inputs[2])
    bg = nodes["Scene_Brightness"]
    bg.inputs["Strength"].default_value = power
    link(mix.outputs[0], bg.inputs["Color"])
    world.cycles.sampling_method = original.cycles.sampling_method
    world.cycles.sample_map_resolution = original.cycles.sample_map_resolution
    return world


def feather(area, gain=1.65):
    """Exchange only the emission profile of a single-user area light."""
    old = area.data
    if old.type != "AREA" or not 0 < gain <= 6:
        raise ValueError("An Area light and a positive gain up to 6 are required")
    original = old.name
    lamp = bpy.data.lights["TT.beam"].copy()
    lamp.use_fake_user = False
    for prop in (
        "shape",
        "size",
        "size_y",
        "color",
        "energy",
        "spread",
        "use_shadow",
        "normalize",
        "diffuse_factor",
        "specular_factor",
        "volume_factor",
    ):
        if hasattr(old, prop):
            setattr(lamp, prop, getattr(old, prop))
    lamp.node_tree.nodes["BeamLab"].inputs["Entry"].default_value = gain
    lamp["tt_gain"] = gain
    area.data = lamp
    if not old.users:
        bpy.data.lights.remove(old)
    lamp.name = original
    return lamp
