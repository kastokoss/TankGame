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
    {"id": "scout", "label": "РАЗВЕДЧИК", "x": -5.3, "width": 1.00, "length": 1.72, "hull_top": .72, "wheels": 5, "turret_w": .40, "turret_l": .72, "turret_h": .30, "gun": 1.27, "gun_r": .058, "pivot": .78, "track_r": .22, "accent": "#56634b"},
    {"id": "medium", "label": "УНИВЕРСАЛ", "x": -1.8, "width": 1.22, "length": 2.02, "hull_top": .80, "wheels": 6, "turret_w": .52, "turret_l": .92, "turret_h": .34, "gun": 1.52, "gun_r": .073, "pivot": .84, "track_r": .24, "accent": "#596449"},
    {"id": "heavy", "label": "ТЯЖЁЛЫЙ", "x": 1.8, "width": 1.42, "length": 2.26, "hull_top": .86, "wheels": 7, "turret_w": .60, "turret_l": 1.04, "turret_h": .40, "gun": 1.45, "gun_r": .093, "pivot": .92, "track_r": .26, "accent": "#505852"},
    {"id": "sniper", "label": "СНАЙПЕР", "x": 5.3, "width": 1.08, "length": 2.05, "hull_top": .70, "wheels": 6, "turret_w": .45, "turret_l": .83, "turret_h": .28, "gun": 1.95, "gun_r": .060, "pivot": .76, "track_r": .23, "accent": "#535f66"},
]

PALETTE = {
    "track": "#171c19", "tread": "#343b36", "wheel": "#3e4640",
    "hub": "#777d73", "shadow": "#242b27", "steel": "#59625b",
    "light": "#a3a99b", "glass": "#172a30", "gold": "#81754d",
    "exhaust": "#202623", "bolt": "#8a8e83", "rubber": "#202522",
}
MATERIALS = {}


def rgba(value):
    return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))


def material(name, color, metallic=0.0, roughness=.82, dynamic=False):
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
    # Subtle paint grain and micro-relief make the editable Blender asset read as
    # coated steel instead of a flat, brightly colored game prop.
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    noise = nodes.new("ShaderNodeTexNoise")
    noise.name = "Fine paint grain"
    noise.inputs["Scale"].default_value = 72
    noise.inputs["Detail"].default_value = 2
    noise.inputs["Roughness"].default_value = .68
    coord = nodes.new("ShaderNodeTexCoord")
    links.new(coord.outputs["Object"], noise.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .055 if metallic < .35 else .025
    bump.inputs["Distance"].default_value = .012
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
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


def set_parent_local(obj, parent, loc, rotation=(0, 0, 0)):
    # Keep every mechanical part in the pivot's local coordinates. Creating at a
    # world-space position and then preserving the matrix can leave the first
    # object of a newly built tank with a stale dependency-graph transform.
    obj.parent = parent
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.location = loc
    obj.rotation_euler = rotation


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


def box(name, variant, role, pivot, loc, dims, mat, bevel=.018, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    obj.rotation_euler = rotation
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    apply_bevel(obj, bevel)
    set_parent_local(obj, pivot, loc, rotation)
    mark_game(obj, variant, role, mat)
    return obj


def cylinder(name, variant, role, pivot, loc, radius, depth, mat, axis="Z", vertices=16, bevel=.007):
    rot = axis if not isinstance(axis, str) else ((0, math.pi / 2, 0) if axis == "X" else ((math.pi / 2, 0, 0) if axis == "Y" else (0, 0, 0)))
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=(0, 0, 0), rotation=rot)
    obj = bpy.context.object
    obj.name = name
    apply_bevel(obj, bevel)
    set_parent_local(obj, pivot, loc, rot)
    mark_game(obj, variant, role, mat)
    return obj


def cone(name, variant, role, pivot, loc, base_radius, tip_radius, depth, mat, vertices=16):
    # Blender's cone axis is local Z; rotated to point along the tank's forward (-Y).
    rot = (math.pi / 2, 0, 0)
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=base_radius, radius2=tip_radius,
                                    depth=depth, location=(0, 0, 0),
                                    rotation=rot)
    obj = bpy.context.object
    obj.name = name
    apply_bevel(obj, .006)
    set_parent_local(obj, pivot, loc, rot)
    mark_game(obj, variant, role, mat)
    return obj


def torus(name, variant, role, pivot, loc, radius, tube, mat, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_segments=16, minor_segments=6,
                                    location=(0, 0, 0),
                                    major_radius=radius, minor_radius=tube,
                                    rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    set_parent_local(obj, pivot, loc, rotation)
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


def box_batch(name, variant, role, pivot, boxes, mat):
    """Create many un-beveled low-profile plates as a single exportable mesh."""
    vertices, faces = [], []
    cube_faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                  (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    for (cx, cy, cz), (sx, sy, sz), rx in boxes:
        start = len(vertices)
        for ix, iy, iz in ((-1, -1, -1), (-1, -1, 1), (-1, 1, -1), (-1, 1, 1),
                           (1, -1, -1), (1, -1, 1), (1, 1, -1), (1, 1, 1)):
            x, y, z = ix * sx / 2, iy * sy / 2, iz * sz / 2
            y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
            vertices.append((cx + x, cy + y, cz + z))
        faces.extend(tuple(start + i for i in face) for face in cube_faces)
    return custom_mesh(name, variant, role, pivot, vertices, faces, mat)


def bolt_batch(name, variant, role, pivot, points, radius, depth, mat, segments=8):
    """Batch exposed side-facing bolt heads into one light mesh per vehicle."""
    vertices, faces = [], []
    for x, y, z, r in points:
        r = r if r else radius
        start = len(vertices)
        for side in (-1, 1):
            bx = x + side * depth / 2
            vertices.extend((bx, y + math.cos(i * math.tau / segments) * r,
                             z + math.sin(i * math.tau / segments) * r)
                            for i in range(segments))
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((start + i, start + j, start + segments + j, start + segments + i))
        for i in range(1, segments - 1):
            faces.append((start, start + i, start + i + 1))
            faces.append((start + segments, start + segments + i + 1, start + segments + i))
    if not vertices:
        return None
    return custom_mesh(name, variant, role, pivot, vertices, faces, mat)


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
    count = max(12, round(length * 8))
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
    mats = {key: material(key.title(), color, metallic=.62 if key == "bolt" else (.32 if key in ("wheel", "hub", "steel") else .04))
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
    track_w = .20 if variant != "heavy" else .24
    track_x = w * .48 + track_w * .23
    half_straight = max(.27, length * .37)
    hull_bolts = []
    for side in (-1, 1):
        xcenter = side * track_x
        track_mesh(variant, hull_pivot, side, length, track_r, xcenter, track_w, mats["track"])
        tread_boxes = []
        for y, z, angle in track_pad_positions(length, track_r):
            tread_boxes.append(((xcenter, y, z), (track_w * .72, .092, .039), angle))
        box_batch("Separate steel track shoes", variant, "hull", hull_pivot, tread_boxes, mats["tread"])
        wheel_count = spec["wheels"]
        for i in range(wheel_count):
            y = -half_straight + (2 * half_straight) * i / max(1, wheel_count - 1)
            cylinder("Road wheel", variant, "hull", hull_pivot,
                     (xcenter, y, .28), track_r * .70, track_w * .9, mats["wheel"], "X", 20, .008)
            cylinder("Wheel hub", variant, "hull", hull_pivot,
                     (xcenter + side * track_w * .47, y, .28), track_r * .31, track_w * .18, mats["hub"], "X", 16, .004)
            bolt_x = xcenter + side * (track_w * .47 + track_w * .10 + .005)
            bolt_r = track_r * .31 * .72
            for k in range(6):
                a = math.tau * k / 6
                hull_bolts.append((bolt_x, y + math.cos(a) * bolt_r,
                                   .28 + math.sin(a) * bolt_r, .009))
        for y in (-half_straight, half_straight):
            cylinder("Drive sprocket", variant, "hull", hull_pivot,
                     (xcenter, y, .28), track_r * .90, track_w * 1.01, mats["steel"], "X", 20, .007)
            cylinder("Sprocket hub", variant, "hull", hull_pivot,
                     (xcenter + side * track_w * .52, y, .28), track_r * .36, track_w * .16, mats["hub"], "X", 12, .004)
        # Five separate, slightly angled skirt plates leave the lower track exposed.
        for i in range(5):
            py = (i - 2) * length * .145
            box("Bolted side skirt plate", variant, "hull", hull_pivot,
                (side * (w * .51), py, .54), (.105, length * .127, .22), primary,
                .012, (math.radians(2), 0, math.radians(side * -4)))
            bx = side * (w * .51 + .054)
            for dy in (-length * .044, length * .044):
                for dz in (-.075, .075):
                    hull_bolts.append((bx, py + dy, .54 + dz, .008))
        box("Track fender rail", variant, "hull", hull_pivot,
            (side * (w * .48), 0, .66), (.075, length * .78, .045), secondary, .012)
        for i in range(4):
            box("Suspension strut", variant, "hull", hull_pivot,
                (side * (w * .38), (i - 1.5) * length * .15, .41), (.045, length * .10, .045), mats["shadow"], .005,
                (0, math.radians(8), math.radians(12 * side)))
    bolt_batch("Track, hub and skirt fasteners", variant, "hull", hull_pivot,
               hull_bolts, .008, .016, mats["bolt"])

    # Deck hardware, front fittings, headlights, exhausts, hatches and stowage.
    box("Front lower towing beam", variant, "hull", hull_pivot,
        (0, -length * .48, .22), (w * .79, .11, .13), secondary, .022)
    for side in (-1, 1):
        torus("Front recovery eye", variant, "hull", hull_pivot,
              (side * w * .34, -length * .50, .23), .052, .012, mats["steel"],
              (math.pi / 2, 0, 0))
        torus("Rear recovery eye", variant, "hull", hull_pivot,
              (side * w * .32, length * .46, .22), .047, .011, mats["steel"],
              (math.pi / 2, 0, 0))
    box("Glacis reinforcement", variant, "hull", hull_pivot,
        (0, -length * .30, spec["hull_top"] * .81), (w * .61, .095, .035), secondary, .008,
        (math.radians(-18), 0, 0))
    for side in (-1, 1):
        cylinder("Headlamp housing", variant, "hull", hull_pivot,
                 (side * w * .34, -length * .43, spec["hull_top"] * .69), .046, .052, mats["steel"], "Y", 16, .004)
        cylinder("Headlamp lens", variant, "hull", hull_pivot,
                 (side * w * .34, -length * .43 - .032, spec["hull_top"] * .69), .027, .018, mats["glass"], "Y", 16, .002)
        box("Headlamp guard", variant, "hull", hull_pivot,
            (side * w * .34, -length * .445, spec["hull_top"] * .69 + .043), (.14, .025, .014), mats["steel"], .004)
        box("Rear stowage bin", variant, "hull", hull_pivot,
            (side * w * .27, length * .38, spec["hull_top"] * .78), (w * .20, .20, .12), secondary, .018)
        box("Rear exhaust grille frame", variant, "hull", hull_pivot,
            (side * w * .31, length * .37, spec["hull_top"] * .79), (w * .25, .19, .035), secondary, .012)
        for j in range(4):
            box("Rear exhaust louver", variant, "hull", hull_pivot,
                (side * w * .31, length * .30 + j * .045, spec["hull_top"] * .82),
                (w * .20, .018, .012), mats["exhaust"], .002)
    for i in range(9):
        box("Engine cooling louver", variant, "hull", hull_pivot,
            ((i - 4) * w * .083, length * .23, spec["hull_top"] + .018), (.022, length * .115, .018), mats["exhaust"], .003,
            (math.radians(-9), 0, 0))
    box("Driver hatch", variant, "hull", hull_pivot,
        (0, -length * .13, spec["hull_top"] + .035), (w * .30, .25, .075), primary, .02,
        (math.radians(-6), 0, 0))
    box("Hatch inset", variant, "hull", hull_pivot,
        (0, -length * .13, spec["hull_top"] + .076), (w * .19, .13, .012), mats["light"], .006)
    for side in (-1, 1):
        box("Driver periscope housing", variant, "hull", hull_pivot,
            (side * w * .16, -length * .18, spec["hull_top"] + .035), (.09, .075, .05), mats["steel"], .009)
        box("Periscope glass", variant, "hull", hull_pivot,
            (side * w * .16, -length * .18 - .04, spec["hull_top"] + .04), (.055, .018, .027), mats["glass"], .003)
    for i in range(3):
        box("Spare track link on rear deck", variant, "hull", hull_pivot,
            ((i - 1) * .15, length * .43, spec["hull_top"] + .026), (.13, .085, .032), mats["tread"], .006)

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
    turret_bolts = []
    for side in (-1, 1):
        # Modular applique/ERA blocks are individually separated and fastened.
        for i in range(3):
            py = (i - 1) * tl * .235
            px = side * tw * .83
            pz = -.005
            box("Angled turret armor module", variant, "turret", turret_pivot,
                (px, py, pz), (.13, tl * .205, th * .44), primary, .018,
                (0, math.radians(side * -7), math.radians(side * -3)))
            bx = side * (tw * .83 + .069)
            for dy in (-tl * .073, tl * .073):
                for dz in (-th * .14, th * .14):
                    turret_bolts.append((bx, py + dy, pz + dz, .008))
        # Four smoke launchers sit in a visible angled rack on each cheek.
        for i in range(4):
            py = -tl * .24 + i * tl * .092
            cylinder("Smoke grenade launcher", variant, "turret", turret_pivot,
                     (side * tw * .91, py, th * .18), .038, .17, mats["steel"],
                     (math.radians(18), math.radians(side * 18), 0), 12, .005)
        # Vision blocks, thermal sight and co-axial machine gun.
        box("Turret side vision block", variant, "turret", turret_pivot,
            (side * tw * .45, tl * .03, roof * .60), (.075, .12, .06), mats["glass"], .008,
            (0, 0, math.radians(side * 9)))
        box("Thermal sight housing", variant, "turret", turret_pivot,
            (side * tw * .48, -tl * .18, roof + .025), (.16, .21, .11), secondary, .022,
            (math.radians(-5), 0, math.radians(side * 5)))
        cylinder("Thermal sight lens", variant, "turret", turret_pivot,
                 (side * tw * .48, -tl * .29, roof + .035), .043, .025, mats["glass"], "Y", 16, .002)
    bolt_batch("Turret module bolts", variant, "turret", turret_pivot,
               turret_bolts, .008, .016, mats["bolt"])
    cylinder("Coaxial machine gun", variant, "turret", turret_pivot,
             (-tw * .40, -tl * .66, -.005), .018, .38, mats["steel"], "Y", 12, .003)
    # Commander's cupola and hatch at the back half of the turret.
    cupola_y = tl * .16
    cylinder("Cupola", variant, "turret", turret_pivot,
             (0, cupola_y, roof + .025), tw * .28, .115, secondary, "Z", 20, .009)
    cylinder("Cupola hatch", variant, "turret", turret_pivot,
             (0, cupola_y, roof + .091), tw * .22, .025, secondary, "Z", 16, .004)
    box("Commander machine gun cradle", variant, "turret", turret_pivot,
        (0, cupola_y - .09, roof + .13), (.09, .16, .11), mats["steel"], .012)
    cylinder("Commander machine gun", variant, "turret", turret_pivot,
             (0, cupola_y - .28, roof + .17), .018, .38, mats["steel"], "Y", 12, .003)
    for side in (-1, 1):
        torus("Hatch grab handle", variant, "turret", turret_pivot,
              (side * tw * .12, cupola_y - .015, roof + .11), .037, .006, mats["steel"])
    for side in (-1, 1):
        box("Turret cheek plate", variant, "turret", turret_pivot,
            (side * tw * .83, -tl * .10, -.015), (.08, .27, .16), secondary, .014,
            (0, math.radians(side * -8), 0))
    # Small rear bustle and lifting eyes.
    box("Turret bustle", variant, "turret", turret_pivot,
        (0, tl * .49, -.01), (tw * 1.28, .20, .16), secondary, .025)
    # Open metal bustle rails instead of a toy-like solid box silhouette.
    for side in (-1, 1):
        for y in (tl * .39, tl * .58):
            box("Bustle cage rail", variant, "turret", turret_pivot,
                (side * tw * .70, y, .085), (.025, .025, .14), mats["steel"], .004)
        box("Bustle cage side rail", variant, "turret", turret_pivot,
            (side * tw * 1.20, tl * .49, .075), (.025, .22, .025), mats["steel"], .004)
    for side in (-1, 1):
        cylinder("Antenna base", variant, "turret", turret_pivot,
                 (side * tw * .66, tl * .29, roof + .015), .025, .04, mats["steel"], "Z", 10, .002)
        cylinder("Antenna", variant, "turret", turret_pivot,
                 (side * tw * .66, tl * .29, roof + .14), .008, .23, mats["steel"], "Z", 8, 0)

    # A tapered cannon and distinct muzzle brake live on their own elevation pivot.
    gun_length, gun_radius = spec["gun"], spec["gun_r"]
    cylinder("Breech block", variant, "barrel", barrel_pivot,
             (0, .035, 0), gun_radius * 1.75, .28, secondary, "Y", 20, .014)
    cylinder("Rifled cannon tube", variant, "barrel", barrel_pivot,
             (0, -gun_length * .39, 0), gun_radius, gun_length * .80, primary, "Y", 24, .004)
    cylinder("Thermal sleeve and fume extractor", variant, "barrel", barrel_pivot,
             (0, -gun_length * .49, 0), gun_radius * 1.31, gun_length * .17, secondary, "Y", 24, .008)
    cone("Muzzle taper", variant, "barrel", barrel_pivot,
         (0, -gun_length * .88, 0), gun_radius, gun_radius * .88, gun_length * .22, primary, 24)
    for y, scale in ((-.15, 1.17), (-gun_length * .78, 1.11)):
        cylinder("Barrel collar", variant, "barrel", barrel_pivot,
                 (0, y, 0), gun_radius * scale, .045, secondary, "Y", 20, .006)
    brake_y = -gun_length * .94
    cylinder("Muzzle brake", variant, "barrel", barrel_pivot,
             (0, brake_y, 0), gun_radius * 1.27, .14, secondary, "Y", 20, .010)
    # Recessed side ports are dark so the brake reads as machined steel.
    for side in (-1, 1):
        for i in range(2):
            box("Muzzle brake port", variant, "barrel", barrel_pivot,
                (side * gun_radius * 1.17, brake_y + (i - .5) * .052, 0),
                (gun_radius * .15, .032, gun_radius * .52), mats["shadow"], .003)
    cylinder("Bore rim", variant, "barrel", barrel_pivot,
             (0, -gun_length * .99, 0), gun_radius * .78, .022, mats["shadow"], "Y", 20, .003)

    # A restrained scene root keeps each tank easy to select and inspect in Blender.
    hull_pivot["display_name"] = spec["label"]
    root_collection.objects.link(hull_pivot)
    return hull_pivot, turret_pivot, barrel_pivot


def add_stage():
    ground_mat = bpy.data.materials.new("Display stage · charcoal green")
    ground_mat.diffuse_color = (.035, .043, .038, 1)
    ground_mat.use_nodes = True
    ground_mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (.035, .043, .038, 1)
    ground_mat.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = .94
    plinth_mat = material("Display plinth", "#252d28", metallic=.16)
    edge_mat = material("Plinth edge", "#505a4e", metallic=.28)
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
        label.data.materials.append(material("Label brass", "#9b8a5d", metallic=.48))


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
    scene.eevee.taa_render_samples = 64
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = PREVIEW_FILE
    scene.render.film_transparent = False
    scene.world.color = (.025, .03, .027)
    scene.view_settings.view_transform = "AgX"
    looks = {item.name for item in scene.view_settings.bl_rna.properties["look"].enum_items}
    if "AgX - Medium High Contrast" in looks:
        scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -.35
    scene.render.image_settings.color_mode = "RGBA"
    if hasattr(scene.eevee, "use_gtao"):
        scene.eevee.use_gtao = True
        scene.eevee.gtao_distance = .16
        scene.eevee.gtao_factor = 1.25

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
    area("Neutral key softbox", (-6, -8, 12), 900, 8, (1.0, .94, .82))
    area("Cool fill softbox", (8, 1, 9), 420, 7, (.72, .82, 1.0))
    area("Rear rim softbox", (-2, 8, 7), 620, 6, (.82, 1.0, .84))

    cam_data = bpy.data.cameras.new("Tank lineup camera")
    cam = bpy.data.objects.new("Tank lineup camera", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (7.0, -19.0, 8.3)
    target = Vector((0, 0, .42))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = 44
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
