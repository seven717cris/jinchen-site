"""Editorial views of our sample shapes, separate from the in-context product views.
   python renders/studio_collection.py .cache/gallery 1600 20 floor
   python renders/studio_collection.py .cache/gallery 860 20 rail tube frame ring plate weld
"""
import math
import sys
from pathlib import Path
from math import cos, sin, radians, pi

import bpy
from mathutils import Vector, Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as jc


def view(sc, centre, span, az, el):
    az, el = radians(az), radians(el)
    out = Vector((cos(az) * cos(el), sin(az) * cos(el), sin(el)))
    cam = bpy.data.cameras.new("Product")
    cam.type = 'ORTHO'
    cam.ortho_scale = span
    eye = sc.camera = bpy.data.objects.new('View', cam)
    bpy.context.collection.objects.link(eye)
    eye.location = centre + out * 4
    eye.rotation_euler = (-out).to_track_quat('-Z', 'Y').to_euler()


def base(size, samples, floor):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module='cycles')
    sc = bpy.context.scene
    jc.cycles(samples, transparent=not floor)
    sc.cycles.max_bounces = 5
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 7
    sc.render.resolution_x = size
    sc.render.resolution_y = round(size * .65) if floor else size
    sc.render.resolution_percentage = 100
    sc.render.image_settings.color_depth = '8'
    sc.render.image_settings.compression = 15
    sc.view_settings.exposure = -.74
    world = sc.world = bpy.data.worlds.new('Cool studio')
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.24, .28, .36, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .62
    jc.STEEL = jc.plain('Steel', (.445, .46, .486), .255, .89)
    jc.WELD = jc.plain('Weld', (.348, .37, .403), .31, .88)
    jc.FEET.clear()
    centre = Vector((0, 0, .075))
    jc.softbox('Roof', (-.7, .4, 1.4), 2.8, (2.3, .75), 156, centre, (.865, .932, 1))
    jc.softbox('Soft strip', (1, .14, .45), 2.1, (.42, 2.4), 90, centre, (.86, .92, 1))
    jc.softbox('Key', (0, -1, .42), 2.1, (.44, 1.9), 93, centre)
    jc.softbox('Edge', (-.48, 1, -.12), 2, (.27, 2.24), 120, centre, (.84, .9, 1))
    jc.softbox('Low light', (-1, -.14, -.18), 2.5, (.32, 1.97), 118, centre)
    if not floor:
        jc.softbox('Skylight', (-.5, -1, .82), 2, (1.2, .22), 92, centre)
        jc.softbox('Broad strip', (.6, .18, -.9), 2.08, (.3, 2.9), 93, centre, (.91, .96, 1))
    return sc


def floor(sc):
    """The centre position is left clear for the draggable column and its linework."""
    bpy.ops.mesh.primitive_plane_add(size=14, location=(0, 0, -.0003))
    bpy.context.object.data.materials.append(jc.plain('Slate', (.178, .221, .325), .52, .12))
    jc.STEEL = jc.plain('Satin', (.295, .32, .36), .33, .89)
    span = 1.37
    az = radians(-37)
    right = Vector((-sin(az), cos(az), 0))
    back = Vector((-cos(az), -sin(az), 0))
    def place(x, y):
        return right * x + back * y * 2
    # At normal desktop ratio the column sits 69% across the composition.
    centre = place(-span * .195, -.018) + Vector((0, 0, .128))
    view(sc, centre, span, -37, 30)
    p = jc.PRODUCTS['base-embedded-plates']['parameters']
    w, h, t = p['plate']
    a, d = p['holes']
    def plates(x, y, count):
        pos = place(x, y) * 1000
        for i in range(count):
            jc.plate(w, h, t, jc.at(*pos.xy, i * (t+1)), [(u, v, d) for u in (-a, a) for v in (-a, a)], r=8)
    plates(-.81, .24, 5)
    plates(.47, .385, 3)
    for i in range(6):
        pos = place(-.273, .573) * 1000
        pos.x += (i-2.5) * 85
        jc.tube((pos.x, pos.y-368, 41), (pos.x, pos.y+368, 41), 82, 82, 6)
    pos = place(.702, -.295) * 1000
    for i in range(4):
        jc.tube((pos.x-455, pos.y+103*i, 48), (pos.x+455, pos.y+103*i, 48), 96, 96, 7)
    pos = place(-1.04, -.17) * 1000
    for i in range(3):
        jc.extrude(jc.circle(0, 0, 590, 168), 14, jc.at(*pos.xy, i*15),
                   [jc.circle(0, 0, 350, 144)] +
                   [jc.circle(240*cos(j*pi/4), 240*sin(j*pi/4), 33) for j in range(8)], bevel=1)


def detail(sc, name):
    if name == 'rail':
        # Open profiles, seen down the run.
        for i in range(-3, 4):
            jc.extrude([(-40, 0), (40, 0), (40, 70), (19, 70), (19, 64), (34, 64),
                        (34, 6), (-34, 6), (-34, 64), (-19, 64), (-19, 70), (-40, 70)],
                       770, jc.at(92*i, 0, 0, rx=90), bevel=1)
        view(sc, Vector((0, -.19, .056)), .55, -129, 32)
    elif name == 'tube':
        for i in range(-3, 4):
            jc.extrude(jc.circle(0, 0, 86, 96), 760, jc.at(i * 92, 0, 0, rx=-90),
                       [jc.circle(0, 0, 74, 96)], bevel=1.15)
        view(sc, Vector((.075, .225, .045)), .52, -45, 27)
    elif name == 'frame':
        for y in (-130, 130):
            jc.tube((-320, y, 60), (320, y, 60), 100, 120, 6)
        for x in (-235, 0, 235):
            jc.tube((x, -80, 60), (x, 80, 60), 70, 120, 6)
        for x in (-235, 235):
            for y in (-130, 130):
                jc.tube((x, y, -130), (x, y, 0), 80, 80, 5, up=(0, 1, 0))
                jc.plate(160, 160, 15, jc.at(x, y, -145), [(a, b, 16) for a in (-58, 58) for b in (-58, 58)], r=6)
        view(sc, Vector((-.084, .042, .069)), .58, -132, 28)
    elif name == 'ring':
        jc.anchor_cage(jc.PRODUCTS['anchor-bolt-cages']['parameters'])
        view(sc, Vector((0, 0, .756)), .673, -68, 34)
    elif name == 'plate':
        jc.base_plate(jc.PRODUCTS['base-embedded-plates']['parameters'])
        view(sc, Vector((0, 0, .193)), .605, -121, 29)
    elif name == 'weld':
        # Detail of the base, gussets and tube used in our welded saddle sketch.
        jc.plate(450, 310, 22, jc.at(), [(x, y, 25) for x in (-186, 186) for y in (-115, 115)], r=12)
        for x in (-122, 122):
            outline = [(-127, 0), (127, 0), (127, 42), (83, 202)]
            outline += [(86*cos(i*pi/48), 179+86*sin(i*pi/48)) for i in range(5,44)]
            outline.append((-127, 42))
            jc.extrude(outline, 22, jc.at(x-11, 0, 22, rx=90, rz=90), [jc.circle(0, 179, 108)], bevel=2)
            for delta in (-1, 1):
                jc.gusset((x+delta*11, 0, 22), 0 if delta>0 else 180, 82, 110, 14)
                jc.weld([(x+delta*11,-121,22),(x+delta*11,121,22)], 7, legs=((delta,0,0),(0,0,1)))
        jc.extrude(jc.circle(0, 0, 106, 100), 366, jc.at(-183, 0, 201, ry=90), [jc.circle(0, 0, 88, 96)], bevel=1.5)
        view(sc, Vector((0, 0, .151)), .564, -36, 25)
    elif name == 'single':
        jc.plate(315, 325, 27, jc.at(-13.5, 0, 0, ry=90) @ Matrix.Rotation(radians(43), 4, "Z"),
                 [(x,y,44) for x in (-98,98) for y in (-98,98)], r=31)
        view(sc, Vector((0,0,0)), .49, -49, 12)
    elif name == 'stack':
        for i in range(5):
            jc.plate(315, 325, 27, jc.at(i*78-169, 0, 0, ry=90) @ Matrix.Rotation(radians(43), 4, "Z"),
                     [(x, y, 44) for x in (-98, 98) for y in (-98, 98)], r=31)
        view(sc, Vector((0, 0, 0)), .68, -49, 12)
    elif name == 'post':
        jc.extrude(jc.circle(0,0,138,144), 630, jc.at(), [jc.circle(0,0,116,144)], bevel=1.3)
        view(sc, Vector((0, 0, .45)), .44, -78, 16)
    else:
        raise ValueError(name)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    folder = Path(args[0])
    folder.mkdir(exist_ok=True, parents=True)
    for key in args[3:]:
        sc = base(int(args[1]), int(args[2]), key == 'floor')
        if key == 'floor':
            floor(sc)
        else:
            detail(sc, key)
        sc.render.filepath = str((folder / f'{key}.png').resolve())
        bpy.ops.render.render(write_still=True)
