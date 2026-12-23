"""Homepage study of the column base. Offline only, using the existing part geometry.

With Blender 5 and Cycles (or bpy), run
    python renders/column_study.py .cache/column 1800 48
    python renders/column_study.py .cache/column 1800 48 detail
Width is in pixels. A quick lighting check can use 720 4 instead.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as jc  # noqa: E402
from column_drawing import draw  # noqa: E402

PART = jc.PRODUCTS["base-embedded-plates"]
CENTRE = Vector((0, 0, .128))
AZIMUTH, ELEVATION = -37, 30
SPAN = .755


def assembly():
    jc.STEEL = jc.galvanized("Zinc", PART["size"], .30, .88, -.16)
    jc.WELD = jc.galvanized("Weld", PART["size"], .265, .38, -.13)
    jc.FEET.clear()
    jc.base_plate(PART["parameters"])
    foot = jc.FEET[0]
    d, pitch = 30, 3.5
    height = foot["t"] + d * (.14 + .82 + .12) + 2.5 * pitch
    for x, y, _ in foot["holes"]:
        jc.stud(x, y, 0, height, d, pitch, height)
        jc.nut(x, y, foot["t"], d)


def studio(width, samples):
    scene = bpy.context.scene
    jc.cycles(samples, transparent=True)
    scene.view_settings.exposure = -.75
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * .85)
    scene.render.resolution_percentage = 100
    world = bpy.data.worlds.new("Reflector")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.042, .064, .12, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .5
    jc.softbox("High window", (-1, .3, 1.42), 1.5, (1.15, .9), 38, CENTRE, (.84, .92, 1))
    jc.softbox("Rim", (-.45, 1, .34), 1.1, (.3, 1.1), 34, CENTRE, (.77, .87, 1))
    jc.softbox("Key", (-.19, -1, .14), 1.4, (.3, 1.6), 7, CENTRE, (.83, .91, 1))
    jc.softbox("Strip", (1, .34, .32), 1.3, (.22, 1.4), 33, CENTRE, (.84, .92, 1))
    jc.softbox("Top edge", (.2, .5, 1), 1.1, (1.7, .2), 32, CENTRE)
    jc.softbox("Edge accent", (-1, 0, -.44), 1.45, (.09, 1.2), 28, CENTRE, (.74, .84, 1))
    bpy.ops.mesh.primitive_plane_add(size=25, location=(0, 0, -.00005))
    floor = bpy.context.object
    floor.is_shadow_catcher = True
    camera = bpy.data.cameras.new("Axonometric")
    camera.type = "ORTHO"
    camera.ortho_scale = SPAN
    scene.camera = view = bpy.data.objects.new("View", camera)
    bpy.context.collection.objects.link(view)
    az, el = math.radians(AZIMUTH), math.radians(ELEVATION)
    direction = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
    view.location = CENTRE + direction * 2.0
    view.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    return scene


def detail_view(scene, width):
    """A tighter second camera on the anchor at the front corner."""
    view = scene.camera
    target = Vector((.147, -.154, .061))
    eye = Vector((.64, -.77, .32)).normalized()
    view.data.type = "PERSP"
    view.data.lens = 74
    view.data.dof.use_dof = True
    view.data.dof.focus_distance = .532
    view.data.dof.aperture_fstop = 10
    view.location = target + eye * .55
    view.rotation_euler = (-eye).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_y = round(width * .75)
    scene.render.film_transparent = False
    scene.view_settings.exposure = -1.1
    scene.render.image_settings.color_mode = "RGB"
    jc.softbox("Grazing strip", (.2, .56, .11), .58, (.04, .48), 6, target, (.75, .86, 1))
    bpy.context.view_layer.update()


def main(folder, width, samples, detail=False):
    folder.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    assembly()
    scene = studio(width, samples)
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 8
    if detail:
        detail_view(scene, width)
    else:
        draw(scene, PART["parameters"], folder)
    if not samples:
        return
    scene.render.filepath = str((folder / ("detail.png" if detail else "column.png")).resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    main(Path(args[0]), int(args[1]), int(args[2]), "detail" in args[3:])
