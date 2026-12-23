"""One short assembly study from the product page's eight-bolt example.

Render off the web server with bpy 5 or Blender:
  python renders/cage_motion.py .cache/cage 640 8 0 95

The last two arguments select an inclusive range, so a render can be resumed.
At 24 fps the 96 frames play once in four seconds. This is an illustration,
not a procedure for assembling a customer's parts.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as jc  # noqa: E402

MODEL = jc.PRODUCTS["anchor-bolt-cages"]["parameters"]


def build():
    # Keep every part of the existing assembly, including the actual thread pitch.
    jc.STEEL = jc.plain("Steel", (.33, .36, .41), .32, .9)
    jc.WELD = jc.plain("Weld", (.28, .3, .34), .36, .83)
    jc.anchor_cage(MODEL)
    bpy.context.view_layer.update()
    moving = []
    z0 = (MODEL["bolt_length"] - 130) * jc.MM
    t = MODEL["ring_thickness"] * jc.MM
    for obj in bpy.context.scene.objects:
        box = [obj.matrix_world @ Vector(pt) for pt in obj.bound_box]
        lo, hi = min(p.z for p in box), max(p.z for p in box)
        centre = (box[0] + box[6]) * .5
        if abs(lo - z0) < .0002 and abs(hi - z0 - t) < .0002:
            group = "template"
        elif lo >= z0 + t - .0002 and hi < .835:
            group = "washer" if hi - lo < .01 else "nut"
        else:
            continue
        moving.append((obj, obj.matrix_world.copy(), group, centre))
    assert len(moving) == 1 + MODEL["bolts"] * 2, len(moving)
    return moving


def setup(width, samples):
    sc = bpy.context.scene
    jc.cycles(samples, transparent=True)
    sc.cycles.max_bounces = 3
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = True
    sc.cycles.use_light_tree = True
    sc.view_settings.exposure = -.58
    sc.render.use_persistent_data = True
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 7
    sc.render.resolution_x = sc.render.resolution_y = width
    sc.render.resolution_percentage = 100
    sc.render.image_settings.color_depth = "8"
    sc.render.image_settings.compression = 12
    world = sc.world = bpy.data.worlds.new("Studio")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.135, .17, .23, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .42
    target = Vector((0, 0, .45))
    jc.softbox("Roof", (-.78, .46, 1.45), 2.3, (1.6, .8), 129, target, (.92, .96, 1))
    jc.softbox("Soft strip", (1, .1, .4), 1.6, (.32, 2.3), 66, target, (.84, .91, 1))
    jc.softbox("Key", (-.2, -1, 0), 1.9, (.48, 2.3), 94, target)
    jc.softbox("Edge", (-.5, 1, .12), 1.8, (.35, 2.4), 89, target, (.75, .84, 1))
    jc.softbox("Left edge", (-1, .1, .34), 1.8, (.28, 1.9), 53, target)
    # A floating exploded diagram has no scenery or contact plane.
    camera = bpy.data.cameras.new("Orthographic")
    camera.type = "ORTHO"
    sc.camera = bpy.data.objects.new("View", camera)
    bpy.context.collection.objects.link(sc.camera)
    return sc


def sweep(frame, first, last):
    t = min(1, max(0, (frame - first) / (last - first)))
    return t ** 3 * (t * (t * 6 - 15) + 10)


def pose(sc, moving, frame):
    turn = sweep(frame, 0, 95)
    settle = sweep(frame, 5, 89)
    el = math.radians(37 - turn * 13)
    az = math.radians(-88 + turn * 57)
    gaze = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
    sc.camera.location = Vector((0, 0, .55 - .1 * settle)) + gaze * 3
    sc.camera.rotation_euler = (-gaze).to_track_quat("-Z", "Y").to_euler()
    sc.camera.data.ortho_scale = 1.34 - .18 * settle
    travel = {
        'template': .17 * (1 - sweep(frame, 3, 52)),
        'washer': .233 * (1 - sweep(frame, 18, 65)),
        'nut': .283 * (1 - sweep(frame, 31, 86)),
    }
    for obj, base, group, centre in moving:
        dz = travel[group]
        matrix = Matrix.Translation((0, 0, dz))
        if group == 'nut':
            engaged = min(dz, .9 - .7882)
            angle = 2 * math.pi * engaged / (MODEL['thread_pitch'] * jc.MM)
            matrix = matrix @ Matrix.Translation(centre) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Translation(-centre)
        obj.matrix_world = matrix @ base


def main(folder, width, samples, start, end):
    folder.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    moving = build()
    sc = setup(width, samples)
    for frame in range(start, end + 1):
        pose(sc, moving, frame)
        sc.render.filepath = str((folder / f"cage-{frame:03}.png").resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    main(Path(args[0]), *map(int, args[1:]))
