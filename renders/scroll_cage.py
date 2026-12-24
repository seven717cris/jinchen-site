"""Split the original eight-bolt cage into one still and a true 3D nut turntable.

    python renders/scroll_cage.py .cache/fasten shell 1408 28
    python renders/scroll_cage.py .cache/fasten shell 688 16 1
    python renders/scroll_cage.py .cache/fasten turn 224 20 0 143

All layers share an orthographic view. Shaft holdout keeps the steel thread in
front of the back of each nut, even when scrubbing backward. The exported
centres are measured on the source assembly, never eyeballed in CSS.
"""
import json
from math import cos, pi, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cage_motion as cage
import scene as jc

P = cage.MODEL
AZ, EL = radians(-67.5), radians(31)
AXIS = Vector((cos(AZ) * cos(EL), sin(AZ) * cos(EL), sin(EL)))
CENTRE = Vector((0, 0, .45))
WIDTH = .64
TILE = .060
LIFT = .081
TURNS = 144


def camera(sc, centre, width, ratio):
    sc.render.resolution_y = round(sc.render.resolution_x * ratio)
    sc.camera.location = centre + AXIS * 3
    sc.camera.rotation_euler = (-AXIS).to_track_quat("-Z", "Y").to_euler()
    sc.camera.data.ortho_scale = width * ratio
    bpy.context.view_layer.update()


def still(sc, path):
    sc.render.filepath = str(path.resolve())
    bpy.ops.render.render(write_still=True)


def studio(size, samples):
    sc = cage.setup(size, samples)
    sc.view_settings.exposure = -.84
    sc.cycles.max_bounces = 4
    sc.cycles.use_adaptive_sampling = True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.055, .073, .12, 1)
    jc.softbox('Strip', (.6, .18, .72), 2.08, (.21, 2.15), 98, CENTRE, (.88, .94, 1))
    jc.softbox('Lower', (-.72, -.42, -.64), 1.6, (.45, 2.05), 69, CENTRE, (.75, .82, 1))
    return sc


def shell(folder, size, samples, locked=0):
    parts = cage.build()
    sc = studio(size, samples)
    camera(sc, CENTRE, WIDTH, 1.75)
    centres = []
    for obj, base, group, centre in parts:
        if group != 'nut':
            continue
        obj.hide_render = not locked
        p = world_to_camera_view(sc, sc.camera, centre)
        centres.append([round(p.x, 7), round((1 - p.y) * 1.75, 7)])
    assert len(centres) == P['bolts']
    centres.sort(key=lambda point: point[1])
    data = dict(points=centres, travel=LIFT * cos(EL) / WIDTH, tile=TILE / WIDTH,
                washer=(P['bolt_diameter'] * .41 * jc.MM * cos(EL)) / WIDTH,
                frames=TURNS)
    if locked:
        still(sc, folder / 'locked.png')
        return
    (folder / 'projection.json').write_text(json.dumps(data, indent=2) + '\n')
    still(sc, folder / 'body.png')


def turn(folder, size, samples, first=0, last=TURNS-1):
    sc = studio(size, samples)
    d = P['bolt_diameter']
    h = d * .82
    at = Vector((0, 0, .83))
    camera(sc, at, TILE, 1)
    # Slightly polished flats catch the studio strips as they pass.
    steel = jc.plain("Steel", (.365, .38, .41), .258, .92)
    nut = jc.add_mesh(jc.hex_nut(d * 1.55, h, d * .92), jc.at(0, 0, -h/2), steel, 35, fix_normals=True)
    bevel = nut.modifiers.new('Eased corners', 'BEVEL')
    bevel.width, bevel.segments, bevel.angle_limit = .00036, 3, radians(28)
    bevel.harden_normals = True
    # A single dark blue witness stripe on one flat and on the top makes
    # the turn unambiguous even when consecutive flats catch the same light.
    ink = jc.plain('Mark', (.014, .074, .20), .28, .42)
    mark = jc.extrude(jc.rect(3.6, 6), .06, jc.at(0, -18.6, h/2-.025), bevel=.02, material=ink)
    side = jc.extrude(jc.rect(3.6, .1), h-5.2, jc.at(0, -d*.775, -h/2+2.6), bevel=.02, material=ink)
    parts = [(o, o.matrix_world.copy()) for o in (nut, mark, side)]
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=.01465, depth=.23, location=at)
    rod = bpy.context.object
    rod.data.materials.append(steel)
    rod.is_holdout = True
    for frame in range(first, last + 1):
        # Viewed from the top, advancing clockwise tightens a right-hand nut.
        spin = Matrix.Translation(at) @ Matrix.Rotation(AZ + pi / 2 - 2*pi*frame / TURNS, 4, 'Z')
        for obj, local in parts:
            obj.matrix_world = spin @ local
        still(sc, folder / f'turn-{frame:03}.png')


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    path = Path(args[0])
    path.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module='cycles')
    {'shell': shell, 'turn': turn}[args[1]](path, *map(int, args[2:]))
