# Colours the inside of her mouth as Kyndred's Rin's reads open: a dark maroon band under the upper lip, a quick
# change to coral red, fading lighter down to the tongue, and no teeth unless a face shows them. The colour follows
# each surface's rest height (Generated Z), so the dark band stays at the top of whatever opening a shape makes; the
# mouth picture (VRoid's, brought from v1) now only marks the teeth, its brightest part, which stay white.
#     import mouth_paint; mouth_paint.paint(bpy.data.materials[face_expr2.MOUTH], bpy.data.objects["Face"])
import numpy as np

import palette as pal

HEIGHTS = (1.369, 1.395)  # the rest heights the inside spans, bottom to top (metres)
TONGUE_AT = 0.28  # shares of that span, from the bottom: lightest at and below the tongue,
INSIDE_AT = 0.51  # coral red up to here,
DEEP_AT = 0.555  # dark maroon from here up (the middle of three bands, the closest to Rin: Ethan, 2026-12-10)
TEETH_ABOVE = 0.72  # the mouth picture's brightness above which a pixel is a tooth (VRoid's teeth read 0.96)


def paint(material, face):
    t = material.node_tree
    nodes = t.nodes
    tex = next(n for n in nodes if n.type == "TEX_IMAGE")
    grey = next(n for n in nodes if n.type == "RGBTOBW")
    ramp = next(n for n in nodes if n.type == "VALTORGB")
    emit = next(n for n in nodes if n.type == "EMISSION")
    assert any(link.from_node == tex and link.to_node == grey for link in t.links), "the picture no longer feeds the grey"
    z = np.array([v.co.z for v in face.data.vertices])
    lo, hi = z.min(), z.max()  # Generated coordinates span her face's rest bounds

    coords = nodes.new("ShaderNodeTexCoord")
    split = nodes.new("ShaderNodeSeparateXYZ")
    height = nodes.new("ShaderNodeMapRange")
    height.inputs["From Min"].default_value = (HEIGHTS[0] - lo) / (hi - lo)
    height.inputs["From Max"].default_value = (HEIGHTS[1] - lo) / (hi - lo)
    t.links.new(coords.outputs["Generated"], split.inputs[0])
    t.links.new(split.outputs[2], height.inputs["Value"])
    t.links.new(height.outputs[0], ramp.inputs[0])

    stops = [(TONGUE_AT, pal.MOUTH_TONGUE), (INSIDE_AT, pal.MOUTH_INSIDE), (DEEP_AT, pal.MOUTH_DEEP)]
    r = ramp.color_ramp
    r.interpolation = "LINEAR"
    while len(r.elements) > 1:
        r.elements.remove(r.elements[-1])
    r.elements[0].position, r.elements[0].color = stops[0][0], pal.linear(stops[0][1])
    for position, colour in stops[1:]:
        r.elements.new(position).color = pal.linear(colour)

    tooth = nodes.new("ShaderNodeMath")
    tooth.operation = "GREATER_THAN"
    tooth.inputs[1].default_value = TEETH_ABOVE
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["B"].default_value = pal.linear(pal.MOUTH_TEETH)
    t.links.new(grey.outputs[0], tooth.inputs[0])
    t.links.new(tooth.outputs[0], mix.inputs["Factor"])
    t.links.new(ramp.outputs[0], mix.inputs["A"])
    t.links.new(mix.outputs["Result"], emit.inputs[0])
