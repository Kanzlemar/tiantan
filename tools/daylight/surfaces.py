"""Layer thin finishes over a Principled BSDF without replacing its original maps.

Call prepare() on a working copy. activate() can reconnect the original
sockets with no additional shader evaluation. No add-on imports at render time.
"""
import bpy


FINISH = {
    "stone": {0, 1, 2, 207, 211, 229},
    "glaze": {40, 41, 42, 45, 46, 208},
    "gilt": {32, 33, 80, 82, 83, 84, 129, 209},
    "paint": {21, 22, 23, 120, 122, 123, 124, 125, 127, 128, 130, 213, 214, 226, 227, 228},
}


def category(material):
    """Use a text tag for other scenes or the catalogue index for the hall."""
    explicit = material.get("tt_finish")
    if explicit is not None:
        if explicit not in FINISH:
            raise ValueError("Unknown tt_finish: " + str(explicit))
        return explicit
    return next((k for k, ids in FINISH.items() if material.get("index") in ids), None)


def _response(kind):
    """One node group per material family. All material-specific inputs stay live."""
    key = "TT.response." + kind
    if key in bpy.data.node_groups:
        return bpy.data.node_groups[key]
    group = bpy.data.node_groups.new(key, "ShaderNodeTree")
    inputs = {
        "Base Color": "Color",
        "Roughness": "Float",
        "Coat Weight": "Float",
        "Coat Roughness": "Float",
    }
    if kind not in ("glaze", "paint"):
        inputs = {k: v for k, v in inputs.items() if not k.startswith("Coat")}
    if kind == "glaze":
        inputs["Coat Normal"] = "Vector"
    for field, socket in inputs.items():
        for direction in ("INPUT", "OUTPUT"):
            group.interface.new_socket(name=field, in_out=direction, socket_type="NodeSocket" + socket)
    strength = group.interface.new_socket(name="Amount", in_out="INPUT", socket_type="NodeSocketFloat")
    strength.min_value, strength.max_value, strength.default_value = 0.0, 1.0, 1.0

    def node(op, x, y, title=""):
        n = group.nodes.new(op)
        n.location = x, y
        n.label = title
        return n

    def wire(socket, value):
        if hasattr(value, "node"):
            group.links.new(value, socket)
        else:
            socket.default_value = value

    def op(mode, a, b, x, y, cap=False):
        n = node("ShaderNodeMath", x, y)
        n.operation = mode
        n.use_clamp = cap
        wire(n.inputs[0], a)
        wire(n.inputs[1], b)
        return n.outputs[0]

    def remap(value, lo, hi, a, b, x, y):
        n = node("ShaderNodeMapRange", x, y)
        n.clamp = True
        for index, v in enumerate((value, lo, hi, a, b)):
            wire(n.inputs[index], v)
        return n.outputs[0]

    start = node("NodeGroupInput", -1190, 540).outputs
    end = node("NodeGroupOutput", 880, 510).inputs
    mask = node("ShaderNodeGroup", -1190, 0, "LookDeck  /  " + kind)
    mask.node_tree = bpy.data.node_groups["TT.mask." + kind]
    mask.width = 184
    # Vary the response on the entire surface, not the position of the painting.
    tc = node("ShaderNodeNewGeometry", -1190, -250)
    noise = node("ShaderNodeTexNoise", -935, -235, "Local variation  /  m")
    wire(noise.inputs["Vector"], tc.outputs["Position"])
    noise.inputs["Scale"].default_value = {"gilt": 19.0, "glaze": 9.0, "paint": 22.0, "stone": 52.0}[
        kind
    ]
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.63
    grain = noise.outputs["Fac"]
    random = node("ShaderNodeObjectInfo", -1190, -687).outputs["Random"]
    raw = mask.outputs["Mask"]
    # Linear colour multipliers: the interior of a recess and the open field
    # age differently. No extra metalness on ceramics, no grey AO pass on top.
    tints = {
        "stone": ((1.035, 1.038, 1.046, 1.0), (0.43, 0.365, 0.30, 1.0)),
        "gilt": ((1.048, 1.004, 0.949, 1.0), (0.46, 0.29, 0.174, 1.0)),
        "glaze": ((0.655, 0.724, 0.815, 1.0), (1.117, 1.102, 1.029, 1.0)),
        "paint": ((0.964, 0.919, 0.886, 1.0), (1.23, 1.32, 1.27, 1.0)),
    }
    tint = node("ShaderNodeMixRGB", -670, 870, "Pigment response")
    wire(tint.inputs[0], raw)
    tint.inputs[1].default_value, tint.inputs[2].default_value = tints[kind]
    varied = node("ShaderNodeMixRGB", -380, 875)
    varied.blend_type = "MULTIPLY"
    varied.inputs[0].default_value = 1
    wire(varied.inputs[1], tint.outputs[0])
    lo, hi = {
        "glaze": (0.73, 1.23),
        "stone": (0.81, 1.095),
        "gilt": (0.85, 1.103),
        "paint": (0.83, 1.12),
    }[kind]
    variation = remap(grain, 0.29, 0.69, lo, hi, -678, 568)
    if kind == "glaze":
        # One slight firing variation per unit, stable across camera cuts.
        fired = remap(random, 0, 1, 0.79, 1.135, -412, 1248)
        variation = op("MULTIPLY", variation, fired, -154, 1188)
    wire(varied.inputs[2], variation)
    color = node("ShaderNodeMixRGB", 525, 857, "Original colour × surface")
    color.blend_type = "MULTIPLY"
    wire(color.inputs[0], start["Amount"])
    wire(color.inputs[1], start["Base Color"])
    wire(color.inputs[2], varied.outputs[0])
    wire(end["Base Color"], color.outputs[0])

    def mix(field, target, row):
        n = node("ShaderNodeMix", 541, row, field)
        n.data_type = "FLOAT"
        n.clamp_factor = True
        n.clamp_result = True
        wire(n.inputs[0], start["Amount"])
        wire(n.inputs[2], start[field])
        wire(n.inputs[3], target)
        wire(end[field], n.outputs[0])

    # Keep variations from the scan. The upper and lower surfaces of the
    # roof tile receive different coat widths. Recessed gold scatters more.
    base, depth, spread = {
        "glaze": (0.735, 0.107, 0.115),
        "stone": (0.883, 0.207, 0.154),
        "gilt": (0.736, 0.242, 0.129),
        "paint": (0.978, -0.133, 0.094),
    }[kind]
    layer = op("MULTIPLY", start["Roughness"], base, -633, 290)
    rough = op("MULTIPLY", raw, depth, -637, 41)
    both = op("ADD", layer, rough, -388, 195)
    drift = remap(grain, 0.27, 0.73, -spread * 0.45, spread * 0.7, -641, -215)
    jitter = op("ADD", drift, remap(random, 0, 1, -0.032, 0.032, -640, -543), -370, -291)
    roughness = op("ADD", both, jitter, -165, 174)
    mix("Roughness", op("MAXIMUM", roughness, 0.091, 137, 175, True), 507)
    if kind in ("glaze", "paint"):
        coat, width, fade = (0.88, 0.078, 0.21) if kind == "glaze" else (0.19, 0.197, 0.085)
        weight = remap(raw, 0, 1, coat, coat - fade, -135, -152)
        mix("Coat Weight", weight, 147)
        gloss = remap(raw, 0, 1, width, width + 0.113, -138, -502)
        shifted = op("ADD", gloss, jitter, 123, -383)
        mix("Coat Roughness", op("MAXIMUM", shifted, 0.063, 323, -419), -206)
    if kind == "glaze":
        # Shallow undulation on the fired glaze only. Keep the ceramic normal
        # and all engraved silhouettes intact. Input distance is in metres.
        ripple = node("ShaderNodeTexNoise", -642, -892, "Fired glaze")
        wire(ripple.inputs["Vector"], tc.outputs["Position"])
        ripple.inputs["Scale"].default_value = 52.0
        ripple.inputs["Detail"].default_value = 2.15
        ripple.inputs["Roughness"].default_value = 0.51
        bump = node("ShaderNodeBump", 106, -813, "Coat only")
        wire(bump.inputs["Strength"], op("MULTIPLY", start["Amount"], 0.385, -348, -891))
        bump.inputs["Distance"].default_value = 0.00123
        wire(bump.inputs["Height"], ripple.outputs["Fac"])
        wire(bump.inputs["Normal"], tc.outputs["Normal"])
        wire(end["Coat Normal"], bump.outputs["Normal"])
    return group


def prepare(material):
    """Insert a disconnected branch. Use only on a scene with one Principled per finish."""
    kind = category(material)
    if not kind:
        return None
    tree = material.node_tree
    if not tree or tree.nodes.get("TT.finish"):
        raise ValueError("Expected an untouched node material: " + material.name)
    (bsdf,) = [n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"]
    if kind == "glaze" and bsdf.inputs["Coat Normal"].is_linked:
        raise ValueError("This glaze already has a coat normal: " + material.name)
    layer = tree.nodes.new("ShaderNodeGroup")
    layer.node_tree = _response(kind)
    layer.name = "TT.finish"
    layer.label = "Surface  /  " + kind
    layer.width = 211
    layer.location = bsdf.location.x + 26, bsdf.location.y + 295
    bsdf.location.x += 371
    for n in tree.nodes:
        if n.type == "OUTPUT_MATERIAL":
            n.location.x += 432
    for out in layer.outputs:
        original, preserved = bsdf.inputs[out.name], layer.inputs[out.name]
        if original.is_linked:
            tree.links.new(original.links[0].from_socket, preserved)
        else:
            preserved.default_value = original.default_value
    return tree, layer, bsdf, kind


def activate(prepared, amount):
    """For the control, reconnect every original link instead of evaluating a zero mix."""
    if not 0 <= amount <= 1:
        raise ValueError("Amount outside 0..1")
    tree, layer, bsdf, _kind = prepared
    layer.inputs["Amount"].default_value = amount
    for out in layer.outputs:
        target = bsdf.inputs[out.name]
        saved = layer.inputs[out.name]
        if amount:
            tree.links.new(out, target)
        elif saved.is_linked:
            tree.links.new(saved.links[0].from_socket, target)
        else:
            for link in list(target.links):
                tree.links.remove(link)
            target.default_value = saved.default_value
