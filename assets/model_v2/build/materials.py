# Her toon materials for v2: a lit colour ramp between a base and shade colour, and inverted-hull outlines.
import colorsys

import bpy

from palette import linear

# Her outline widths, skin and clothes: half the first ones (1.3 and 1.1 mm), so they read as Kyndred's thin lines
# rather than one heavy line round every piece.
LINE_SKIN, LINE_CLOTH = 0.00065, 0.00055
# Each line is its surface's shade colour made darker and richer by these: the step from her hair's shade (8EA6E8) to
# the hair line Ethan chose (2F3E96), so every line sits near its own surface colour as his hair line does.
LINE_DARK, LINE_RICH = 0.65, 1.75


def toon(name, base, shade, cut=0.45, soft=0.03):
    """Flat two-tone material: the light's strength is cut into base or shade by a colour ramp."""
    m = bpy.data.materials.new(name)
    m["shade"] = shade
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    emit = t.nodes.new("ShaderNodeEmission")
    diffuse = t.nodes.new("ShaderNodeBsdfDiffuse")
    to_rgb = t.nodes.new("ShaderNodeShaderToRGB")
    ramp = t.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "LINEAR"
    ramp.color_ramp.elements[0].position = max(cut - soft, 0)
    ramp.color_ramp.elements[0].color = linear(shade)
    ramp.color_ramp.elements[1].position = min(cut + soft, 1)
    ramp.color_ramp.elements[1].color = linear(base)
    t.links.new(diffuse.outputs[0], to_rgb.inputs[0])
    t.links.new(to_rgb.outputs[0], ramp.inputs[0])
    t.links.new(ramp.outputs[0], emit.inputs[0])
    t.links.new(emit.outputs[0], out.inputs[0])
    return m


def outline_material(name, colour):
    """The hull's colour. Back-face culling hides the side of the hull that faces the camera."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    emit = t.nodes.new("ShaderNodeEmission")
    emit.inputs[0].default_value = linear(colour)
    t.links.new(emit.outputs[0], out.inputs[0])
    return m


def line_colour(shade):
    """The line drawn round a surface whose shadow tone is shade (hex): the same hue, darker and richer."""
    h, s, v = colorsys.rgb_to_hsv(*(int(shade[i : i + 2], 16) / 255 for i in (0, 2, 4)))
    r, g, b = colorsys.hsv_to_rgb(h, min(s * LINE_RICH, 1.0), v * LINE_DARK)
    return "%02X%02X%02X" % tuple(round(c * 255) for c in (r, g, b))


def line_for(surface):
    """The line material of a surface: its own "line" colour if it names one, else one made from its "shade". Pieces
    with the same surface share it."""
    name = "outline_" + surface.name
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    return outline_material(name, surface.get("line") or line_colour(surface["shade"]))


def add_outline(ob, width, lines=None):
    """Adds an inverted hull as the last modifier, with one line material per surface slot (lines, in slot order, or
    each surface's own line), so each line takes its own surface's colour."""
    surfaces = len(ob.data.materials)
    for line in lines or [line_for(m) for m in ob.data.materials]:
        ob.data.materials.append(line)
    mod = ob.modifiers.new("outline", "SOLIDIFY")
    mod.thickness = width
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_rim = False
    mod.material_offset = surfaces
    return mod
