"""Build native Blender templates once. No extension or network on render workers.

The three extensions must already be installed. Changes to the enabled set
last for this process only. Only original glue lives here, not add-on sources.
"""
import importlib
from types import SimpleNamespace

import addon_utils
import bpy

EXTENSIONS = {
    "pbr_lookdev": ("LookDeck", "5.0.0"),
    "dynamic_sky": ("Dynamic Sky", "1.1.0"),
    "beamlab": ("BeamLab", "1.1.0"),
}

# Width in scene units (metres), transition, cover, breakup, noise scale.
MASKS = {
    "glaze": ("TOPDOWN", 0.01, 1.32, 0.52, 0.68, 14.0),
    "stone": ("CAVITY", 0.026, 2.6, 0.50, 0.49, 47.0),
    "gilt": ("CAVITY", 0.012, 2.5, 0.50, 0.36, 31.0),
    "paint": ("EDGE", 0.0035, 1.8, 0.50, 0.75, 64.0),
}


def load_extensions():
    """Resolve the installed repository rather than assuming its folder name."""
    found = {}
    for extension, (title, version) in EXTENSIONS.items():
        for repo in bpy.context.preferences.extensions.repos:
            if not repo.enabled:
                continue
            name = f"bl_ext.{repo.module}.{extension}"
            try:
                spec = importlib.util.find_spec(name)
            except (ImportError, AttributeError):
                continue
            if not spec:
                continue
            if not addon_utils.check(name)[1]:
                if not addon_utils.enable(name, default_set=False, persistent=False):
                    raise RuntimeError(f"Could not enable {name}. Tested with {title} {version}.")
            found[extension] = name
            break
        if extension not in found:
            raise RuntimeError(f"Install {title} {version} from Blender Extensions first.")
    return found


def mask_group(build, finish, settings):
    kind, width, sharp, cover, breakup, scale = settings
    group = bpy.data.node_groups.new("TT.mask." + finish, "ShaderNodeTree")
    group.use_fake_user = True
    group.interface.new_socket(name="Mask", in_out="OUTPUT", socket_type="NodeSocketFloat")
    spec = SimpleNamespace(
        mask_type=kind,
        smart_width=width,
        smart_sharpness=sharp,
        smart_coverage=cover,
        smart_breakup=breakup,
        smart_breakup_scale=scale,
    )
    # LookDeck 5.0.0 internal API. Fail loudly if the extension changes.
    socket = build(group, spec, "Surface", 0, 0)
    for node in group.nodes:
        if node.type == "AMBIENT_OCCLUSION":
            node.samples = 5
    out = group.nodes.new("NodeGroupOutput")
    out.location = 265, 0
    group.links.new(socket, out.inputs["Mask"])
    group["provider"] = "LookDeck"
    group["mode"] = kind
    return group


def make_templates():
    """Run in a clean file or working copy. Do not modify the original world."""
    if bpy.data.worlds.get("TT.sky") or bpy.data.lights.get("TT.beam"):
        raise ValueError("Use a clean scene to rebuild the study templates.")
    active = load_extensions()
    api = importlib.import_module(active["pbr_lookdev"] + ".build")
    groups = [mask_group(api._build_smart_mask, key, row) for key, row in MASKS.items()]
    old_world = bpy.context.scene.world
    try:
        if "FINISHED" not in bpy.ops.sky.dyn():
            raise RuntimeError("Dynamic Sky did not create a world")
        sky = bpy.context.scene.world
        sky.name = "TT.sky"
        sky.use_fake_user = True
        sky["provider"] = "Dynamic Sky"
        for key in ("Cloud_opacity", "Sky_normal", "Sky_and_Horizon_colors", "Scene_Brightness"):
            if not sky.node_tree.nodes.get(key):
                raise ValueError("Unexpected Dynamic Sky node layout: " + key)
    finally:
        bpy.context.scene.world = old_world
    beam = bpy.data.lights.new("TT.beam", "AREA")
    beam.use_fake_user = True
    beam.shape = "DISK"
    beam.edge_fade_shape_mode = "SUPERELLIPSE"
    beam.edge_fade_corner_radius = 0.24
    beam.edge_fade_shape_aspect = -0.31
    beam.edge_fade_edge_offset = 0.04
    beam.edge_fade_edge_softness = 0.78
    beam.edge_fade_enabled = True
    beam["provider"] = "BeamLab"
    if not beam.node_tree.nodes["BeamLab"].node_tree:
        raise RuntimeError("BeamLab did not create the light shader")
    return [*groups, sky, beam]
