"""Render front, side, 3/4 and top previews of each mesh on sky blue with EEVEE, plus a lineup."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import _common as c

VIEWS = {"front": (0, -1, 0), "side": (1, 0, 0), "threequarter": (1, -1.4, 0.6), "top": (0, 0, 1)}

p = c.parser(__doc__)
p.add_argument("--out", help="output folder (default: 'previews' next to the .blend)")
p.add_argument("--size", type=int, default=800, help="image size in pixels (default 800)")
args = c.parse(p)
objs, out = c.targets(args.objects), c.out_dir(args.out, "previews")
scene = bpy.context.scene

scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 32
scene.render.image_settings.file_format = "PNG"
scene.render.resolution_percentage = 100
scene.render.film_transparent = False
scene.render.use_compositing = scene.render.use_sequencer = False
scene.view_settings.view_transform = "Standard"  # keeps the hex colours true
scene.view_settings.look = "None"
scene.view_settings.exposure, scene.view_settings.gamma = 0, 1

# The camera sees flat sky blue, but the model is lit by soft white so its colours aren't tinted.
world = scene.world = bpy.data.worlds.new("PreviewWorld")
nt = world.node_tree
nt.nodes.clear()
sky, fill = nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeBackground")
sky.inputs[0].default_value = (*c.to_linear(c.hex_to_srgb("#6EC6FF")), 1)
fill.inputs[0].default_value = (1, 1, 1, 1)
fill.inputs[1].default_value = 0.5
ray, mix, end = (nt.nodes.new(f"ShaderNode{n}") for n in ("LightPath", "MixShader", "OutputWorld"))
nt.links.new(ray.outputs["Is Camera Ray"], mix.inputs[0])
nt.links.new(fill.outputs[0], mix.inputs[1])
nt.links.new(sky.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], end.inputs[0])

for o in scene.objects:
    o.hide_render = True
sun = bpy.data.objects.new("PreviewSun", bpy.data.lights.new("PreviewSun", "SUN"))
sun.data.energy, sun.data.angle = 1.6, math.radians(15)
sun.rotation_euler = (math.radians(45), 0, math.radians(35))
cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
cam.data.type = "ORTHO"
scene.collection.objects.link(sun)
scene.collection.objects.link(cam)
scene.camera = cam


def corners(o):
    return [o.matrix_world @ Vector(v) for v in o.bound_box]


def shoot(group, direction, name, width, height):
    scene.render.resolution_x, scene.render.resolution_y = width, height
    for o in group:
        o.hide_render = False
        for col in o.users_collection:
            col.hide_render = False
    pts = [v for o in group for v in corners(o)]
    rot = (-Vector(direction)).to_track_quat("-Z", "Y")
    local = [rot.inverted() @ v for v in pts]
    lo, hi = (Vector([f(v[i] for v in local) for i in range(3)]) for f in (min, max))
    depth, size = hi.z - lo.z, hi - lo
    # ortho_scale covers the longer image side
    cam.data.ortho_scale = 1.15 * max(size.x * max(1, height / width), size.y * max(1, width / height))
    cam.data.clip_end = depth * 3 + 10
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = rot
    mid = (lo + hi) / 2
    cam.location = rot @ Vector((mid.x, mid.y, hi.z + depth + 1))
    scene.render.filepath = os.path.join(out, name + ".png")
    with c.quiet():
        bpy.ops.render.render(write_still=True)
    for o in group:
        o.hide_render = True


for obj in objs:
    for view, direction in VIEWS.items():
        shoot([obj], direction, f"{bpy.path.clean_name(obj.name)}_{view}", args.size, args.size)

count = len(objs) * len(VIEWS)
if len(objs) > 1:
    x = 0
    for obj in sorted(objs, key=lambda o: o.dimensions.z):  # smallest to tallest, standing on one line
        pts = corners(obj)
        lo = Vector([min(v[i] for v in pts) for i in range(3)])
        hi = Vector([max(v[i] for v in pts) for i in range(3)])
        obj.matrix_world.translation += Vector((x - lo.x, -(lo.y + hi.y) / 2, -lo.z))
        x += (hi.x - lo.x) + 0.15 * max(o.dimensions.x for o in objs)
    bpy.context.view_layer.update()
    shoot(objs, VIEWS["front"], "lineup", args.size * 2, args.size)
    count += 1
print(f"Rendered {count} images to {out}")
