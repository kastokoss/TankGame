"""Build the Tank Arena low-poly tanks and export the same meshes for WebGL.

Run with Blender 5.x:
  blender --background --factory-startup --python create_tank_models.py
"""

import bpy
import bmesh
import json
import math
import os
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
GAME_EXPORT = os.path.join(ROOT, "tank-model.js")
BLEND_FILE = os.path.join(ROOT, "TankArena.blend")
PREVIEW_FILE = os.path.join(ROOT, "tank-preview.png")

VARIANTS = [
    {"id": "scout", "label": "РАЗВЕДЧИК", "x": -5.3, "width": .88, "length": 1.30, "hull_top": .68, "wheels": 4, "turret_w": .37, "turret_l": .54, "turret_h": .27, "gun": .93, "gun_r": .052, "pivot": .73, "track_r": .17, "accent": "#b3c18b"},
    {"id": "medium", "label": "УНИВЕРСАЛ", "x": -1.8, "width": 1.08, "length": 1.52, "hull_top": .76, "wheels": 5, "turret_w": .43, "turret_l": .63, "turret_h": .30, "gun": 1.10, "gun_r": .064, "pivot": .80, "track_r": .19, "accent": "#c5c598"},
    {"id": "heavy", "label": "ТЯЖЁЛЫЙ", "x": 1.8, "width": 1.27, "length": 1.70, "hull_top": .82, "wheels": 6, "turret_w": .50, "turret_l": .70, "turret_h": .34, "gun": .98, "gun_r": .085, "pivot": .84, "track_r": .21, "accent": "#b4b8aa"},
    {"id": "sniper", "label": "СНАЙПЕР", "x": 5.3, "width": .98, "length": 1.55, "hull_top": .66, "wheels": 5, "turret_w": .40, "turret_l": .57, "turret_h": .27, "gun": 1.43, "gun_r": .055, "pivot": .70, "track_r": .18, "accent": "#9baeb7"},
]

PALETTE = {
    "track": "#28312d", "tread": "#46504a", "wheel": "#59645c",
    "hub": "#8a9585", "shadow": "#37433c", "steel": "#727e70",
    "light": "#b9c3a0", "glass": "#526c67", "gold": "#d2b961",
    "exhaust": "#454d48",
}
MATERIALS = {}


def rgba(value):
    return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))


def material(name, color, metallic=0.0, roughness=.72, dynamic=False):
    key = (name, color, dynamic)
    if key in MATERIALS:
        return MATERIALS[key]
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgba(color), 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgba(color), 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    mat["game_color"] = color
    mat["game_dynamic"] = dynamic
    MATERIALS[key] = mat
    return mat


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for data in bpy.data.meshes:
        if data.users == 0:
            bpy.data.meshes.remove(data)


def make_empty(name, location, parent=None, display="PLAIN_AXES", size=.14):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.empty_display_type = display
    obj.empty_display_size = size
    obj.location = location
    if parent:
        obj.parent = parent
    return obj


def set_parent_world(obj, parent):
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_world = world


def mark_game(obj, variant, role, mat):
    obj["game_variant"] = variant
    obj["game_role"] = role
    obj["game_color"] = mat.get("game_color", "#ffffff")
    obj["game_dynamic"] = bool(mat.get("game_dynamic", False))
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if obj.type == "MESH":
        for poly in obj.data.polygons:
            poly.use_smooth = False


def apply_bevel(obj, width=.018, segments=1):
    if width <= 0:
        return
    bevel = obj.modifiers.new("Crisp armor edge", "BEVEL")
    bevel.width = width
    bevel.segments = segments
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(28)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    obj.select_set(False)


def local_to_world(pivot, loc):
    return pivot.matrix_world @ Vector(loc)


def box(name, variant, role, pivot, loc, dims, mat, bevel=.018, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=local_to_world(pivot, loc))
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    obj.rotation_euler = rotation
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    apply_bevel(obj, bevel)
    set_parent_world(obj, pivot)
    mark_game(obj, variant, role, mat)
    return obj


def cylinder(name, variant, role, pivot, loc, radius, depth, mat, axis="Z", vertices=16, bevel=.007):
    rot = (0, math.pi / 2, 0) if axis == "X" else ((math.pi / 2, 0, 0) if axis == "Y" else (0, 0, 0))
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=local_to_world(pivot, loc), rotation=rot)
    obj = bpy.context.object
    obj.name = name
    apply_bevel(obj, bevel)
    set_parent_world(obj, pivot)
    mark_game(obj, variant, role, mat)
    return obj


def cone(name, variant, role, pivot, loc, base_radius, tip_radius, depth, mat, vertices=16):
    # Blender's cone axis is local Z; rotated to point along the tank's forward (-Y).
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=base_radius, radius2=tip_radius,
                                    depth=depth, location=local_to_world(pivot, loc),
                                    rotation=(math.pi / 2, 0, 0))
    obj = bpy.context.object
    obj.name = name
    apply_bevel(obj, .006)
    set_parent_world(obj, pivot)
    mark_game(obj, variant, role, mat)
    return obj


def custom_mesh(name, variant, role, pivot, vertices, faces, mat):
    mesh = bpy.data.meshes.new(name + " mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = pivot
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.location = (0, 0, 0)
    mark_game(obj, variant, role, mat)
    return obj


def hull_mesh(variant, pivot, spec, primary):
    w, length, top = spec["width"], spec["length"], spec["hull_top"]
    # Faceted lower hull, raised deck, and sloped glacis are one clean mesh.
    xlo, xhi = w * .39, w * .51
    yf, yr = -length * .47, length * .46
    yft, yrt = -length * .28, length * .25
    z0, zside = .19, top * .64
    zroof = top
    verts = [
        (-xlo, yf, z0), (xlo, yf, z0), (xlo, yr, z0), (-xlo, yr, z0),
        (-xhi, yf * .88, zside), (xhi, yf * .88, zside), (xhi, yr * .86, zside), (-xhi, yr * .86, zside),
        (-xlo, yft, zroof), (xlo, yft, zroof), (xlo, yrt, zroof), (-xlo, yrt, zroof),
    ]
    faces = [
        (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0),
        (4, 8, 9, 5), (5, 9, 10, 6), (6, 10, 11, 7), (7, 11, 8, 4),
        (8, 11, 10, 9), (0, 1, 2, 3),
    ]
    custom_mesh(spec["id"].title() + " angular hull", spec["id"], "hull", pivot, verts, faces, primary)


def track_mesh(variant, pivot, side, length, radius, xcenter, track_width, mat):
    # A closed capsule belt around the idler/sprocket ends.
    half_straight = max(.27, length * .37)
    segments = 12
    profile = []
    # Front and rear half-circles in the Y/Z plane (tank nose is negative Y).
    for i in range(segments + 1):
        a = math.pi / 2 + i * math.pi / segments
        profile.append((-half_straight + radius * math.cos(a), .28 + radius * math.sin(a)))
    for i in range(segments + 1):
        a = -math.pi / 2 + i * math.pi / segments
        profile.append((half_straight + radius * math.cos(a), .28 + radius * math.sin(a)))
    vertices = []
    for x in (xcenter - track_width / 2, xcenter + track_width / 2):
        vertices.extend((x, y, z) for y, z in profile)
    n = len(profile)
    faces = []
    faces.append(tuple(range(n - 1, -1, -1)))
    faces.append(tuple(range(n, 2 * n)))
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    custom_mesh(spec_name(variant) + (" left track belt" if side < 0 else " right track belt"), variant, "hull", pivot, vertices, faces, mat)


def spec_name(variant):
    return variant.title()


def track_pad_positions(length, radius):
    a = max(.27, length * .37)
    points = []
    # Upper and lower straight runs.
    count = 8 if length < 1.5 else 10
    for i in range(count):
        y = -a + (2 * a) * (i + .5) / count
        points.append((y, .28 + radius, 0))
        points.append((y, .28 - radius, math.pi))
    # Rounded front and rear runs.
    for center, start in ((-a, math.pi / 2), (a, -math.pi / 2)):
        for i in range(5):
            theta = start + math.pi * (i + .5) / 5
            y = center + radius * math.cos(theta)
            z = .28 + radius * math.sin(theta)
            angle = math.atan2(math.cos(theta), -math.sin(theta))
            points.append((y, z, angle))
    return points


def build_tank(spec, root_collection):
    variant = spec["id"]
    stage_x = spec["x"]
    primary = material(variant.title() + " primary armor", spec["accent"], metallic=.08, dynamic=True)
    secondary = material("Edge armor", "#6e7c68", metallic=.12)
    mats = {key: material(key.title(), color, metallic=.15 if key in ("wheel", "hub", "steel") else .04)
            for key, color in PALETTE.items()}
    hull_pivot = make_empty(variant.title() + " · hull pivot", (stage_x, 0, 0), display="CUBE", size=.05)
    turret_pivot = make_empty(variant.title() + " · rotating turret", (stage_x, 0, spec["pivot"]), parent=hull_pivot, display="CIRCLE", size=.10)
    turret_pivot.location = (0, 0, spec["pivot"])
    turret_front = spec["turret_l"] * .45
    barrel_pivot = make_empty(variant.title() + " · elevating gun", (stage_x, -turret_front, spec["pivot"] + .015), parent=turret_pivot, display="SPHERE", size=.055)
    barrel_pivot.location = (0, -turret_front, .015)

    # Hull, lower side plates and front glacis details.
    hull_mesh(variant, hull_pivot, spec, primary)
    w, length = spec["width"], spec["length"]
    track_r = spec["track_r"]
    track_w = .17 if variant != "heavy" else .205
    track_x = w * .48 + track_w * .23
    half_straight = max(.27, length * .37)
    for side in (-1, 1):
        xcenter = side * track_x
        track_mesh(variant, hull_pivot, side, length, track_r, xcenter, track_w, mats["track"])
        for y, z, angle in track_pad_positions(length, track_r):
            box("Tread grouser", variant, "hull", hull_pivot,
                (xcenter, y, z), (track_w * .66, .072, .034), mats["tread"], 0,
                (angle, 0, 0))
        wheel_count = spec["wheels"]
        for i in range(wheel_count):
            y = -half_straight + (2 * half_straight) * i / max(1, wheel_count - 1)
            cylinder("Road wheel", variant, "hull", hull_pivot,
                     (xcenter, y, .28), track_r * .66, track_w * .9, mats["wheel"], "X", 16, .008)
            cylinder("Wheel hub", variant, "hull", hull_pivot,
                     (xcenter + side * track_w * .47, y, .28), track_r * .28, track_w * .18, mats["hub"], "X", 12, .004)
        for y in (-half_straight, half_straight):
            cylinder("Drive sprocket", variant, "hull", hull_pivot,
                     (xcenter, y, .28), track_r * .87, track_w * 1.01, mats["steel"], "X", 16, .007)
            cylinder("Sprocket hub", variant, "hull", hull_pivot,
                     (xcenter + side * track_w * .52, y, .28), track_r * .36, track_w * .16, mats["hub"], "X", 12, .004)
        # Angular skirts leave the wheel bottoms and tread visible.
        box("Sloped side skirt", variant, "hull", hull_pivot,
            (side * (w * .47), .03, .51), (.105, length * .72, .20), primary,
            .025, (math.radians(10), 0, math.radians(side * -2)))
        for i in range(3):
            box("Suspension strut", variant, "hull", hull_pivot,
                (side * (w * .38), -.36 + i * .34, .40), (.045, .18, .045), mats["shadow"], .005,
                (0, math.radians(8), math.radians(12 * side)))

    # Deck hardware, rear exhaust, headlights, glacis ribs, hatches.
    box("Glacis reinforcement", variant, "hull", hull_pivot,
        (0, -length * .30, spec["hull_top"] * .81), (w * .61, .095, .035), secondary, .008,
        (math.radians(-18), 0, 0))
    for side in (-1, 1):
        cylinder("Headlamp housing", variant, "hull", hull_pivot,
                 (side * w * .30, -length * .42, spec["hull_top"] * .71), .048, .045, mats["steel"], "X", 12, .004)
        cylinder("Headlamp lens", variant, "hull", hull_pivot,
                 (side * w * .30, -length * .42 - .018, spec["hull_top"] * .71), .027, .048, mats["light"], "X", 12, .002)
        box("Rear stowage bin", variant, "hull", hull_pivot,
            (side * w * .27, length * .38, spec["hull_top"] * .78), (w * .20, .20, .12), secondary, .018)
    for i in range(5):
        box("Engine cooling louver", variant, "hull", hull_pivot,
            ((i - 2) * w * .105, length * .18, spec["hull_top"] + .018), (.028, .20, .016), mats["exhaust"], .003,
            (math.radians(-9), 0, 0))
    box("Driver hatch", variant, "hull", hull_pivot,
        (0, -length * .13, spec["hull_top"] + .035), (w * .30, .25, .075), primary, .02,
        (math.radians(-6), 0, 0))
    box("Hatch inset", variant, "hull", hull_pivot,
        (0, -length * .13, spec["hull_top"] + .076), (w * .19, .13, .012), mats["light"], .006)

    # The turret is an independent tapered mesh: the front is angled and the roof narrower.
    tw, tl, th = spec["turret_w"], spec["turret_l"], spec["turret_h"]
    bot, roof = -.105, th * .53
    v = [(-tw, -tl * .50, bot), (tw, -tl * .50, bot), (tw, tl * .50, bot), (-tw, tl * .50, bot),
         (-tw * .70, -tl * .30, roof), (tw * .70, -tl * .30, roof), (tw * .83, tl * .37, roof), (-tw * .83, tl * .37, roof)]
    f = [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0), (4, 7, 6, 5), (0, 1, 2, 3)]
    custom_mesh(variant.title() + " faceted turret", variant, "turret", turret_pivot, v, f, primary)
    cylinder("Turret race", variant, "turret", turret_pivot, (0, 0, -.105), tw * .88, .065, mats["shadow"], "Z", 20, .006)
    box("Gun mantlet", variant, "turret", turret_pivot,
        (0, -tl * .43, -.005), (tw * .85, .17, .18), secondary, .035)
    box("Mantlet face", variant, "turret", turret_pivot,
        (0, -tl * .50, -.005), (tw * .58, .055, .14), primary, .025)
    # Commander's cupola and hatch at the back half of the turret.
    cupola_y = tl * .16
    cylinder("Cupola", variant, "turret", turret_pivot,
             (0, cupola_y, roof + .025), tw * .26, .10, secondary, "Z", 12, .009)
    cylinder("Cupola hatch", variant, "turret", turret_pivot,
             (0, cupola_y, roof + .081), tw * .22, .025, mats["light"], "Z", 12, .004)
    for side in (-1, 1):
        # Periscopes and side vision ports.
        box("Vision block", variant, "turret", turret_pivot,
            (side * tw * .45, tl * .03, roof * .60), (.075, .12, .06), mats["glass"], .008,
            (0, 0, math.radians(side * 9)))
        box("Turret cheek plate", variant, "turret", turret_pivot,
            (side * tw * .80, -tl * .10, -.015), (.075, .22, .13), secondary, .014,
            (0, math.radians(side * -8), 0))
    # Small rear bustle and lifting eyes.
    box("Turret bustle", variant, "turret", turret_pivot,
        (0, tl * .48, -.01), (tw * 1.25, .17, .14), secondary, .025)
    for side in (-1, 1):
        cylinder("Antenna base", variant, "turret", turret_pivot,
                 (side * tw * .66, tl * .29, roof + .015), .025, .04, mats["steel"], "Z", 10, .002)
        cylinder("Antenna", variant, "turret", turret_pivot,
                 (side * tw * .66, tl * .29, roof + .14), .008, .23, mats["steel"], "Z", 8, 0)

    # A tapered cannon and distinct muzzle brake live on their own elevation pivot.
    gun_length, gun_radius = spec["gun"], spec["gun_r"]
    cylinder("Breech block", variant, "barrel", barrel_pivot,
             (0, .035, 0), gun_radius * 1.65, .25, secondary, "Y", 16, .014)
    cone("Tapered cannon", variant, "barrel", barrel_pivot,
         (0, -gun_length * .45, 0), gun_radius, gun_radius * .68, gun_length * .90, primary, 16)
    for y, scale in ((-.17, 1.28), (-gun_length * .77, 1.13)):
        cylinder("Barrel collar", variant, "barrel", barrel_pivot,
                 (0, y, 0), gun_radius * scale, .055, secondary, "Y", 16, .006)
    brake_y = -gun_length * .92
    cylinder("Muzzle brake", variant, "barrel", barrel_pivot,
             (0, brake_y, 0), gun_radius * 1.30, .17, secondary, "Y", 16, .012)
    # Dark lateral ports make the muzzle brake read clearly in the low-poly view.
    for side in (-1, 1):
        box("Muzzle port", variant, "barrel", barrel_pivot,
            (side * gun_radius * 1.05, brake_y, 0), (gun_radius * .34, .075, gun_radius * .72), mats["shadow"], .003)
    cylinder("Bore rim", variant, "barrel", barrel_pivot,
             (0, -gun_length * .965, 0), gun_radius * .80, .025, mats["shadow"], "Y", 16, .003)

    # A restrained scene root keeps each tank easy to select and inspect in Blender.
    hull_pivot["display_name"] = spec["label"]
    root_collection.objects.link(hull_pivot)
    return hull_pivot, turret_pivot, barrel_pivot


def add_stage():
    ground_mat = bpy.data.materials.new("Display stage · charcoal green")
    ground_mat.diffuse_color = (.055, .09, .074, 1)
    ground_mat.use_nodes = True
    ground_mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (.055, .09, .074, 1)
    ground_mat.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = .86
    plinth_mat = material("Display plinth", "#34483d", metallic=.08)
    edge_mat = material("Plinth edge", "#899777", metallic=.1)
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.10))
    ground = bpy.context.object
    ground.name = "Studio floor"
    ground.data.materials.append(ground_mat)
    stage_pivot = make_empty("Studio stage pivot", (0, 0, 0), display="CUBE", size=.01)
    for spec in VARIANTS:
        x = spec["x"]
        box("Individual display plinth", "stage", "stage", stage_pivot,
            (x, 0, -.015), (3.15, 3.55, .17), plinth_mat, .09)
        box("Plinth trim", "stage", "stage", stage_pivot,
            (x, 0, .074), (3.02, 3.42, .025), edge_mat, .015)
        text = bpy.data.curves.new(spec["label"] + " label", type="FONT")
        text.body = spec["label"]
        text.align_x = "CENTER"
        text.size = .18
        text.extrude = .002
        label = bpy.data.objects.new(spec["label"] + " · stage label", text)
        bpy.context.collection.objects.link(label)
        label.location = (x, -1.53, .10)
        label.data.materials.append(material("Label gold", "#e4c36b", metallic=.05))


def export_game_meshes(pivots):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    grouped = {}
    pivot_lookup = {(v["id"], role): pivots[v["id"]][role] for v in VARIANTS for role in ("hull", "turret", "barrel")}
    for obj in bpy.context.scene.objects:
        variant = obj.get("game_variant")
        role = obj.get("game_role")
        if not variant or variant not in {v["id"] for v in VARIANTS} or role not in ("hull", "turret", "barrel") or obj.type != "MESH":
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        mesh = eval_obj.to_mesh()
        mesh.calc_loop_triangles()
        pivot = pivot_lookup[(variant, role)]
        transform = pivot.matrix_world.inverted() @ eval_obj.matrix_world
        normal_transform = transform.to_3x3().inverted().transposed()
        dynamic = bool(obj.get("game_dynamic", False))
        color = obj.get("game_color", "#ffffff")
        key = (variant, role, dynamic, color)
        out = grouped.setdefault(key, [])
        for tri in mesh.loop_triangles:
            poly = mesh.polygons[tri.polygon_index]
            normal = normal_transform @ poly.normal
            # Blender X/Y/Z -> game X/up/forward(-Y). This conversion reflects
            # handedness, so reverse each triangle while converting its normal.
            n = Vector((normal.x, normal.z, normal.y)).normalized()
            for index in reversed(tri.vertices):
                p = transform @ mesh.vertices[index].co
                out.extend((round(p.x, 4), round(p.z, 4), round(p.y, 4),
                            round(n.x, 4), round(n.z, 4), round(n.y, 4)))
        eval_obj.to_mesh_clear()

    model = {v["id"]: {"hull": [], "turret": [], "barrel": [],
                        "pivotY": v["pivot"], "barrelOffset": v["turret_l"] * .45,
                        "barrelPivotY": .015} for v in VARIANTS}
    for (variant, role, dynamic, color), vertices in sorted(grouped.items()):
        if vertices:
            model[variant][role].append({"dynamic": dynamic, "color": color, "vertices": vertices})
    with open(GAME_EXPORT, "w", encoding="utf-8", newline="\n") as f:
        f.write("// Generated from TankArena.blend with Blender 5.x. Do not edit by hand.\n")
        f.write("window.TANK_MODELS=")
        json.dump(model, f, separators=(",", ":"), ensure_ascii=False)
        f.write(";\n")
    print("Exported WebGL mesh to", GAME_EXPORT)
    print("Variants:", {name: {part: sum(len(layer["vertices"]) // 6 for layer in data[part])
                               for part in ("hull", "turret", "barrel")}
                             for name, data in model.items()})


def configure_render():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 48
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = PREVIEW_FILE
    scene.render.film_transparent = False
    scene.world.color = (.055, .075, .065)
    scene.view_settings.view_transform = "AgX"
    scene.render.image_settings.color_mode = "RGBA"

    def area(name, location, energy, size, color):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        data.color = color
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = location
        obj.rotation_euler = (Vector((0, 0, .2)) - obj.location).to_track_quat("-Z", "Y").to_euler()
    area("Warm key softbox", (-6, -8, 12), 1800, 9, (1.0, .83, .60))
    area("Cool fill softbox", (8, 1, 9), 1250, 8, (.63, .78, 1.0))
    area("Rear rim softbox", (-2, 8, 7), 1700, 7, (.78, 1.0, .78))

    cam_data = bpy.data.cameras.new("Tank lineup camera")
    cam = bpy.data.objects.new("Tank lineup camera", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (8.5, -20.5, 12.5)
    target = Vector((0, 0, .28))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = 50
    scene.camera = cam
    scene.render.resolution_percentage = 90


def main():
    clear_scene()
    root_collection = bpy.context.scene.collection
    pivots = {}
    # Main meshes are placed on four separate stands; the saved blend remains editable.
    for spec in VARIANTS:
        hull, turret, barrel = build_tank(spec, root_collection)
        pivots[spec["id"]] = {"hull": hull, "turret": turret, "barrel": barrel}
    add_stage()
    export_game_meshes(pivots)
    configure_render()
    bpy.context.scene.render.filepath = PREVIEW_FILE
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_FILE)
    bpy.ops.render.render(write_still=True)
    print("Saved editable Blender scene to", BLEND_FILE)
    print("Rendered preview to", PREVIEW_FILE)


if __name__ == "__main__":
    main()
