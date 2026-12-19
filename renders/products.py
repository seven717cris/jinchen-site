"""Our own example designs, as plain numbers (mm). Read by scene.py and build.py.

Every shape and proportion here is our own, drawn from common practice for this
kind of part. Nothing comes from a customer's drawing, sample or product
(AGENTS.md red lines 2, 3 and 6). Nothing here can be stood or walked on, and
there is no scaffold, guardrail, ladder or platform part. The numbers only set
the proportions of a picture: they are not a specification and never go on the
site.
"""

# Real places behind the products: CC0 HDRIs from Poly Haven, used as the
# visible background and the light. Each was looked at in full before use; the
# camera only faces the part listed under "faces" (column of the panorama, in
# degrees from its left edge), which shows none of the excluded products
# (ladders, scaffold, guardrails, platforms, stairs, temporary fences), no one
# who could be recognized, no number plates and no brands.
HDRIS = {
    "hausdorf_meadow": {
        "name": "Hausdorf Meadow",
        "author": "Grzegorz Wronkowski",
        "source": "https://polyhaven.com/a/hausdorf_meadow",
        "file": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/8k/hausdorf_meadow_8k.hdr",
        "md5": "311621f3cb43bdc9518e0edd8cec6ac5",
        "license": "CC0 1.0 (public domain), Poly Haven",
        "faces": [98, 152],
        "checked": "Whole panorama looked at: houses, parked cars, a fence and a power pylon lie between 180 and 360 degrees and are never in frame. The part used (98-152 degrees) shows only grass, bare trees and overcast sky; rendered picture checked at full size: no ladders, scaffold, guardrails, platforms, stairs or temporary fences, no people, number plates or brands.",
        "checkedOn": "2026-12-18",
    },
    "overcast_industrial_courtyard": {
        "name": "Overcast Industrial Courtyard",
        "author": "Grzegorz Wronkowski",
        "source": "https://polyhaven.com/a/overcast_industrial_courtyard",
        "file": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/8k/overcast_industrial_courtyard_8k.hdr",
        "md5": "25847d1eb3f83c5a13697d7aaa71ae26",
        "license": "CC0 1.0 (public domain), Poly Haven",
        "faces": [14, 58],
        "checked": "Whole panorama looked at: a traffic cone near 8 degrees, crowd barriers at 69-80, outside stairs with railings at 80-100, a lattice tower at 135-150 and a mesh fence at 180-270 are never in frame. The part used (14-58 degrees) shows clean concrete paving and the plain wall of an industrial hall with a downpipe; rendered picture checked at full size: no ladders, scaffold, guardrails, platforms, stairs or temporary fences, no people, number plates or brands.",
        "checkedOn": "2026-12-18",
    },
    "rooftop_day": {
        "name": "Rooftop Day",
        "author": "Greg Zaal",
        "source": "https://polyhaven.com/a/rooftop_day",
        "file": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/8k/rooftop_day_8k.hdr",
        "md5": "063b4ffc6731008ba124a6d6f92b5766",
        "license": "CC0 1.0 (public domain), Poly Haven",
        "faces": [15, 59],
        "checked": "Whole panorama looked at: a car with a readable number plate (265-277 degrees), a person and another car (200-206), glass balustrades at the roof edge and painted lettering (315-334) are never in frame; the camera is tilted down so the roof edge stays out of the picture. The part used (15-59 degrees) shows only the concrete roof deck with painted lines and shadows; rendered picture checked at full size: no ladders, scaffold, guardrails, platforms, stairs or temporary fences, no people, number plates or brands.",
        "checkedOn": "2026-12-18",
    },
    "construction_yard": {
        "name": "Construction Yard",
        "author": "Sergej Majboroda",
        "source": "https://polyhaven.com/a/construction_yard",
        "file": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/8k/construction_yard_8k.hdr",
        "md5": "51610a28e9ca3a0ee0eddf27de1a1724",
        "license": "CC0 1.0 (public domain), Poly Haven",
        "faces": [140, 180],
        "checked": "Whole panorama looked at: people by a door (115-125 degrees), a church and crosses (0-15 and 300-360), a shop sign (about 50), cars (190-205), a gate with an icon (about 240) and a fence are never in frame; the camera stands close, so the building and its entrance railings stay above the picture. The part used (140-180 degrees) shows a swept concrete slab, a low concrete edge and a pallet of blocks; rendered picture checked at full size: no ladders, scaffold, guardrails, platforms, stairs or temporary fences, no people, number plates or brands.",
        "checkedOn": "2026-12-18",
    },
    "empty_warehouse_01": {
        "name": "Empty Warehouse 01",
        "author": "Sergej Majboroda",
        "source": "https://polyhaven.com/a/empty_warehouse_01",
        "file": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/8k/empty_warehouse_01_8k.hdr",
        "md5": "e9b9598e7152834f4682a8f1aaf06af9",
        "license": "CC0 1.0 (public domain), Poly Haven",
        "faces": [302, 342],
        "checked": "Whole panorama looked at: a ramp structure at 190-250 degrees is never in frame. The part used (302-342 degrees) shows only the concrete floor of the empty hall; rendered picture checked at full size: no ladders, scaffold, guardrails, platforms, stairs or temporary fences, no people, number plates or brands.",
        "checkedOn": "2026-12-18",
    },
}

PRODUCTS = {
    "solar-ground-mount": {
        "title": "Solar ground-mount structure",
        "alt": "3D rendering of a solar ground-mount structure: posts, sloping rafters, braces and purlins, with panels on one side",
        "size": 5.5,
        "view": {"azimuth": -52, "elevation": 17, "lens": 70},
        # Outdoors: camera at eye height on the ground, a normal lens.
        "scene": {"hdri": "hausdorf_meadow", "eye": 1600, "lens": 35, "azimuth": 125, "zinc": 0.64, "ground": "grass", "pier": 120},
        "parameters": {
            "frames": 3,
            "frame_spacing": 2300,
            "depth": 2300,
            "tilt_degrees": 24,
            "front_post_height": 750,
            "post": [100, 100, 5],
            "rafter": [100, 60, 5],
            "brace": [60, 60, 4],
            "purlin": [110, 50, 18, 4],
            "purlins": 4,
            "base_plate": [240, 240, 16],
            "panel": [1050, 1700, 35],
            "panel_columns": 5,
        },
    },
    "pipe-supports-racks": {
        "title": "Pipe support and pipe rack",
        "alt": "3D rendering of an H-shaped pipe support and a portal pipe rack carrying the same two pipes",
        "size": 2.4,
        "view": {"azimuth": -40, "elevation": 19, "lens": 75},
        "scene": {"hdri": "overcast_industrial_courtyard", "eye": 1600, "lens": 45, "azimuth": -40, "zinc": 0.7, "ground": "paving", "pier": 120},
        "parameters": {
            "beam_top": 1250,
            "width": 1150,
            "h_column_above_beam": 330,
            "column": [100, 100, 6],
            "beam": [100, 100, 6],
            "frame_spacing": 1500,
            "base_plate": [240, 240, 16],
            "gusset": [90, 90, 8],
            "pipes": [[-210, 219], [190, 168]],
            "pipe_overhang": 420,
        },
    },
    "rooftop-equipment-supports": {
        "title": "Rooftop equipment support",
        "alt": "3D rendering of an open rectangular base frame of square tube on six short legs with drilled base plates",
        "size": 2.4,
        "view": {"azimuth": -48, "elevation": 26, "lens": 75},
        "scene": {"hdri": "rooftop_day", "eye": 1600, "lens": 45, "azimuth": -48, "zinc": 0.72, "ground": "concrete", "pier": 120, "drop": 450,
                  "concrete": 0.085, "dirt": [0.055, 0.052, 0.046], "dust": [0.085, 0.08, 0.072], "dusty": 0.45},
        "parameters": {
            "length": 2400,
            "width": 1200,
            "leg_height": 320,
            "tube": [100, 100, 5],
            "cross_member": [80, 80, 5],
            "base_plate": [220, 220, 14],
            "gusset": [80, 80, 8],
            "mounting_plate": [150, 100, 12],
        },
    },
    "anchor-bolt-cages": {
        "title": "Anchor bolt cage",
        "alt": "3D rendering of an anchor bolt cage: eight bolts between a lower ring plate and an upper template, with two tie rings",
        "size": 0.9,
        "view": {"azimuth": -35, "elevation": 20, "lens": 80},
        "scene": {"hdri": "construction_yard", "eye": 1600, "lens": 50, "azimuth": -35, "zinc": 0.72, "ground": "concrete", "pad": 100, "pad_size": 800, "margin": 1.06},
        "parameters": {
            "bolts": 8,
            "bolt_diameter": 30,
            "bolt_length": 900,
            "thread_length": 170,
            "thread_pitch": 3.5,
            "bolt_circle": 480,
            "ring_outer": 590,
            "ring_inner": 350,
            "ring_thickness": 14,
            "tie_rings": [0.36, 0.66],
            "tie_bar": 12,
        },
    },
    "base-embedded-plates": {
        "title": "Column base plate",
        "alt": "3D rendering of a column base plate with four holes, a short length of H-section column and welded stiffeners",
        "size": 0.45,
        "view": {"azimuth": -38, "elevation": 27, "lens": 80},
        "scene": {"hdri": "empty_warehouse_01", "eye": 1600, "lens": 50, "azimuth": -38, "zinc": 0.9, "ground": "concrete", "pier": 150, "pier_margin": 100},
        "parameters": {
            "plate": [440, 440, 28],
            "holes": [160, 34],
            "column": [200, 200, 9, 15, 13],
            "column_height": 330,
            "stiffener_height": 150,
            "stiffener_thickness": 12,
            "flange_stiffener_offset": 55,
        },
    },
}
