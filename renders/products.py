"""Our own example designs, as plain numbers (mm). Read by scene.py and build.py.

Every shape and proportion here is our own, drawn from common practice for this
kind of part. Nothing comes from a customer's drawing, sample or product
(AGENTS.md red lines 2, 3 and 6). Nothing here can be stood or walked on, and
there is no scaffold, guardrail, ladder or platform part. The numbers only set
the proportions of a picture: they are not a specification and never go on the
site.
"""

PRODUCTS = {
    "solar-ground-mount": {
        "title": "Solar ground-mount structure",
        "alt": "3D rendering of a solar ground-mount structure: posts, sloping rafters, braces and purlins, with panels on one side",
        "size": 5.5,
        "view": {"azimuth": -52, "elevation": 17, "lens": 70},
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
            "panel_columns": 3,
        },
    },
    "pipe-supports-racks": {
        "title": "Pipe support and pipe rack",
        "alt": "3D rendering of an H-shaped pipe support and a portal pipe rack carrying the same two pipes",
        "size": 2.4,
        "view": {"azimuth": -40, "elevation": 19, "lens": 75},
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
