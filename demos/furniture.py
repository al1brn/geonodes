from geonodes import *
import bpy
import json as jsonlib

PRECISION = 0.0001
MIN_SIZE = 0.001
MAX_THICK = 0.2

# Part Flags: 0 is unclassified; combine nature and role with bitwise OR.
PANEL = 1 << 0
FACE = 1 << 1
SIDE = 1 << 2
BACK = 1 << 3
FLAT = 1 << 4
HANDLE = 1 << 5
CUSTOM_ELEMENT = 1 << 6
DECORATION = 1 << 7
COTES = 1 << 8
DOOR = 1 << 9
DRAWER_BOX = 1 << 10
COTE_X = 1 << 11
COTE_Y = 1 << 12
COTE_Z = 1 << 13
CONSTRUCTION = 1 << 30

FACE_PANEL = PANEL | FACE
SIDE_PANEL = PANEL | SIDE
BACK_PANEL = PANEL | BACK
FLAT_PANEL = PANEL | FLAT


STANDARD_DIMENSIONS = (
    ("Depth", 0.6, "Default exterior depth of an element."),
    ("Width Narrow", 0.3, "Exterior width used for narrow elements."),
    ("Width", 0.6, "Default exterior width of an element."),
    ("Width Large", 0.9, "Exterior width used for wide elements."),
    ("Height Small", 0.36, "Exterior height used for short elements."),
    ("Height", 0.72, "Default exterior height of an element."),
    ("Height Large", 1.2, "Exterior height used for tall elements."),
    ("Desk Level", 0.75, "Level above the floor of the finished desk surface."),
    ("Top Level", 0.9, "Level above the floor of the finished worktop surface."),
    ("Upper Base Level", 1.4, "Level above the floor of the underside of upper elements."),
    ("Plinth Level", 0.1, "Height of the plinth front above the floor; the bottom panel rests above it."),
    ("Plinth Setback", 0.05, "Distance from the element front to the visible front face of the plinth."),
    ("Shelf Setback", 0.02, "Distance by which the front edge of a shelf is recessed inside the element."),
    ("Back Setback", 0.0, "Distance from the rear exterior face of the element to the rear face of the back panel; positive values move the panel inward."),
    ("Margin", 0.002, "Clearance used for fitting doors and drawer fronts."),
    ("Door Margin", 0.009, "Inset from the outer bounds on each edge of an external door."),
)

def demo(full=True):
    Resources.build(full=full)
    Build.build(full=full)
    Cotes.build(full=full)

def get_cut_sheet(obj_name, json=False):
    """Read a Cut Sheet point cloud; group by Board ID and grain-oriented size.

    Size is (along grain, across grain, thickness), in integer millimeters.
    Scene unit scale is applied when converting Blender units to millimeters.
    """
    obj = bpy.data.objects.get(obj_name)
    if obj is None:
        raise ValueError(f"Object {obj_name!r} not found")
    depsgraph = bpy.context.evaluated_depsgraph_get()
    cloud = obj.evaluated_get(depsgraph).evaluated_geometry().pointcloud
    if cloud is None or len(cloud.points) == 0:
        return "[]" if json else ""
    attributes = cloud.attributes
    required = ("Board ID", "Count", "Size")
    missing = [name for name in required if name not in attributes]
    if missing:
        raise ValueError(f"Cut Sheet object {obj_name!r} is missing attributes: {', '.join(missing)}")
    factor = bpy.context.scene.unit_settings.scale_length * 1000
    cuts = {}
    for i in range(len(cloud.points)):
        board_id = attributes["Board ID"].data[i].value
        size = tuple(round(value * factor) for value in attributes["Size"].data[i].vector)
        key = (board_id, size)
        cuts[key] = cuts.get(key, 0) + attributes["Count"].data[i].value
    rows = [dict(board_id=board_id, count=count, size=size)
            for (board_id, size), count in sorted(cuts.items())]
    if json:
        return jsonlib.dumps(rows, indent=2)
    lines = []
    current_board = None
    for row in rows:
        if row["board_id"] != current_board:
            current_board = row["board_id"]
            lines.append(f"Board {current_board}")
        length, width, thickness = row["size"]
        lines.append(f"\t{length} x {width} x {thickness} mm : {row['count']}")
    return "\n".join(lines)


def print_cut_sheet(obj_name):
    """Print cuts grouped by Board ID, in millimeters.

    Usage: print_cut_sheet("Cut Sheet")
    Dimensions are length along grain x width across grain x thickness.
    """
    print(get_cut_sheet(obj_name))


class Resources(Package):

    prefix = "Resource"

    # ===========================================================================
    # Default material
    # ===========================================================================

    @shader()
    def board_material():
        ped = Shader.Principled(
            base_color = "Brown",
        )
        ped.out()

    # ===========================================================================
    # Typed bundles
    # ===========================================================================

    # ---------------------------------------------------------------------------
    # Resources bundle
    # ---------------------------------------------------------------------------

    @group()
    def _get_resources_bundle():

        geo = Geometry()
        geo_bundle = geo.bundle

        # ----- Default Board
        with Bundle() as def_board:
            String.Out("Board", "Type")
            String.Out("Board", "Name")
            Integer.Out(0, "Board ID")
            Float.Out(0.02, "Thickness")
            Material.Out(Resources.board_material(), "Material")

        # ----- Default resources contain one board
        with Bundle() as def_resources:
            def_board.out("Board_Board")

        # ----- Read resources
        res_bundle = geo_bundle["Resources", Bundle]
        res_bundle.switch_false(res_bundle.exists, def_resources)

        res_bundle.out("Bundle")

    @group()
    def _set_resources_bundle():

        geo = Geometry()
        bundle = Bundle(None, "Resources")

        geo_bundle = geo.bundle

        geo_bundle["Resources"] = bundle
        geo.bundle = geo_bundle

        geo.out()

    # ---------------------------------------------------------------------------
    # Define a Board
    # ---------------------------------------------------------------------------

    @modifier("Board")
    def define_board():
        """## Define a Board resource for panel construction.

        :width: 600

        - Name selects the Board in furniture modifiers.
        - Board ID is a positive identifier propagated to panel faces for the cut sheet.
        - Choose unique IDs yourself; no uniqueness or existence checks are performed.
        - Store the thickness and material alongside the identifier.
        """

        geo = Geometry()

        res_bundle = Resources._get_resources_bundle(geo)

        name = String("Board", "Name", tip="Board name")
        board_id = Integer(1, "Board ID", 1, tip="Used in the cut sheet; make sure it is unique.")
        thick = Float.Distance(0.018, "Thickness", MIN_SIZE, MAX_THICK, tip="Board thickness")
        mat = Material(Resources.board_material(), "Material")

        with Bundle() as bundle:
            String.Out("Board", "Type")
            name.out("Name")
            board_id.out("Board ID")
            thick.out("Thickness")
            mat.out("Material")

        res_bundle["Board_"+name] = bundle

        Resources._set_resources_bundle(geo, res_bundle).out()

    # ---------------------------------------------------------------------------
    # Named Values
    # ---------------------------------------------------------------------------

    @modifier("Named Value")
    def define_named_values():

        geo = Geometry()
        res_bundle = Resources._get_resources_bundle(geo)

        for _ in range(10):
            name = String("", "Name")
            value = Float.Distance(0.0, "Value")

            with Bundle() as bundle:
                String.Out("Named Value", "Type")
                name.out("Name")
                value.out("Value")

            rb = Bundle(res_bundle)
            rb["Value_" + name] = bundle

            res_bundle.switch(name.length() != 0, rb)

        Resources._set_resources_bundle(geo, res_bundle).out()

    @modifier("Standards")
    def define_standard_dimensions():
        """## Define standard dimensions and plinth resources.

        :width: 600

        - Use fixed names and set their values once for the project.
        - Each dimension is stored as a Named Value resource and remains accessible by name.
        - The Plinth panel defines the single typed Resources["Plinth"] bundle.
        - Lengths use scene units: meters by default.
        """
        geo = Geometry()
        res_bundle = Resources._get_resources_bundle(geo)

        values = {}
        for name, default, tip in STANDARD_DIMENSIONS:
            if name not in ("Plinth Level", "Plinth Setback"):
                values[name] = Float.Distance(default, name, tip=tip)

        with Panel("Plinth"):
            values["Plinth Level"] = Float.Distance(0.1, "Plinth Level", min=0,
                tip="Height of the plinth front above the floor, independent of the bottom panel thickness.")
            values["Plinth Setback"] = Float.Distance(0.05, "Plinth Setback", min=0,
                tip="Distance from the element front to the visible front face of the plinth.")
            board = String("Board", "Board", tip="Board resource for the plinth front; the element's Bottom defines its horizontal panel.")
            rotate_grain = Boolean(False, "Rotate Grain", tip="Rotate the plinth front's wood grain by 90 degrees.")
            with Bundle() as plinth:
                String.Out("Plinth", "Type")
                values["Plinth Level"].out("Level")
                values["Plinth Setback"].out("Setback")
                board.out("Board")
                rotate_grain.out("Rotate Grain")
            res_bundle["Plinth"] = plinth

        # Keep the standard names available in the value-entry menus.
        for name, value in values.items():
            with Bundle() as entry:
                String.Out("Named Value", "Type")
                String.Out(name, "Name")
                value.out("Value")
            res_bundle["Value_" + name] = entry

        Resources._set_resources_bundle(geo, res_bundle).out()

    @group()
    def _get_named_value():

        res_bundle = Bundle(None, "Resources")
        name = String("Name", "Name")
        default = Float.Distance(0.2, "Default")

        val_bundle = res_bundle["Value_" + name, Bundle]
        ok = val_bundle.exists
        KO = ok.bnot()
        (KO & (name.length() != 0)).warning("Named value '" + name + "' not found.")
        
        value = val_bundle["Value", Float]
        value.switch(KO, default)

        value.out()


    # ---------------------------------------------------------------------------
    # Bundle dump
    # ---------------------------------------------------------------------------

    @modifier("Inspect")
    def resources_dump():

        geo = Geometry()
        index = Integer(0, "Index", 0)
        value_name = String("", "Named Value")

        res_bundle = Resources._get_resources_bundle(geo)

        paths = res_bundle.get_nested_paths()
        count = paths.list_length()
        name = paths.get_list_item(index)

        Boolean(True).info("Items: " + count.to_string() + ", name: " + name)

        value = Resources._get_named_value(res_bundle, value_name)
        Boolean(True).info("Named value: " + value.to_string(2))

        geo.out()


    # ===========================================================================
    # Create a planck
    # ===========================================================================

    @group()
    def _create_panel():
        """## Create a panel with wood-grain coordinates.

        :width: 600

        - Side: thickness on Y, grain along Z.
        - Top: thickness on Z, grain along Y.
        - Face: thickness on X, grain along Z.
        - Rotate Grain turns the grain by 90 degrees.
        - Store Board ID as an integer face attribute; 0 excludes the panel from the cut sheet.
        - Part Flags supplies the role bits; the PANEL bit is always added on the faces.
        - UV Map uses real-world dimensions and a stable texture offset derived from position and size.
        """
        orient = Integer(0, "Orient", 0, 2, tip="0: Side, 1: Top, 2: Face")
        rotate_grain = Boolean(False, "Rotate Grain")
        board_id = Integer(0, "Board ID", 0)
        part_flags = Integer(0, "Part Flags", 0)
        position = Vector(None, "Position")
        size = Vector(None, "Size")
        mat = Material(Resources.board_material(), "Material")

        cube = Mesh.Cube(size=size)
        cube.offset = position + size.scale(0.5)
        cube.faces.material = mat
        cube.faces["Board ID"] = board_id
        cube.faces["Part Flags"] = part_flags | PANEL

        # Manufacturing dimensions remain independent of assembly placement.
        cut_size = orient.index_switch(
            Vector((size.z, size.x, size.y)),
            Vector((size.y, size.x, size.z)),
            Vector((size.z, size.y, size.x)),
        )
        cube.faces["Cut Size"] = Vector.Switch(
            rotate_grain, cut_size, Vector((cut_size.y, cut_size.x, cut_size.z)))

        with Layout("Grain Coordinates"):
            # U follows the grain: vertical on Side/Face, across the width on Top.
            # Work in panel-local coordinates and retain real-world dimensions.
            local = nd.position - position
            x, y, z = local.xyz
            uv = orient.index_switch(
                Vector((z, x, y)),   # Side: thickness on Y.
                Vector((-y, x, z)),  # Top: thickness on Z, grain along Y.
                Vector((z, y, x)),   # Face: thickness on X.
            )
            uv = Vector.Switch(rotate_grain, uv, Vector((-uv.y, uv.x, uv.z)))

        with Layout("Panel Texture Offset"):
            seed = size.hash_value(seed=position.hash_value())
            offset = Vector.Random(-10, 10, id=0, seed=seed)
            uv += Vector((offset.x, offset.y, 0))
            cube.corners.store_uv("UV Map", uv)

        cube.out()


    # ===========================================================================
    # Element definition and shared constructor
    # ===========================================================================

    @group()
    def _create_element():
        """## Build an element inside the supplied bounds.

        :width: 600

        - Use the Element definition, Resources, Position and Size supplied by the caller.
        - Overlay: horizontal panels cover the sides.
        - Inset: horizontal panels fit between the sides.
        - Mitered: panels meet along the corner diagonal.
        - Panels stay within the exterior bounds: X is depth, Y width and Z height.
        - Plinth activation is supplied separately from the Element definition.
        - Return the geometry and the remaining Inner Position and Inner Size.
        """
        definition = Bundle(None, "Element")
        resources = Bundle(None, "Resources")
        position = Vector(0, "Position")
        size = Vector((0.6, 0.6, 0.72), "Size")
        use_plinth = Boolean(False, "Plinth", tip="Add a plinth using the Resources definition; not part of Element.")
        depth, width, height = size.xyz
        corners = definition["Corners", Bundle]
        joins = {name: corners[name, Integer]
                 for name in ("Top Left", "Top Right", "Bottom Left", "Bottom Right")}
        panels = {}
        thicknesses = {}
        for side in ("Left", "Right", "Bottom", "Top", "Back"):
            entry = definition[side, Bundle]
            board_name = entry["Board", String]
            board = resources["Board_" + board_name, Bundle]
            enabled = entry["Enabled", Boolean]
            (enabled & board.exists.bnot()).warning("Board '" + board_name + "' not found.")
            panels[side] = (entry, board, enabled & board.exists)
            thicknesses[side] = Float.Switch(enabled & board.exists, 0, board["Thickness", Float])

        left, right, bottom, top, back = [thicknesses[s] for s in ("Left", "Right", "Bottom", "Top", "Back")]
        plinth = resources["Plinth", Bundle]
        level = plinth["Level", Float]
        level.switch_false(level.exists, 0.1)
        bottom_z = Float.Switch(use_plinth, 0, level)
        inner_bottom = Float.Switch(panels["Bottom"][2], 0, bottom_z + bottom)
        inner_top = height - top
        inner_left, inner_right = left, width - right
        back_setback = definition["Back Setback", Float]
        overlay_back = definition["Back Mode", Integer] == 1
        back_setback = Float.Switch(overlay_back, back_setback, 0)
        frame_x = Float.Switch(overlay_back & panels["Back"][2], 0, back_setback + back)
        inner_x = Float.Switch(panels["Back"][2], 0, back_setback + back)

        # Whether horizontal panels cover the side at each corner.
        # Missing panels do not reserve thickness. Plinth sides always reach the floor.
        z_bounds = {}
        for side, bot_join, top_join in (
            ("Left", joins["Bottom Left"], joins["Top Left"]),
            ("Right", joins["Bottom Right"], joins["Top Right"]),
        ):
            z0 = Float.Switch((bot_join == 0) & use_plinth.bnot(), 0, bottom)
            z1 = Float.Switch(top_join == 0, height, height - top)
            z_bounds[side] = (z0, z1)

        bounds = {
            "Left": (Vector((frame_x, 0, z_bounds["Left"][0])),
                     Vector((depth - frame_x, left, z_bounds["Left"][1] - z_bounds["Left"][0]))),
            "Right": (Vector((frame_x, width - right, z_bounds["Right"][0])),
                      Vector((depth - frame_x, right, z_bounds["Right"][1] - z_bounds["Right"][0]))),
        }
        for side, z0, thick, left_join, right_join in (
            ("Bottom", bottom_z, bottom, joins["Bottom Left"], joins["Bottom Right"]),
            ("Top", height - top, top, joins["Top Left"], joins["Top Right"]),
        ):
            inset_left = left_join == 1
            inset_right = right_join == 1
            if side == "Bottom":
                inset_left |= use_plinth
                inset_right |= use_plinth
            y0 = Float.Switch(inset_left, 0, left)
            y1 = Float.Switch(inset_right, width, width - right)
            bounds[side] = (Vector((frame_x, y0, z0)), Vector((depth - frame_x, y1 - y0, thick)))

        back_pos = Vector.Switch(overlay_back, (back_setback, inner_left, inner_bottom), (back_setback, 0, 0))
        back_size = Vector.Switch(overlay_back, (back, inner_right - inner_left, inner_top - inner_bottom), (back, width, height))
        bounds["Back"] = (back_pos, back_size)
        geometry = Geometry.Join()
        for side in ("Left", "Right", "Bottom", "Top", "Back"):
            entry, board, enabled = panels[side]
            local_pos, panel_size = bounds[side]
            orient = 0 if side in ("Left", "Right") else (1 if side in ("Bottom", "Top") else 2)
            mesh = Mesh(Resources._create_panel(
                orient=orient, rotate_grain=entry["Rotate Grain", Boolean],
                position=position + local_pos, size=panel_size,
                material=board["Material", Material], board_id=board["Board ID", Integer],
                part_flags=SIDE_PANEL if side in ("Left", "Right") else (BACK_PANEL if side == "Back" else FLAT_PANEL),
            ))
            # Cut mitered ends by moving the corner vertices along the diagonal.
            if side != "Back":
                local = nd.position - position
            if side in ("Left", "Right"):
                side_thickness = left if side == "Left" else right
                across = local.y if side == "Left" else width - local.y
                ratio = across / side_thickness.max(MIN_SIZE)
                at_bottom = local.z < (z_bounds[side][0] + z_bounds[side][1]) / 2
                at_top = at_bottom.bnot()
                bot_join = joins["Bottom " + side]
                top_join = joins["Top " + side]
                dz = Float.Switch((bot_join == 2) & use_plinth.bnot() & at_bottom, 0, bottom * ratio)
                dz -= Float.Switch((top_join == 2) & at_top, 0, top * ratio)
                mesh.points.offset = (0, 0, dz)
            elif side in ("Bottom", "Top"):
                thick = bottom if side == "Bottom" else top
                across = local.z - bottom_z if side == "Bottom" else height - local.z
                ratio = across / thick.max(MIN_SIZE)
                at_left = local.y < width / 2
                left_miter = joins[side + " Left"] == 2
                right_miter = joins[side + " Right"] == 2
                if side == "Bottom":
                    left_miter &= use_plinth.bnot()
                    right_miter &= use_plinth.bnot()
                dy = Float.Switch(left_miter & at_left, 0, left * ratio)
                dy -= Float.Switch(right_miter & at_left.bnot(), 0, right * ratio)
                mesh.points.offset = (0, dy, 0)
            mesh = mesh.switch_false(enabled)
            geometry += mesh

        plinth_board_name = plinth["Board", String]
        plinth_board_name.switch_false(plinth_board_name.exists, "Board")
        plinth_board = resources["Board_" + plinth_board_name, Bundle]
        plinth_thickness = plinth_board["Thickness", Float]
        create_front = use_plinth & plinth_board.exists
        (use_plinth & plinth_board.exists.bnot()).warning("Board '" + plinth_board_name + "' not found.")
        plinth_setback = plinth["Setback", Float]
        plinth_setback.switch_false(plinth_setback.exists, 0.05)
        front_position = position + Vector((depth - plinth_setback - plinth_thickness, inner_left, 0))
        front_size = Vector((plinth_thickness, inner_right - inner_left, level))
        front = Resources._create_panel(
            orient=2, rotate_grain=plinth["Rotate Grain", Boolean],
            position=front_position, size=front_size, material=plinth_board["Material", Material],
            board_id=plinth_board["Board ID", Integer], part_flags=FACE_PANEL,
        )
        geometry += front.switch_false(create_front)
        geometry.out("Geometry")
        (position + Vector((inner_x, inner_left, inner_bottom))).out("Inner Position")
        Vector((depth - inner_x, inner_right - inner_left, inner_top - inner_bottom)).out("Inner Size")

    @modifier("Cabinet")
    def element():
        """## Define and preview one reusable element.

        :width: 600

        - The object name identifies the model.
        - Define Left, Right, Bottom, Top and Back panels, plus the four corner joints.
        - Store Resources and the typed Element definition separately in the geometry bundle.
        - Preview Size and Plinth affect only the preview; neither is stored in the definition.
        """
        ref_obj = Object(None, "Resources")
        resources = Resources._get_resources_bundle(ref_obj.info().geometry)
        with Panel("Preview"):
            preview_size = Vector((0.6, 0.6, 0.72), "Preview Size", min=MIN_SIZE,
                                  tip="Preview dimensions only; not part of the reusable definition.")
            use_plinth = Boolean(False, "Plinth",
                tip="Preview a plinth from Resources; not stored in the Element definition.")
        sides = {}
        for side in ("Left", "Right", "Bottom", "Top", "Back"):
            with Panel(side):
                enabled = Boolean(True, "Enabled", tip="Include this panel in the standard element.")
                board_name = String("Board", "Board", tip="Board resource used for this panel's thickness and material.")
                rotate = Boolean(False, "Rotate Grain", tip="Rotate this panel's wood grain by 90 degrees.")
                with Bundle() as entry:
                    enabled.out("Enabled")
                    board_name.out("Board")
                    rotate.out("Rotate Grain")
                sides[side] = entry

        with Panel("Corners"):
            joins = {}
            for corner in ("Top Left", "Top Right", "Bottom Left", "Bottom Right"):
                joins[corner] = Integer.MenuSwitch(
                    {"Overlay": 0, "Inset": 1, "Mitered": 2},
                    menu=Input(corner, default="Overlay", expanded=True,
                               tip="Overlay: horizontal panel covers the side. Inset: it fits between sides. Mitered: diagonal joint."),
                    default_menu="Overlay",
                )
            with Bundle() as corners:
                for corner, join in joins.items():
                    join.out(corner)

        with Panel("Back Assembly"):
            back_mode = Integer.MenuSwitch(
                {"Inset": 0, "Overlay": 1},
                menu=Input("Assembly", default="Inset", expanded=True,
                           tip="Inset: back fits between frame panels. Overlay: back covers the frame inside the exterior bounds."),
                default_menu="Inset",
            )
            setback_resource = resources["Value_Back Setback", Bundle]["Value", Float]
            setback_resource.switch_false(setback_resource.exists, 0)
            back_offset = Float.Distance(0, "Setback Offset",
                tip="Added to the standard Back Setback; measured from the exterior rear face to the back panel's rear face.")
            back_setback = setback_resource + back_offset

        with Bundle() as definition:
            String.Out("Element", "Type")
            for side, entry in sides.items():
                entry.out(side)
            corners.out("Corners")
            back_mode.out("Back Mode")
            back_setback.out("Back Setback")

        preview = Resources._create_element(definition, resources, size=preview_size, plinth=use_plinth)
        with Bundle() as bundle:
            resources.out("Resources")
            definition.out("Element")
        preview.bundle = bundle
        preview.out()


    # ===========================================================================
    # Handle resource
    # ===========================================================================

    @modifier("Handle")
    def handle():
        """## Define a handle from a source object.

        :width: 600

        - Read the selected object's geometry and store it in handle["Geometry"].
        - Preserve the visible geometry and existing bundle entries.
        - The handle faces +X; facade builders position its rear face against the facade.
        """
        geo = Geometry()
        obj = Object(None, "Object", tip="Object supplying the handle geometry.")
        geometry = Mesh(obj.info().geometry.realize())
        geometry.faces["Part Flags"] = Integer("Part Flags") | HANDLE
        with Bundle() as handle:
            String.Out("Handle", "Type")
            geometry.out("Geometry")
        bundle = geo.bundle
        bundle["handle"] = handle
        geo.bundle = bundle
        geo.out()

    # ===========================================================================
    # Value entry
    # ===========================================================================

    @group()
    def _value_entry():
        """## Select a direct value, named value or standard dimension.

        :width: 600

        - The caller fixes Filter and calls link_inputs(); Blender handles unused inputs.
        - Each context has its own Option menu; these inputs intentionally share the same name.
        - Value is absolute and ignores Offset.
        - Named and standard values include Offset.
        - Back, Left and Ground are zero constants; other names are read from Resources.
        """
        contexts = {
            "Pos X": ("Back", "Front"),
            "Pos Y": ("Left",),
            "Pos Z": ("Ground", "Plinth Level", "Height Small", "Height", "Height Large", "Desk Level", "Top Level", "Upper Base Level"),
            "Dim X": ("Depth", "Plinth Setback", "Shelf Setback", "Back Setback", "Margin"),
            "Dim Y": ("Width Narrow", "Width", "Width Large", "Margin"),
            "Dim Z": ("Height Small", "Height", "Height Large", "Margin", "Desk Level", "Top Level", "Upper Base Level"),
        }
        all_options = tuple(dict.fromkeys(
            [name for name, _, _ in STANDARD_DIMENSIONS]
            + [name for names in contexts.values() for name in names]
        ))
        contexts = {"All": all_options, **contexts}

        # ----- Bundle and value type

        res_bundle = Bundle(None, "Resources")
        menu_index = Integer.MenuSwitch(
            {name: i for i, name in enumerate(contexts)},
            menu=Input("Filter", default="All", hide_in_modifier=True, tip="Context supplied by the calling group."),
            default_menu="All",
        )

        # ----- One menu per context, including All
        values = []
        option0s = []
        option1s = []
        for standards in contexts.values():
            options = {"Value": 0.0, "Named Value": 0.0}
            for name in standards:
                if name in ("Back", "Left", "Ground"):
                    options[name] = 0.0
                else:
                    options[name] = Resources._get_named_value(res_bundle, name)

            val = Float.MenuSwitch(
                named_sockets=options,
                menu=Input("Option", default="Value", tip="Direct input, custom name or standard dimension."),
                default_menu="Value",
            )
            values.append(val)
            option0s.append(val.value)
            option1s.append(val.named_value)

        # ----- Complementary inputs for Value and Named Value
        # They are placed after the menus

        input_value = Float.Distance(0.0, "Value", tip="Direct value; Offset is ignored.")
        value_name = String("", "Name",
                            tip="Named value defined on the Resources object.")
        offset = Float.Distance(0.0, "Offset",
                                tip="Adjustment added to named and standard values.")
        named_value = Resources._get_named_value(res_bundle, value_name)

        use_option0 = menu_index.index_switch(*option0s)
        use_option1 = menu_index.index_switch(*option1s)

        value = menu_index.index_switch(*values) + offset
        value.switch(use_option0, input_value)
        value.switch(use_option1, named_value + offset)

        value.out()

    # ===========================================================================
    # Door resource
    # ===========================================================================

    @modifier("Door")
    def door():
        """## Define and preview one door on this object.

        :width: 600

        - The object identifies the door; store its definition in the root Door bundle.
        - Use Geometry stores the input geometry in the Door definition.
        - The Resources object supplies Boards and the handle.
        - Otherwise, facade construction uses Board through _create_panel.
        - Inside Margin defaults to Margin; Outside Margin defaults to Door Margin.
        - Store placement, resolved margins and handle settings once for later instantiation.
        - Preview uses the same constructor as Set Door, including handles and double doors.
        - Handle height is supplied by Set Door; preview places handles 5 cm below the top.
        - Preview side, dimensions and opening angles are not stored in the definition.
        - The output previews the defined door without adding the source geometry a second time.
        """
        geo = Geometry()
        use_geometry = Boolean(False, "Use Geometry")
        ref_obj = Object(None, "Resources", tip="Object supplying Board resources and the handle definition.")
        resource_geo = ref_obj.info().geometry
        resources = Resources._get_resources_bundle(resource_geo)
        xz_plane = Boolean.MenuSwitch({"YZ": False, "XZ": True}, menu=Input("Plane"))
        resizable = Boolean.Switch(use_geometry, False, Boolean(True, "Resizable"))
        board = String("Board", "Board")
        rotate_grain = Boolean(False, "Rotate Grain")
        gap = Float.Distance(0.002, "Double Gap", tip="Space between the two door leaves.")
        inside = Boolean.MenuSwitch({"Inside": True, "Outside": False},
            menu=Input("Placement", expanded=True))
        with Panel("Inside Margin"):
            inside_margin = Resources._value_entry(resources,
                filter=Input("Filter", hide_in_modifier=True)).link_inputs()
            Menu.Input("Filter", panel="Inside Margin").default_value = "All"
            Menu.Input("Option", panel="Inside Margin").default_value = "Margin"
        with Panel("Outside Margin"):
            outside_margin = Resources._value_entry(resources,
                filter=Input("Filter", hide_in_modifier=True)).link_inputs()
            Menu.Input("Filter", panel="Outside Margin").default_value = "All"
            Menu.Input("Option", panel="Outside Margin").default_value = "Door Margin"
        with Panel("Handle"):
            has_handle = Boolean(False, "Has Handle")
            centered = Boolean(False, "Center Horizontally")
            side = Float.Distance(0.05, "Handle Side")

        with Bundle() as definition:
            String.Out("Door", "Type")
            use_geometry.out("Use Geometry")
            Geometry.Switch(use_geometry, Geometry.Join(), geo).out("Geometry")
            Boolean.Switch(use_geometry, False, xz_plane).out("XZ Plane")
            resizable.out("Resizable")
            String.Switch(use_geometry, board, "Board").out("Board")
            Boolean.Switch(use_geometry, rotate_grain, False).out("Rotate Grain")
            gap.out("Double Gap")
            inside.out("Inside")
            Float.Switch(inside, 0, inside_margin).out("Inside Margin")
            Float.Switch(inside, outside_margin, 0).out("Outside Margin")
            has_handle.out("Has Handle")
            Boolean.Switch(has_handle, False, centered).out("Center Horizontally")
            Float.Switch(has_handle & centered.bnot(), 0, side).out("Handle Side")
        bundle = Bundle(geo.bundle)
        bundle["Resources"] = resources
        bundle["handle"] = resource_geo.bundle["handle", Bundle]
        bundle["Door"] = definition
        carrier = Geometry.Join()
        carrier.bundle = bundle
        with Panel("Preview"):
            door_side = Integer.MenuSwitch({"Left": 0, "Right": 1, "Double": 2},
                menu=Input("Side", default="Left", expanded=True,
                           tip="Preview hinge side or double doors; not stored in the definition."))
            size = Vector((0.6, 0.6, 0.72), "Preview Size", tip="Block dimensions used for preview only.")
            show_box = Boolean(True, "Preview Box")
            opening = Float.Angle(0, "Opening", 0, pi, tip="Opening of a single door or the left leaf of a double door.")
            second_opening = Float.Angle(0, "Second Opening", 0, pi, tip="Opening of the right leaf of a double door.")
            opening.pin_gizmo = True
            second_opening.pin_gizmo = True
        preview = Resources._create_door(carrier, door=definition,
            outer_position=0, outer_size=size, inner_position=0, inner_size=size,
            side=door_side, handle_level=size.z - 0.05,
            opening=opening, second_opening=second_opening)
        box = Mesh.Cube(size=size).transform(translation=size.scale(0.5))
        box.points["Part Flags"] = Integer(CONSTRUCTION)
        box.faces.delete("Only Faces")
        result = preview + box.switch_false(show_box)
        result.bundle = bundle
        result.out()

    # ===========================================================================
    # Drawer resource
    # ===========================================================================

    @modifier("Drawer")
    def drawer():
        """## Define and preview one drawer.

        :width: 600

        - Use the Resources object for the facade Board and handle.
        - Generate one facade: no source geometry, resizing, double doors or hinge choice in the UI.
        - Store Inside/Outside placement and the two resolved margins.
        - Handles are centered horizontally and vertically by default.
        - The optional open-top box uses 20 mm side, 10 mm bottom and 15 mm top clearance.
        - Preview size and linear opening are not stored in the definition.
        """
        geo = Geometry()
        obj = Object(None, "Resources", tip="Object supplying Board resources and the handle.")
        resource_geo = obj.info().geometry
        resources = Resources._get_resources_bundle(resource_geo)
        board = String("Board", "Board", tip="Board used for the drawer facade.")
        rotate_grain = Boolean(False, "Rotate Grain", tip="Rotate the facade grain by 90 degrees.")
        inside = Boolean.MenuSwitch({"Inside": True, "Outside": False},
            menu=Input("Placement", expanded=True))
        with Panel("Inside Margin"):
            inside_margin = Resources._value_entry(resources,
                filter=Input("Filter", hide_in_modifier=True)).link_inputs()
            Menu.Input("Filter", panel="Inside Margin").default_value = "All"
            Menu.Input("Option", panel="Inside Margin").default_value = "Margin"
        with Panel("Outside Margin"):
            outside_margin = Resources._value_entry(resources,
                filter=Input("Filter", hide_in_modifier=True)).link_inputs()
            Menu.Input("Filter", panel="Outside Margin").default_value = "All"
            Menu.Input("Option", panel="Outside Margin").default_value = "Door Margin"
        with Panel("Handle"):
            has_handle = Boolean(False, "Has Handle", tip="Add the handle supplied by the Resources object.")
            center_vertical = Boolean(True, "Center Vertically", tip="Center the handle in the facade height.")
            from_bottom = Boolean.MenuSwitch({"Top": False, "Bottom": True},
                menu=Input("Vertical Reference", tip="Edge used when vertical centering is disabled."))
            vertical = Float.Distance(0.05, "Handle Vertical", tip="Distance from the selected edge to the handle center.")
            center_horizontal = Boolean(True, "Center Horizontally", tip="Center the handle in the facade width.")
            side = Float.Distance(0.05, "Handle Side", tip="Distance from the right edge when horizontal centering is disabled.")
        with Panel("Box"):
            use_box = Boolean(True, "Box", tip="Build an open-top drawer box behind the facade.")
            thickness = Float.Distance(0.015, "Box Thickness", tip="Thickness of the five box panels.")
            material = Material(Resources.board_material(), "Box Material", tip="Material of the drawer box.")
            side_margin = Float.Distance(0.02, "Side Clearance", tip="Clearance on each side inside the block.")
            bottom_margin = Float.Distance(0.01, "Bottom Clearance", tip="Clearance under the box.")
            top_margin = Float.Distance(0.015, "Top Clearance", tip="Clearance above the box.")
        with Bundle() as box:
            use_box.out("Enabled")
            Float.Switch(use_box, 0, thickness).out("Thickness")
            Material.Switch(use_box, None, material).out("Material")
            Float.Switch(use_box, 0, side_margin).out("Side Clearance")
            Float.Switch(use_box, 0, bottom_margin).out("Bottom Clearance")
            Float.Switch(use_box, 0, top_margin).out("Top Clearance")
        with Bundle() as definition:
            String.Out("Drawer", "Type")
            Boolean.Out(False, "Use Geometry")
            Boolean.Out(True, "Resizable")
            Boolean.Out(False, "Double")
            Boolean.Out(False, "Hinge Right")
            board.out("Board")
            rotate_grain.out("Rotate Grain")
            inside.out("Inside")
            Float.Switch(inside, 0, inside_margin).out("Inside Margin")
            Float.Switch(inside, outside_margin, 0).out("Outside Margin")
            has_handle.out("Has Handle")
            Boolean.Switch(has_handle, False, center_vertical).out("Center Vertically")
            Boolean.Switch(has_handle & center_vertical.bnot(), False, from_bottom).out("Handle From Bottom")
            Float.Switch(has_handle & center_vertical.bnot(), 0, vertical).out("Handle Vertical")
            Boolean.Switch(has_handle, False, center_horizontal).out("Center Horizontally")
            Float.Switch(has_handle & center_horizontal.bnot(), 0, side).out("Handle Side")
            box.out("Box")
        bundle = Bundle(geo.bundle)
        bundle["Resources"] = resources
        bundle["handle"] = resource_geo.bundle["handle", Bundle]
        bundle["Drawer"] = definition
        carrier = Geometry.Join()
        carrier.bundle = bundle
        with Panel("Preview"):
            size = Vector((0.6, 0.6, 0.2), "Preview Size", tip="Block dimensions used for preview only.")
            show_box = Boolean(True, "Preview Box")
            opening = Float.Distance(0, "Opening", 0, tip="Drawer travel toward the front, in scene length units.")
            opening.pin_gizmo = True
        preview = Resources._create_drawer(carrier, drawer=definition,
            outer_position=0, outer_size=size, inner_position=0, inner_size=size, opening=opening)
        frame = Mesh.Cube(size=size).transform(translation=size.scale(0.5))
        frame.points["Part Flags"] = Integer(CONSTRUCTION)
        frame.faces.delete("Only Faces")
        result = preview + frame.switch_false(show_box)
        result.bundle = bundle
        result.out()

    # ===========================================================================
    # Shared door and drawer facade
    # ===========================================================================

    @group()
    def _facade():
        """## Build one door leaf or drawer facade.

        :width: 600

        - Read the supplied Door definition; no source object is needed here.
        - Use the stored Geometry or generate a Board panel through _create_panel.
        - The main Geometry input supplies Resources and the handle bundle.
        - Resizable affects only the selected mesh; preserve its thickness when resizing.
        - Non-resizable meshes keep their dimensions; no compatibility checks are made.
        - Return the facade in YZ: thickness along X, width along Y, height along Z.
        - Supply the block's Outer and Inner positions and sizes.
        - Inside uses the Inner opening, reduced by Inside Margin on each edge.
        - The inside facade front is flush with the block front.
        - Outside uses the Outer bounds, reduced by Outside Margin on each edge.
        - The outside facade rear rests against the block front.
        - Has Handle adds geometry from the input bundle handle["Geometry"].
        - Handle geometry faces +X; place its rear face against the facade front.
        - Handle Vertical is measured from the selected top or bottom edge to the handle center.
        - Center Vertically overrides the edge reference for drawer facades.
        - Center Horizontally ignores Handle Side; otherwise measure from the edge opposite the hinge.
        - Opening rotates the facade and handle together around the vertical hinge axis.
        - The caller handles double doors.
        """
        geo = Geometry()
        door = Bundle(None, "Door")
        use_geometry = door["Use Geometry", Boolean]
        xz_plane = door["XZ Plane", Boolean]
        resizable = door["Resizable", Boolean]
        board_name = door["Board", String]
        rotate_grain = door["Rotate Grain", Boolean]
        outer_pos = Vector(0, "Outer Position")
        outer_size = Vector((0.6, 0.6, 0.72), "Outer Size")
        inner_pos = Vector((0.02, 0.02, 0.02), "Inner Position")
        inner_size = Vector((0.58, 0.56, 0.68), "Inner Size")
        opening = Float.Angle(0, "Opening", 0, pi)
        show_gizmo = Boolean(False, "Show Gizmo")
        inside = door["Inside", Boolean]
        inside_margin = door["Inside Margin", Float]
        outside_margin = door["Outside Margin", Float]

        with Layout("Facade Dimensions"):
            opening_pos = Vector.Switch(inside, outer_pos, inner_pos)
            opening_size = Vector.Switch(inside, outer_size, inner_size)
            margin = Float.Switch(inside, outside_margin, inside_margin)
            width = opening_size.y - 2 * margin
            height = opening_size.z - 2 * margin

        with Layout("Source Mesh"):
            mesh = Mesh(Geometry(door["Geometry", Geometry]).realize())
            mesh.faces["Part Flags"] = Integer("Part Flags") | FACE | CUSTOM_ELEMENT
            mesh.transform(rotation=Vector.Switch(xz_plane, 0, (0, 0, pi / 2)))
            bounds = mesh.bounding_box()
            source_size = bounds.max_ - bounds.min_
            mesh.transform(translation=-bounds.min_)
            scale = Vector.Switch(resizable, (1, 1, 1),
                (1, width / source_size.y, height / source_size.z))
            mesh.transform(scale=scale)

        with Layout("Board Panel"):
            board = Resources._get_resources_bundle(geo)["Board_" + board_name, Bundle]
            panel = Resources._create_panel(
                orient=2, rotate_grain=rotate_grain,
                position=0, size=Vector((board["Thickness", Float], width, height)),
                material=board["Material", Material], board_id=board["Board ID", Integer], part_flags=FACE_PANEL)
        facade = Geometry.Switch(use_geometry, panel, mesh)

        has_handle = door["Has Handle", Boolean]
        hinge_right = door["Hinge Right", Boolean]
        centered_vertical = door["Center Vertically", Boolean]
        vertical = door["Handle Vertical", Float]
        from_bottom = door["Handle From Bottom", Boolean]
        centered = door["Center Horizontally", Boolean]
        side = door["Handle Side", Float]

        with Layout("Handle Placement"):
            size = facade.bounding_box().max_
            y = Float.Switch(hinge_right, size.y - side, side)
            y = Float.Switch(centered, y, size.y / 2)
            z = Float.Switch(from_bottom, size.z - vertical, vertical)
            z = Float.Switch(centered_vertical, z, size.z / 2)
            handle_bundle = geo.bundle["handle", Bundle]
            handle = Geometry(handle_bundle["Geometry", Geometry]).realize()
            bounds = handle.bounding_box()
            center = (bounds.min_ + bounds.max_).scale(0.5)
            handle.transform(translation=Vector((size.x, y, z))
                             - Vector((bounds.min_.x, center.y, center.z)))
            facade += handle.switch_false(has_handle & handle_bundle.exists)

        front = outer_pos.x + outer_size.x
        rear = Float.Switch(inside, front, front - size.x)
        facade.transform(translation=Vector((rear, opening_pos.y + margin, opening_pos.z + margin)))
        hinge_y = opening_pos.y + margin + Float.Switch(hinge_right, 0, size.y)
        pivot = Vector((rear, hinge_y, opening_pos.z + margin))
        gizmo = opening.dial_gizmo(
            position=pivot + Vector((0, 0, size.z / 2)),
            up=Vector.Switch(hinge_right, (0, 0, -1), (0, 0, 1)),
            screen_space=False, radius=size.y / 2)
        limited_opening = opening.max(0).min(pi)
        angle = Float.Switch(hinge_right, -limited_opening, limited_opening)
        facade.transform(translation=-pivot)
        facade.transform(rotation=Vector((0, 0, angle)))
        facade.transform(translation=pivot)
        facade += gizmo.switch_false(show_gizmo)
        facade.bundle = geo.bundle
        facade.out()

    @group()
    def _create_door():
        """## Construct a single or double door from its definition.

        :width: 600

        - Use the same block bounds and definition for preview and Set Door.
        - Side is supplied by the caller: 0 Left, 1 Right, 2 Double.
        - Handle Level is measured from the Assembly ground, before its placement transform.
        - Double doors share the available width, leaving Double Gap between leaves.
        - Each leaf uses _facade; handles face the central opening on double doors.
        - Opening controls a single door or the left leaf; Second Opening controls the right leaf.
        - Angles are limited to 0...pi; zero preserves the closed position and positive angles open outward.
        """
        geo = Geometry()
        door = Bundle(None, "Door")
        outer_pos = Vector(None, "Outer Position")
        outer_size = Vector(None, "Outer Size")
        inner_pos = Vector(None, "Inner Position")
        inner_size = Vector(None, "Inner Size")
        opening = Float.Angle(0, "Opening", 0, pi)
        second_opening = Float.Angle(0, "Second Opening", 0, pi)
        door_side = Integer(0, "Side", 0, 2)
        handle_level = Float.Distance(1.0, "Handle Level")
        inside = door["Inside", Boolean]
        opening_pos = Vector.Switch(inside, outer_pos, inner_pos)
        margin = Float.Switch(inside, door["Outside Margin", Float], door["Inside Margin", Float])
        door = Bundle(door)
        door["Center Vertically"] = Boolean(False)
        door["Handle From Bottom"] = Boolean(True)
        door["Handle Vertical"] = handle_level - opening_pos.z - margin
        is_double = door_side == 2
        single_definition = Bundle(door)
        single_definition["Hinge Right"] = door_side == 1
        single = Resources._facade(geo, door=single_definition,
            outer_position=outer_pos, outer_size=outer_size,
            inner_position=inner_pos, inner_size=inner_size, opening=opening, show_gizmo=is_double.bnot())
        inside = door["Inside", Boolean]
        opening_pos = Vector.Switch(inside, outer_pos, inner_pos)
        opening_size = Vector.Switch(inside, outer_size, inner_size)
        margin = Float.Switch(inside, door["Outside Margin", Float], door["Inside Margin", Float])
        gap = door["Double Gap", Float]
        width = (opening_size.y - 2 * margin - gap) / 2
        double = Geometry.Join()
        for i in range(2):
            leaf = Bundle(door)
            leaf["Hinge Right"] = Boolean(i == 1)
            y = opening_pos.y + i * (width + gap)
            double += Resources._facade(geo, door=leaf,
                outer_position=Vector((outer_pos.x, y, outer_pos.z)),
                outer_size=Vector((outer_size.x, width + 2 * margin, outer_size.z)),
                inner_position=Vector((inner_pos.x, y, inner_pos.z)),
                inner_size=Vector((inner_size.x, width + 2 * margin, inner_size.z)),
                opening=opening if i == 0 else second_opening, show_gizmo=is_double)
        result = Mesh(Geometry.Switch(is_double, single, double))
        result.faces["Part Flags"] = Integer("Part Flags") | DOOR
        result.out()

    @group()
    def _create_drawer_box():
        """## Build a drawer box from five panels, without a top.

        :width: 600

        - Position is the rear, left, bottom corner of the box.
        - Bottom covers the sides; front and back fit between the sides.
        - Classify the whole box as DRAWER_BOX, without PANEL or panel-role bits.
        - Board ID is 0: the box is excluded from the cut sheet.
        """
        position = Vector(0, "Position")
        size = Vector((0.6, 0.56, 0.175), "Size")
        thick = Float.Distance(0.015, "Thickness")
        material = Material(None, "Material")
        d, w, h = size.xyz
        panels = (
            (1, (0, 0, 0), (d, w, thick)),
            (0, (0, 0, thick), (d, thick, h - thick)),
            (0, (0, w - thick, thick), (d, thick, h - thick)),
            (2, (0, thick, thick), (thick, w - 2 * thick, h - thick)),
            (2, (d - thick, thick, thick), (thick, w - 2 * thick, h - thick)),
        )
        result = Geometry.Join()
        for orient, offset, panel_size in panels:
            result += Resources._create_panel(orient=orient,
                position=position + Vector(offset), size=Vector(panel_size), material=material)
        result = Mesh(result)
        result.faces["Part Flags"] = Integer(DRAWER_BOX)
        result.faces["Board ID"] = Integer(0)
        result.out()

    @group()
    def _create_drawer():
        """## Construct a drawer and move it along X.

        :width: 600

        - Reuse _facade for the facade and handle.
        - Fit the optional box inside the block, directly behind the facade.
        - Opening moves the facade, handle and box together toward +X.
        - Negative opening values are clamped to zero: the drawer cannot move behind its closed position.
        - A linear gizmo controls the same distance in previews and instances.
        """
        geo = Geometry()
        drawer = Bundle(None, "Drawer")
        outer_pos = Vector(None, "Outer Position")
        outer_size = Vector(None, "Outer Size")
        inner_pos = Vector(None, "Inner Position")
        inner_size = Vector(None, "Inner Size")
        opening = Float.Distance(0, "Opening", 0)
        travel = opening.max(0)
        facade = Resources._facade(geo, door=drawer,
            outer_position=outer_pos, outer_size=outer_size,
            inner_position=inner_pos, inner_size=inner_size)
        board = Resources._get_resources_bundle(geo)["Board_" + drawer["Board", String], Bundle]
        front = outer_pos.x + outer_size.x
        rear = Float.Switch(drawer["Inside", Boolean], front, front - board["Thickness", Float])
        definition = drawer["Box", Bundle]
        side = definition["Side Clearance", Float]
        bottom = definition["Bottom Clearance", Float]
        top = definition["Top Clearance", Float]
        position = inner_pos + Vector((0, side, bottom))
        size = Vector((rear - inner_pos.x, inner_size.y - 2 * side, inner_size.z - bottom - top))
        box = Resources._create_drawer_box(position=position, size=size,
            thickness=definition["Thickness", Float], material=definition["Material", Material])
        result = facade + box.switch_false(definition["Enabled", Boolean])
        result.transform(translation=Vector((travel, 0, 0)))
        gizmo = opening.linear_gizmo(
            position=Vector((front + travel, inner_pos.y + inner_size.y / 2, inner_pos.z + inner_size.z / 2)),
            direction=(1, 0, 0))
        result += gizmo
        result.bundle = geo.bundle
        result.out()


class Build(Package):

    prefix = "Build"

    # ===========================================================================
    # Assembly resources, placement and display
    # ===========================================================================

    @modifier("Assembly", prefix=False)
    def assembly():
        """## Define an assembly from shared resources.

        :width: 600

        - Select the Resources object shared by the furniture parts.
        - Forward its bundle, including Resources and the handle definition.
        - Placement stores the Transform matrix built from Origin and Rotation.
        - Display stores global and per-axis dimension visibility, blocks, decoration and doors.
        - Cote axes refer to the measured axes in the Assembly local frame; all Show options default to True.
        - Preserve the input geometry; placement and display are stored for final processing.
        - Each assembly can use the same resources with independent placement and display settings.
        """
        geo = Geometry()
        obj = Object(None, "Resources", tip="Object supplying the shared resources for this assembly.")
        source = obj.info().geometry
        with Panel("Placement"):
            origin = Vector(0, "Origin", tip="Position of the assembly's local origin.")
            #rotation = Rotation(0, "Rotation", tip="Orientation of the assembly's local X, Y and Z axes.")
            rot_z = Float.Angle(0, "Rotation", tip="Orientation of the assembly.")
            rotation = Rotation((0, 0, rot_z))

        with Panel("Display"):
            show_cotes = Boolean(True, "Show Cotes", tip="Show the assembly's dimensions.")
            show_cotes_x = Boolean(True, "Show Cotes X", tip="Show dimensions measured along the Assembly local X axis.")
            show_cotes_y = Boolean(True, "Show Cotes Y", tip="Show dimensions measured along the Assembly local Y axis.")
            show_cotes_z = Boolean(True, "Show Cotes Z", tip="Show dimensions measured along the Assembly local Z axis.")
            show_blocks = Boolean(True, "Show Blocks", tip="Show the assembly's block visualizations.")
            show_decoration = Boolean(True, "Show Decoration", tip="Show decorative geometry.")
            show_doors = Boolean(True, "Show Doors", tip="Show the assembly's doors.")
        with Bundle() as placement:
            String.Out("Placement", "Type")
            Matrix.CombineTransform(translation=origin, rotation=rotation).out("Transform")
        with Bundle() as display:
            String.Out("Display", "Type")
            show_cotes.out("Show Cotes")
            show_cotes_x.out("Show Cotes X")
            show_cotes_y.out("Show Cotes Y")
            show_cotes_z.out("Show Cotes Z")
            show_blocks.out("Show Blocks")
            show_decoration.out("Show Decoration")
            show_doors.out("Show Doors")
        bundle = Bundle(source.bundle)
        bundle["Resources"] = Resources._get_resources_bundle(source)
        bundle["Placement"] = placement
        bundle["Display"] = display
        geo.bundle = bundle
        geo.out()

    @group()
    def _finalize():
        """## Filter and place new local geometry, then append it.

        :width: 600

        - Read Placement and Display from the updated main geometry bundle.
        - Filter and transform only New Geometry; never transform existing geometry again.
        - Keep Part Flags and Board ID unchanged and retain the main bundle.
        - Without assembly settings, keep all geometry and use the identity matrix.
        """
        geo = Geometry()
        new = Geometry(None, "New Geometry")
        bundle = geo.bundle
        placement = bundle["Placement", Bundle]
        transform = placement["Transform", Matrix]
        transform.switch_false(transform.exists, Matrix.CombineTransform())
        display = bundle["Display", Bundle]
        show_cotes = display["Show Cotes", Boolean]
        show_cotes.switch_false(show_cotes.exists, True)
        show_blocks = display["Show Blocks", Boolean]
        show_blocks.switch_false(show_blocks.exists, True)
        show_decoration = display["Show Decoration", Boolean]
        show_decoration.switch_false(show_decoration.exists, True)
        show_doors = display["Show Doors", Boolean]
        show_doors.switch_false(show_doors.exists, True)
        flags = Integer("Part Flags")
        cotes = (flags & COTES) != 0
        hidden = cotes & show_cotes.bnot()
        for axis, flag in (("X", COTE_X), ("Y", COTE_Y), ("Z", COTE_Z)):
            show_axis = display["Show Cotes " + axis, Boolean]
            show_axis.switch_false(show_axis.exists, True)
            hidden |= cotes & ((flags & flag) != 0) & show_axis.bnot()
        hidden |= ((flags & CONSTRUCTION) != 0) & cotes.bnot() & show_blocks.bnot()
        hidden |= ((flags & DECORATION) != 0) & show_decoration.bnot()
        hidden |= ((flags & DOOR) != 0) & show_doors.bnot()
        new = Geometry(Mesh(new).points(hidden).delete())
        visible = (new.domain_size(component='MESH') + new.domain_size(component='CURVE')
                   + new.domain_size(component='POINTCLOUD') + new.domain_size(component='INSTANCES')) > 0
        new = new.switch_false(visible)
        new.transform(transform=transform, mode="Matrix")
        result = geo + new
        result.bundle = bundle
        result.out()

    # ---------------------------------------------------------------------------
    # Define a block
    # ---------------------------------------------------------------------------

    @group()
    def _get_blocks_bundle():
        """## Read the block list.

        :width: 600

        - Entry zero is the enclosing block.
        - If the list is missing or empty, return one empty unit block.
        """
        geo_bundle = Bundle(None, "Bundle")

        with Bundle() as root:
            Boolean.Out(False, "Divided")
            Vector.Out(0, "Outer Position")
            Vector.Out(1, "Outer Size")
            Vector.Out(0, "Inner Position")
            Vector.Out(1, "Inner Size")

        blocks = geo_bundle["Blocks", Bundle]
        defaults = Bundle.List(root)
        blocks.switch_false(blocks.exists, defaults)
        blocks.switch(blocks.list_length() == 0, defaults)
        blocks.out("Blocks")

    @group()
    def _define_block():
        """## Store a block in the geometry bundle.

        :width: 600

        - Store Outer Position, Outer Size, Inner Position, Inner Size and Divided.
        - The list position is the block index; entry zero is the enclosing block.
        - Replace an existing entry or append at the end of the list.
        - A standalone panel has zero Inner Size, with Inner Position at its origin.
        """
        geo_bundle = Bundle(None, "Bundle")
        index = Integer(0, "Index", 0)
        divided = Boolean(False, "Divided")
        outer_position = Vector(None, "Outer Position")
        outer_size = Vector(None, "Outer Size")
        inner_position = Vector(None, "Inner Position")
        inner_size = Vector(None, "Inner Size")

        blocks = Build._get_blocks_bundle(geo_bundle)
        count = blocks.list_length()
        index = index.min(count)

        with Bundle() as block:
            divided.out("Divided")
            outer_position.out("Outer Position")
            outer_size.out("Outer Size")
            inner_position.out("Inner Position")
            inner_size.out("Inner Size")

        with Closure() as replacement:
            item_index = Integer(0, "Index")
            Bundle.Switch(item_index == index,
                          blocks.get_list_item(item_index), block).out("Block")
        updated = Bundle(replacement.to_list(count))
        appended = Bundle(blocks)
        appended.list_append(block)
        blocks = Bundle.Switch(index == count, updated, appended)

        geo_bundle["Blocks"] = blocks
        geo_bundle.out("Bundle")

    # ---------------------------------------------------------------------------
    # Read block dims
    # ---------------------------------------------------------------------------

    @group()
    def _block_info():

        geo = Geometry()
        geo_bundle = geo.bundle
        is_inner = Boolean(False, "Inner")
        index = Integer(0, "Index", 0)

        blocks = Build._get_blocks_bundle(geo_bundle)
        block = blocks.get_list_item(index)
        prefix = String.Switch(is_inner, "Outer", "Inner")
        position = block[prefix + " Position", Vector]
        size = block[prefix + " Size", Vector]
        position.switch_false(position.exists, Vector(0))
        size.switch_false(size.exists, Vector(1))

        divided = block["Divided", Boolean]
        inner_size = block["Inner Size", Vector]
        sx, sy, sz = inner_size.xyz
        divisible = (index < blocks.list_length()) & divided.bnot()
        divisible &= (sx > 0) & (sy > 0) & (sz > 0)

        position.out("Position")
        size.out("Size")

        x, y, z = position.xyz
        x.out("Rear")
        y.out("Left")
        z.out("Bottom")

        x, y, z = (position + size).xyz
        x.out("Front")
        y.out("Right")
        z.out("Top")

        x, y, z = size.xyz
        x.out("Depth")
        y.out("Width")
        z.out("Height")

        divided.out("Divided")
        divisible.out("Divisible")

        Resources._get_resources_bundle(geo).out("Resources")

    # ===========================================================================
    # Ask for position
    # ===========================================================================

    @group()
    def _rear_entry():
        res_bundle = Bundle(None, "Resources")

        with Panel("Depth Position"):
            use_element = Boolean.MenuSwitch(
                {"Value": False, "Element": True},
                menu=Input("Pos", default="Value", optional_label=True, expanded=True),
            )
            value = Resources._value_entry(
                res_bundle, filter=Input("Pos X", hide_in_modifier=True),
            ).link_inputs()
            Menu.Input("Pos X").default_value = "Pos X"
            obj = Object(None, "Element")
            factor = Float.Factor(1, "Rear-Front", 0, 1)
            offset = Float.Input("Offset", panel="Depth Position")
            node = Build._block_info(obj.info().geometry).node
            element_value = factor.interpolate(node.rear, node.front) + offset
            Float.Switch(use_element, value, element_value).out()

    @group()
    def _left_entry():
        res_bundle = Bundle(None, "Resources")

        with Panel("Lateral"):
            right = Boolean.MenuSwitch({"Left": False, "Right": True},
                menu=Input("Side", default="Left", expanded=True,
                           tip="Select the edge positioned by the lateral value."), default_menu="Left")
            use_element = Boolean.MenuSwitch(
                {"Value": False, "Element": True},
                menu=Input("Pos", default="Value", optional_label=True, expanded=True),
            )
            value = Resources._value_entry(
                res_bundle, filter=Input("Pos Y", hide_in_modifier=True),
            ).link_inputs()
            Menu.Input("Pos Y").default_value = "Pos Y"
            obj = Object(None, "Element")
            factor = Float.Factor(1, "Left-Right", 0, 1)
            offset = Float.Input("Offset", panel="Lateral")
            node = Build._block_info(obj.info().geometry).node
            element_value = factor.interpolate(node.left, node.right) + offset
            Float.Switch(use_element, value, element_value).out()
            right.out("Right")

    @group()
    def _bottom_entry():
        res_bundle = Bundle(None, "Resources")

        with Panel("Elevation"):
            top = Boolean.MenuSwitch(
                {"Bottom": False, "Top": True},
                menu=Input("Side", default="Bottom", expanded=True,
                    tip="Select the edge positioned by the elevation value."),
                default_menu="Bottom")
            use_element = Boolean.MenuSwitch(
                {"Value": False, "Element": True},
                menu=Input("Pos", default="Value", optional_label=True, expanded=True),
            )
            value = Resources._value_entry(
                res_bundle, filter=Input("Pos Z", hide_in_modifier=True),
            ).link_inputs()
            Menu.Input("Pos Z").default_value = "Pos Z"
            obj = Object(None, "Element")
            factor = Float.Factor(1, "Bottom-Top", 0, 1)
            offset = Float.Input("Offset", panel="Elevation")
            node = Build._block_info(obj.info().geometry).node
            element_value = factor.interpolate(node.bottom, node.top) + offset
            Float.Switch(use_element, value, element_value).out()
            top.out("Top")

    # ===========================================================================
    # Ask for dimenions
    # ===========================================================================

    @group()
    def _depth_entry():
        res_bundle = Bundle(None, "Resources")
        rear = Float.Distance(0.0, "Rear")

        with Panel("Depth"):
            use_target = Boolean.MenuSwitch(
                {"Depth": False, "Target": True},
                menu=Input("Type", default="Depth", optional_label=True, expanded=True),
            )
            use_element = Boolean.MenuSwitch(
                {"Value": False, "Element": True},
                menu=Input("Dim", default="Value", optional_label=True, expanded=True),
            )
            dim_ = Resources._value_entry(res_bundle, filter=Input("Dim X", hide_in_modifier=True)).link_inputs()
            Menu.Input("Dim X").default_value = "Dim X"
            pos_ = Resources._value_entry(res_bundle, filter=Input("Pos X", hide_in_modifier=True)).link_inputs(reuse=False)
            Menu.Input("Pos X").default_value = "Pos X"

            Float.Input("Value", panel="Depth").default_value = 0.4
            obj = Object(None, "Element")
            factor = Float.Factor(1, "Rear-Front", 0, 1)
            offset = Float.Input("Offset", panel="Depth")
            node = Build._block_info(obj.info().geometry).node
            value = Float.Switch(use_target, dim_, pos_ - rear)
            element_value = Float.Switch(
                use_target, node.depth,
                factor.interpolate(node.rear, node.front) - rear,
            ) + offset
            Float.Switch(use_element, value, element_value).out()

    @group()
    def _width_entry():
        """## Compute width from a lateral edge or an opposite-edge target.

        :width: 600

        - Left: width is Target minus Lateral; Right: width is Lateral minus Target.
        - Direct and referenced widths keep their original interpretation.
        - Reference factors still select the physical Left/Right point of the referenced block.
        """
        res_bundle = Bundle(None, "Resources")
        lateral = Float.Distance(0.0, "Lateral")
        right = Boolean(False, "Right")

        with Panel("Width"):
            use_target = Boolean.MenuSwitch(
                {"Width": False, "Target": True},
                menu=Input("Type", default="Width", optional_label=True, expanded=True),
            )
            use_element = Boolean.MenuSwitch(
                {"Value": False, "Element": True},
                menu=Input("Dim", default="Value", optional_label=True, expanded=True),
            )
            dim_ = Resources._value_entry(res_bundle, filter=Input("Dim Y", hide_in_modifier=True)).link_inputs()
            Menu.Input("Dim Y").default_value = "Dim Y"
            pos_ = Resources._value_entry(res_bundle, filter=Input("Pos Y", hide_in_modifier=True)).link_inputs(reuse=False)
            Menu.Input("Pos Y").default_value = "Pos Y"

            Float.Input("Value", panel="Width").default_value = 0.6
            obj = Object(None, "Element")
            factor = Float.Factor(1, "Left-Right", 0, 1)
            offset = Float.Input("Offset", panel="Width")
            node = Build._block_info(obj.info().geometry).node
            target_width = Float.Switch(right, pos_ - lateral, lateral - pos_)
            value = Float.Switch(use_target, dim_, target_width)
            element_value = Float.Switch(
                use_target, node.width,
                Float.Switch(right, factor.interpolate(node.left, node.right) - lateral,
                             lateral - factor.interpolate(node.left, node.right)),
            ) + offset
            Float.Switch(use_element, value, element_value).out()

    @group()
    def _height_entry():
        res_bundle = Bundle(None, "Resources")
        elevation = Float.Distance(0.0, "Elevation")
        top = Boolean(False, "Top")

        with Panel("Height"):
            use_target = Boolean.MenuSwitch(
                {"Height": False, "Target": True},
                menu=Input("Type", default="Height", optional_label=True, expanded=True),
            )
            use_element = Boolean.MenuSwitch(
                {"Value": False, "Element": True},
                menu=Input("Dim", default="Value", optional_label=True, expanded=True),
            )
            dim_ = Resources._value_entry(res_bundle, filter=Input("Dim Z", hide_in_modifier=True)).link_inputs()
            Menu.Input("Dim Z").default_value = "Dim Z"
            pos_ = Resources._value_entry(res_bundle, filter=Input("Pos Z", hide_in_modifier=True)).link_inputs(reuse=False)
            Menu.Input("Pos Z").default_value = "Pos Z"

            Float.Input("Value", panel="Height").default_value = 1.0
            obj = Object(None, "Element")
            factor = Float.Factor(1, "Bottom-Top", 0, 1)
            offset = Float.Input("Offset", panel="Height")
            node = Build._block_info(obj.info().geometry).node
            target_height = Float.Switch(top, pos_ - elevation, elevation - pos_)
            value = Float.Switch(use_target, dim_, target_height)
            element_value = Float.Switch(
                use_target, node.height,
                Float.Switch(top, factor.interpolate(node.bottom, node.top) - elevation,
                             elevation - factor.interpolate(node.bottom, node.top)),
            ) + offset
            Float.Switch(use_element, value, element_value).out()

    # ===========================================================================
    # An empty block
    # ===========================================================================

    @modifier("Block", prefix=False)
    def block():
        """## Create an empty block.

        :width: 600

        - Define position and dimensions with absolute values or references to existing blocks.
        - Lateral selects Left/Right and Elevation selects Bottom/Top.
        - Stored block positions remain the minimum corner.
        - Outer and Inner bounds are identical: no panels occupy the block.
        - The preview displays the block edges; the Assembly supplies resources, placement and display settings.
        """

        ref_obj = Object(None, "Assembly", tip="Object with a modifier 'Assembly' to define resources and position.")
        resource_geo = ref_obj.info().geometry
        res_bundle = Resources._get_resources_bundle(resource_geo)

        with Layout("Position"):
            pos_x = Build._rear_entry(res_bundle).link_inputs()
            pos_y = Build._left_entry(res_bundle).link_inputs()
            right = pos_y.node.right
            pos_z = Build._bottom_entry(res_bundle).link_inputs()
            top = pos_z.node.top

        with Layout("Size"):
            depth = Build._depth_entry(res_bundle, pos_x).link_inputs()
            width = Build._width_entry(res_bundle, pos_y, right=right).link_inputs()
            height = Build._height_entry(res_bundle, pos_z, top=top).link_inputs()

        with Layout("Create the block"):
            left = Float.Switch(right, pos_y, pos_y - width)
            bottom = Float.Switch(top, pos_z, pos_z - height)
            position = Vector((pos_x, left, bottom))
            size = Vector((depth, width, height))

            geo = Mesh.Cube(size=size).transform(translation=position + size.scale(0.5))
            geo.points["Part Flags"] = Integer(CONSTRUCTION)
            geo.faces.delete("Only Faces")

            geo.bundle = Build._define_block(
                resource_geo.bundle, outer_position=position, outer_size=size,
                inner_position=position, inner_size=size)
        
        # Copy resources : the geometry can become a new reference for ressources
        geo = Resources._set_resources_bundle(geo, res_bundle)
        main = Geometry.Join()
        main.bundle = geo.bundle
        Build._finalize(main, geo).out()

    # ===========================================================================
    # A single panel
    # ===========================================================================

    @modifier("Panel")
    def panel():
        """## Create a single positioned panel.

        :width: 600

        - The selected Board resource supplies thickness and material.
        - Define position and dimensions with absolute values or references to existing blocks.
        - Orientation selects Side, Top or Face; Alignment positions the thickness.
        - Rotate Grain turns the texture by 90 degrees.
        - The panel is stored as a block with zero Inner Size, so it cannot be divided.
        """

        geo = Geometry()

        ref_obj = Object(None, "Assembly", tip="Object with a modifier 'Assembly' to define resources and position.")
        resource_geo = ref_obj.info().geometry
        res_bundle = Resources._get_resources_bundle(resource_geo)

        with Layout("Get the board"):
            board_name = String("Board", "Board")
            board = res_bundle["Board_" + board_name, Bundle]

            (board.exists.bnot() & (board_name.length() != 0)).warning("Board '" + board_name + "' not found.")

            thickness = board["Thickness", Float]
            material = board["Material", Material]            

        orient_idx = Integer.MenuSwitch({
            "Side" : 0,
            "Top"  : 1,
            "Face" : 2,
        }, menu = Input("Orientation", optional_label=True, expanded=True) )
        rotate_grain = Boolean(False, "Rotate Grain")
        align_fac = Float.Factor(0, "Alignment", 0, 1)

        with Layout("Position"):
            pos_x = Build._rear_entry(res_bundle).link_inputs()
            pos_y = Build._left_entry(res_bundle).link_inputs()
            right = pos_y.node.right
            pos_z = Build._bottom_entry(res_bundle).link_inputs()
            top = pos_z.node.top

            thick_adjust = align_fac*thickness
            pos_x.switch(orient_idx.face, pos_x - thick_adjust)
            pos_y.switch(orient_idx.side, pos_y + Float.Switch(right, -thick_adjust, thick_adjust))
            pos_z.switch(orient_idx.top, pos_z + Float.Switch(top, -thick_adjust, thick_adjust))

        with Layout("Size"):
            depth = Build._depth_entry(res_bundle, pos_x).link_inputs()
            depth.switch(orient_idx==2, thickness)
            width = Build._width_entry(res_bundle, pos_y, right=right).link_inputs()
            width.switch(orient_idx==0, thickness)
            height = Build._height_entry(res_bundle, pos_z, top=top).link_inputs()
            height.switch(orient_idx==1, thickness)

        with Layout("Create the block"):
            left = Float.Switch(right, pos_y, pos_y - width)
            bottom = Float.Switch(top, pos_z, pos_z - height)
            position = Vector((pos_x, left, bottom))
            size = Vector((depth, width, height))

        panel = Resources._create_panel(
            orient = orient_idx,
            rotate_grain = rotate_grain,
            position = position,
            size = size,
            material = material,
            board_id = board["Board ID", Integer],
            part_flags = Integer.IndexSwitch(SIDE_PANEL, FLAT_PANEL, FACE_PANEL, index=orient_idx),
        )

        panel.bundle = Build._define_block(
            resource_geo.bundle, outer_position=position, outer_size=size,
            inner_position=position, inner_size=0)

        # Copy resources : the geometry can become a new reference for ressources
        panel = Resources._set_resources_bundle(panel, res_bundle)
        main = Geometry.Join()
        main.bundle = panel.bundle
        Build._finalize(main, panel).out()        

    # ===========================================================================
    # Apply an element to an existing block
    # ===========================================================================

    @modifier("Cabinet")
    def set_element():
        """## Apply an element inside a block.

        :width: 600

        - Select a block index and an object carrying a typed Element definition.
        - Construct inside the available Inner bounds and update the remaining space.
        - Choose the element object resources or this object resources for construction.
        - Left, Right, Bottom and Top panels may be disabled individually.
        - Plinth is available only when the block bottom is at Z = 0.
        - Preserve Outer bounds, existing geometry, other blocks and this object resources.
        """
        geo = Geometry()
        index = Integer(0, "Index", 0,
            tip="Block index to receive the element; use Blocks Show Indices to display the available indices.")
        element_object = Object(None, "Element",
            tip="Object carrying an Element definition created by the Element modifier.")
        use_element_resources = Boolean(True, "Use Element Resources",
            tip="Use the element object's resources; otherwise use this object's resources.")

        bundle = geo.bundle
        blocks = Build._get_blocks_bundle(bundle)
        valid_index = bundle["Blocks", Bundle].exists & (index < blocks.list_length()) & (index >= 0)
        valid_index.bnot().error("Block index not found.")
        block = blocks.get_list_item(index)
        position = block["Inner Position", Vector]
        size = block["Inner Size", Vector]

        element_geometry = element_object.info().geometry
        definition = element_geometry.bundle["Element", Bundle]
        valid_element = definition.exists & (definition["Type", String] == "Element")
        valid_element.bnot().error("The selected object has no typed Element bundle.")
        valid = valid_index & valid_element
        definition = Bundle(definition)
        with Panel("Disable Panels"):
            for side in ("Left", "Right", "Bottom", "Top"):
                disable = Boolean(False, "Disable " + side,
                    tip="Omit the " + side.lower() + " panel without changing the element definition.")
                entry = Bundle(definition[side, Bundle])
                entry["Enabled"] = entry["Enabled", Boolean] & disable.bnot()
                definition[side] = entry

        use_plinth = Boolean.Switch(position.z == 0, False,
            Boolean(False, "Plinth", tip="Add a plinth from the selected resources; available only when the block bottom is at Z = 0."))
        resources = Bundle.Switch(use_element_resources,
            Resources._get_resources_bundle(geo),
            Resources._get_resources_bundle(element_geometry))
        constructed = Resources._create_element(
            definition, resources, position=position, size=size, plinth=use_plinth)
        updated = Build._define_block(
            bundle, index=index, divided=block["Divided", Boolean],
            outer_position=block["Outer Position", Vector],
            outer_size=block["Outer Size", Vector],
            inner_position=constructed.node.inner_position,
            inner_size=constructed.node.inner_size)
        bundle = Bundle.Switch(valid, bundle, updated)
        geo.bundle = bundle
        Build._finalize(geo, constructed.switch_false(valid)).out()

    # ===========================================================================
    # Apply a named door to a block
    # ===========================================================================

    @modifier("Door")
    def set_door():
        """## Apply a door object to an existing block.

        :width: 600

        - Select the block index; use Blocks Show Indices to display its number.
        - Read the selected object's Door definition, Resources and handle.
        - Choose Left, Right or Double independently from the model preview.
        - Handle Level uses a value or resource name measured from the Assembly ground.
        - Opening angles affect this instance only; positive angles open outward.
        - Preserve existing geometry, resources and block bounds.
        """
        geo = Geometry()
        index = Integer(0, "Index", 0,
            tip="Block receiving the door; use Blocks Show Indices to display block indices.")
        obj = Object(None, "Door", tip="Object carrying the Resource Door modifier.")
        door_side = Integer.MenuSwitch({"Left": 0, "Right": 1, "Double": 2},
            menu=Input("Side", default="Left", expanded=True,
                       tip="Choose left hinges, right hinges or double doors for this instance."))
        with Panel("Handle Level"):
            handle_level = Resources._value_entry(Resources._get_resources_bundle(geo),
                filter=Input("Filter", hide_in_modifier=True)).link_inputs()
            Menu.Input("Filter", panel="Handle Level").default_value = "Pos Z"
            Float.Input("Value", panel="Handle Level").default_value = 1.0
        opening = Float.Angle(0, "Opening", 0, pi, tip="Opening of a single door or the left leaf of a double door.")
        second_opening = Float.Angle(0, "Second Opening", 0, pi, tip="Opening of the right leaf of a double door.")
        opening.pin_gizmo = True
        second_opening.pin_gizmo = True
        block = Build._get_blocks_bundle(geo.bundle).get_list_item(index)
        door_geo = obj.info().geometry
        door = door_geo.bundle["Door", Bundle]
        facade = Resources._create_door(door_geo, door=door,
            outer_position=block["Outer Position", Vector], outer_size=block["Outer Size", Vector],
            inner_position=block["Inner Position", Vector], inner_size=block["Inner Size", Vector],
            side=door_side, handle_level=handle_level,
            opening=opening, second_opening=second_opening)
        Build._finalize(geo, facade).out()

    # ===========================================================================
    # Apply a drawer model to a block
    # ===========================================================================

    @modifier("Drawers")
    def set_drawer():
        """## Divide a block and apply one drawer per resulting block.

        :width: 600

        - Select the block index, Count and the object carrying Resource Drawer.
        - Count 1 uses the existing block without dividing it.
        - Reuse Block Divide for direction, even spacing or manual sizes.
        - Add one drawer for each block reported by the divider.
        - Opening controls all created drawers, with pinned linear gizmos.
        - Preserve existing geometry and Resources, and retain the divider's block list.
        """
        geo = Geometry()
        index = Integer(0, "Index", 0,
            tip="Block receiving the drawers; use Blocks Show Indices to display block indices.")
        count = Integer(1, "Count", 1, 10,
            tip="1: use the selected block without division; otherwise divide it into this many blocks.")
        obj = Object(None, "Drawer", tip="Object carrying the Resource Drawer modifier.")
        opening = Float.Distance(0, "Opening", 0, tip="Shared opening distance for the drawers created by this modifier.")
        opening.pin_gizmo = True
        model_geo = obj.info().geometry
        definition = model_geo.bundle["Drawer", Bundle]
        divided = Build.divide_block(geo, index=index, count=count).link_inputs()
        division = divided.node
        bundle = divided.bundle
        blocks = Build._get_blocks_bundle(bundle)
        for rep in repeat(division.count, drawers=Geometry.Join()):
            block = blocks.get_list_item(division.first_index + rep.iteration)
            rep.drawers += Resources._create_drawer(model_geo, drawer=definition,
                outer_position=block["Outer Position", Vector], outer_size=block["Outer Size", Vector],
                inner_position=block["Inner Position", Vector], inner_size=block["Inner Size", Vector], opening=opening)
        Build._finalize(divided, rep.drawers).out()

    # ===========================================================================
    # Filler aligned with a door model
    # ===========================================================================

    @modifier("Filler")
    def set_filler():
        """## Fill a block with a panel aligned with a door model.

        :width: 600

        - Select the empty block index and an object carrying Resource Door.
        - Reuse the model's Inside/Outside placement and resolved margins.
        - Build one fixed panel from this object's Board, without handles.
        - Align front faces even when the model and filler thicknesses differ.
        - Preserve the existing geometry, block bounds and Resources.
        """
        geo = Geometry()
        index = Integer(0, "Index", 0,
            tip="Empty block to fill; use Blocks Show Indices to display block indices.")
        obj = Object(None, "Door", tip="Door model supplying placement, margins and front alignment.")
        board_name = String("Board", "Board", tip="Board resource used to construct the filler.")
        rotate_grain = Boolean(False, "Rotate Grain", tip="Rotate the filler's wood grain by 90 degrees.")
        block = Build._get_blocks_bundle(geo.bundle).get_list_item(index)
        model_geo = obj.info().geometry
        model = model_geo.bundle["Door", Bundle]

        # Reuse facade placement while always constructing one Board panel.
        definition = Bundle(model)
        definition["Use Geometry"] = Boolean(False)
        definition["Board"] = board_name
        definition["Rotate Grain"] = rotate_grain
        definition["Has Handle"] = Boolean(False)
        filler = Resources._facade(geo, door=definition,
            outer_position=block["Outer Position", Vector], outer_size=block["Outer Size", Vector],
            inner_position=block["Inner Position", Vector], inner_size=block["Inner Size", Vector])

        model_board = Resources._get_resources_bundle(model_geo)["Board_" + model["Board", String], Bundle]
        source = Geometry(model["Geometry", Geometry]).realize()
        bounds = source.bounding_box()
        source_size = bounds.max_ - bounds.min_
        mesh_thickness = Float.Switch(model["XZ Plane", Boolean], source_size.x, source_size.y)
        model_thickness = Float.Switch(model["Use Geometry", Boolean],
            model_board["Thickness", Float], mesh_thickness)
        filler_thickness = Resources._get_resources_bundle(geo)["Board_" + board_name, Bundle]["Thickness", Float]
        offset = Float.Switch(model["Inside", Boolean], model_thickness - filler_thickness, 0)
        filler.transform(translation=Vector((offset, 0, 0)))

        Build._finalize(geo, filler).out()

    # ===========================================================================
    # Decoration
    # ===========================================================================

    @modifier("Decoration")
    def set_decoration():
        """## Place a decorative object inside a block.

        :width: 600

        - Select a block index; use Blocks Show Indices to display its number.
        - Scale the object before aligning its bounding box within the Inner bounds.
        - Alignment 0 uses the minimum edge, 0.5 centers, and 1 uses the maximum edge.
        - X is depth, Y is lateral and Z is elevation in the Assembly's local frame.
        - Offset allows overhang in depth, sideways or vertically, without clipping.
        - Tag the new mesh as DECORATION and apply Assembly placement and visibility.
        - Preserve existing geometry and blocks; stack modifiers to add more objects.
        """
        geo = Geometry()
        index = Integer(0, "Index", 0,
            tip="Block receiving the decoration; use Blocks Show Indices to display block indices.")
        obj = Object(None, "Object", tip="Object supplying the decorative geometry.")
        alignment = Vector((0.5, 0.5, 0), "Alignment", min_value=0, max_value=1,
            tip="XYZ: depth, lateral, elevation. 0: minimum edge; 0.5: center; 1: maximum edge.")
        offset = Vector(0, "Offset",
            tip="Adjustment in Assembly coordinates; allows overhang in depth and height.")
        scale = Vector(1, "Scale", tip="Scale the decoration before aligning it in the block.")
        block = Build._get_blocks_bundle(geo.bundle).get_list_item(index)
        decoration = Mesh(obj.info().geometry.realize())
        decoration.transform(scale=scale)
        bounds = decoration.bounding_box()
        size = bounds.max_ - bounds.min_
        position = block["Inner Position", Vector] + (block["Inner Size", Vector] - size) * alignment + offset
        decoration.transform(translation=position - bounds.min_)
        decoration.faces["Part Flags"] = Integer(DECORATION)
        decoration.faces["Board ID"] = Integer(0)
        Build._finalize(geo, decoration).out()

    # ===========================================================================
    # Divide a block
    # ===========================================================================

    @modifier("Block Divide", prefix=False)
    def divide_block():
        """## Divide the inner volume into empty blocks.

        :width: 600

        - Vertical divides on Z; Horizontal divides on Y.
        - Count 1 selects the existing block without creating children or changing Divided.
        - In that case, output Count is 1 and First Index is the selected index.
        - Count includes the last block. Even divides the available length equally.
        - In manual mode, enter the first sizes; the last block takes the remainder.
        - Stop when the available space is exhausted; do not create empty blocks.
        - Append children to the block list and preserve existing indices, including enclosing block zero.
        - Each new block is empty: its Outer and Inner bounds are identical.
        - An already divided block or a block with zero Inner Size cannot be divided.
        - Mark the parent Divided after creating a child; new children start undivided.
        - Preserve geometry and Resources; no panels are created.
        - Outputs include the geometry, division direction, actual child count and first child index.
        """
        geo = Geometry()
        index = Integer(0, "Index", 0)
        use_vertical = Boolean.MenuSwitch(
            {"Vertical": True, "Horizontal": False},
            menu=Input("Direction", optional_label=True, expanded=True))
        count = Integer(2, "Count", 1, 10).max(1).min(10)
        divide = count > 1
        use_even = Boolean.Switch(divide, True, Boolean(True, "Even"))

        geo_bundle = geo.bundle

        with Layout("Block dims"):
            blocks = Build._get_blocks_bundle(geo_bundle)
            parent = blocks.get_list_item(index)
            outer_pos = parent["Outer Position", Vector]
            outer_size = parent["Outer Size", Vector]
            inner_pos = parent["Inner Position", Vector]
            inner_size = parent["Inner Size", Vector]
            sx, sy, sz = inner_size.xyz
            total = Float.Switch(use_vertical, sy, sz)._lc("Total")

        with Layout("Division is valid or not"):
            valid = (index < blocks.list_length()) & (sx > 0) & (sy > 0) & (sz > 0)
            valid &= parent["Divided", Boolean].bnot()
            valid &= divide

        even_size = (total/count)._lc("Even Size")
        block_pos = Vector(inner_pos)._lc("Block Pos")
        cur_pos = Float(0.0)._lc("Current Pos")
        first_index = blocks.list_length()
        next_index = Integer(first_index)
        ok_create = Boolean(valid)
        actual_count = Integer(0)._lc("Actual Count")
        for i in range(10):
            with Layout(f"Create Block {i}"):
                disabled_input = use_even | (ok_create.bnot())
                size = Float.Distance(0.3, f"Size {i + 1}", MIN_SIZE).switch(disabled_input, even_size)._lc(f"Size {i}")

                last_block = (i == count-1)._lc("Last Block")
                max_size = (total - cur_pos)._lc("Mas Size")

                size.switch(last_block, max_size)
                size = size.min(max_size)._lc("Size")

                ok_create &= (size >= MIN_SIZE) & (i < count)
                ok_create._lc("Ok Create")
                actual_count.switch(ok_create, actual_count + 1)

                block_size = Vector.Switch(use_vertical, (sx, size, sz), (sx, sy, size))._lc("Block Size")

                new_bundle = Build._define_block(
                    geo_bundle, index=next_index, divided=False,
                    outer_position=block_pos, outer_size=block_size,
                    inner_position=block_pos, inner_size=block_size,
                )
                geo_bundle.switch(ok_create, new_bundle)

                # Increment only if block is created to keep size input hidden
                with Layout("Next Loop"):
                    if i < 9:
                        next_index = Integer.Switch(ok_create, next_index, next_index + 1)
                        block_pos.switch(ok_create, 
                                    block_pos + Vector.Switch(use_vertical, (0, size, 0), (0, 0, size)))
                        cur_pos += size
                        ok_create.switch(last_block)

                # Main is divided
                with Layout("Mark block as divided"):
                    if i == 0:
                        marked = Build._define_block(
                            geo_bundle, index=index, divided=True,
                            outer_position=outer_pos, outer_size=outer_size,
                            inner_position=inner_pos, inner_size=inner_size,
                        )
                        geo_bundle.switch(ok_create, marked)

        geo.bundle = geo_bundle
        geo.out()

        use_vertical.out("Vertical")
        Integer.Switch(divide, 1, actual_count).out("Count")
        Integer.Switch(divide, index, first_index).out("First Index")

    # ===========================================================================
    # Add a separator between two successive blocks
    # ===========================================================================

    @group()
    def _panel_between_blocks():
        """## Create a panel between two consecutive blocks.

        :width: 600

        - Use blocks Index and Index + 1; the caller supplies valid blocks, Board and dimensions.
        - Vertical divides on Z and creates a horizontal panel.
        - Horizontal divides on Y and creates a side panel.
        - Alignment 0 puts the thickness in the second block; 1 puts it in the first.
        - Alignment 0.5 shares the thickness equally between both blocks.
        - Setback shortens the panel at the front.
        - Update Inner bounds, preserve Outer bounds and add the panel to the existing geometry.
        """
        geo = Geometry()
        use_vertical = Boolean(True, "Vertical")
        index = Integer(0, "Index", 0)
        board_name = String("Board", "Board")
        setback = Float(0.02, "Setback")
        factor = Float.Factor(0.5, "Alignment", 0, 1)

        bundle = geo.bundle
        blocks = Build._get_blocks_bundle(bundle)
        first = blocks.get_list_item(index)
        second = blocks.get_list_item(index + 1)
        first_pos = first["Inner Position", Vector]
        first_size = first["Inner Size", Vector]
        second_pos = second["Inner Position", Vector]
        second_size = second["Inner Size", Vector]
        board = Resources._get_resources_bundle(geo)["Board_" + board_name, Bundle]
        thickness = board["Thickness", Float]

        axis = Vector.Switch(use_vertical, (0, 1, 0), (0, 0, 1))
        before = axis.scale(factor * thickness)
        after = axis.scale((1 - factor) * thickness)
        panel_size = Vector.Switch(use_vertical,
            (second_size.x - setback, thickness, second_size.z),
            (second_size.x - setback, second_size.y, thickness))
        panel = Resources._create_panel(
            orient=Integer.Switch(use_vertical, 0, 1),
            position=second_pos - before, size=panel_size,
            material=board["Material", Material], board_id=board["Board ID", Integer],
            part_flags=Integer.Switch(use_vertical, SIDE_PANEL, FLAT_PANEL))

        bundle = Build._define_block(
            bundle, index=index, divided=first["Divided", Boolean],
            outer_position=first["Outer Position", Vector], outer_size=first["Outer Size", Vector],
            inner_position=first_pos, inner_size=first_size - before)
        bundle = Build._define_block(
            bundle, index=index + 1, divided=second["Divided", Boolean],
            outer_position=second["Outer Position", Vector], outer_size=second["Outer Size", Vector],
            inner_position=second_pos + after, inner_size=second_size - after)
        geo.bundle = bundle
        Build._finalize(geo, panel).out()

    # ===========================================================================
    # Shelves
    # ===========================================================================

    @modifier("Shelves")
    def shelves():
        """## Divide a block and build shelves or vertical separators.

        :width: 600

        - Reuse Block Divide and place one shelf at each internal boundary.
        - The selected Board supplies thickness and material.
        - Alignment 0 uses the second block; 1 uses the first; 0.5 shares the thickness.
        - Setback defaults to Shelf Setback and shortens the shelves at the front.
        - Preserve child Outer bounds and reduce Inner bounds to exclude shelf thickness.
        """
        geo = Geometry()
        index = Integer(0, "Index", 0,
            tip="Block to divide; use Blocks Show Indices to display the available indices.")
        resources = Resources._get_resources_bundle(geo)
        with Panel("Board"):
            board_name = String("Board", "Board", tip="Board resource defining shelf thickness and material.")
            board = resources["Board_" + board_name, Bundle]
            board.exists.bnot().error("Board '" + board_name + "' not found.")
            factor = Float.Factor(0.5, "Alignment", 0, 1,
                tip="0: inside the second block; 1: inside the first block; 0.5: shared equally.")
            setback = Resources._value_entry(resources).link_inputs()
            Menu.Input("Option", panel="Board").default_value = "Shelf Setback"

        divided = Build.divide_block(geo, index=index).link_inputs()
        division = divided.node
        for rep in repeat((division.count - 1).max(0), geometry=divided):
            rep.geometry = Build._panel_between_blocks(
                rep.geometry, vertical=division.vertical,
                index=division.first_index + rep.iteration,
                board=board_name, setback=setback, alignment=factor)
        rep.geometry.out()

    # ===========================================================================
    # Block numbers
    # ===========================================================================

    @modifier("Blocks Show Indices", prefix=False)
    def show_block_ids():
        """## Display block indices and wire boxes.

        :width: 600

        - Show only blocks that are not divided.
        - Place labels at the centers of the Outer bounds.
        - Font Size, Rotation, Offset and Material control the labels.
        - Preserve the existing geometry and its bundle.
        """
        geo = Geometry()
        bundle = geo.bundle
        show = Boolean(True, "Show")
        font_size = Float.Distance(0.1, "Font Size", MIN_SIZE)
        rotation = Vector.Euler((pi/2, 0, pi/2), "Rotation")
        offset = Vector(0, "Offset")
        material = Material(None, "Material")

        blocks = Build._get_blocks_bundle(bundle)
        for rep in repeat(blocks.list_length(), labels=Geometry.Join()):
            block = blocks.get_list_item(rep.iteration)
            position = block["Outer Position", Vector]
            size = block["Outer Size", Vector]
            divided = block["Divided", Boolean]

            text = rep.iteration.to_string().to_curves(
                size=font_size, align_x='CENTER', align_y='MIDDLE',
            )
            label = Curve(text.realize()).fill()
            label.faces.material = material
            label.faces["Part Flags"] = Integer(CONSTRUCTION)
            label.transform(translation=position + size.scale(0.5) + offset,
                            rotation=rotation)
            frame = Mesh.Cube(size=size).transform(
                translation=position + size.scale(0.5))
            frame.points["Part Flags"] = Integer(CONSTRUCTION)
            frame.faces.delete("Only Faces")
            visual = (label + frame).switch_false(show & divided.bnot())
            rep.labels += visual

        Build._finalize(geo, rep.labels).out()


    # ===========================================================================
    # Collection cut sheet
    # ===========================================================================

    @modifier("Cut Sheet", prefix=False)
    def cut_sheet():
        """## Collect one manufacturing record per board island in a collection.

        :width: 600

        - Realize collection instances, including nested instances.
        - Include mesh islands carrying a positive Board ID; 0 is excluded.
        - Each island must represent one board with uniform manufacturing attributes.
        - Output only a point cloud: Board ID, Count and Size.
        - Size is along grain, across grain and thickness, before placement transforms.
        - Object scale and later geometry edits do not change manufacturing dimensions.
        - Read and group the records with get_cut_sheet(object_name).
        - Keep this output object outside the source collection to avoid a dependency cycle.
        """
        collection = Collection(None, "Collection")
        mesh = Mesh(collection.info().realize())
        island_count = mesh.points.sample_index(nd.mesh_island().island_count, index=0)
        for rep in repeat(island_count, cloud=Cloud.Points(count=0)):
            island = Mesh(mesh.points(nd.mesh_island().island_index == rep.iteration).separate())
            board_id = island.faces.sample_index(Integer("Board ID"), index=0)
            size = island.faces.sample_index(Vector("Cut Size"), index=0)
            valid = (board_id > 0) & (size.x > 0) & (size.y > 0) & (size.z > 0)
            ((board_id > 0) & valid.bnot()).warning("Board island has missing or invalid Cut Size.")
            point = Cloud.Points(count=1)
            point.points["Board ID"] = board_id
            point.points["Count"] = Integer(1)
            point.points["Size"] = size
            rep.cloud += point.switch_false(valid)
        rep.cloud.out()


class Cotes(Package):

    prefix = "Cotes"

    # ===========================================================================
    # A dimension line
    # ===========================================================================

    @group()
    def _add_cote_line():

        """## Append a dimension line with two perpendicular offset gizmos.

        :width: 600

        - Axis 0, 1 and 2 measure X, Y and Z in the Assembly local frame.
        - Value may be negative; the label displays its absolute value in centimeters.
        - Short dimensions use external arrowheads and an external label.
        - Invert turns the label by 180 degrees.
        - Cote Offset A and B move the line perpendicular to its measured axis.
        - Tag the new geometry for Assembly dimension visibility and placement.
        - Preserve existing geometry and its bundle.
        """
        geo = Geometry()

        show   = Boolean(True,          "Show")
        pos    = Vector.Translation(0,  "Position")
        i_axis = Integer(0,             "Axis", 0, 2)
        value  = Float.Distance(1.0,    "Value")
        invert = Boolean(False,         "Invert")

        with Panel("Aspect"):
            font_size  = Float(0.1,  "Font Size", 0.01)
            section    = Float.Distance(0.01, "Section", MIN_SIZE)
            material   = Material(None, "Material")
        
        offset_a = Float(0, "Cote Offset A", hide_in_modifier=True)
        offset_b = Float(0, "Cote Offset B", hide_in_modifier=True)
        offset_a.pin_gizmo = True
        offset_b.pin_gizmo = True
        
        with Layout("Positions"):
            line_dir = Vector.IndexSwitch((1, 0, 0), (0, 1, 0), (0, 0, 1), index=i_axis)
            pos.switch(value.less_than(0), pos + line_dir.scale(value))
            d = abs(value)
            use_ext = d.less_than(section*10)
            
        with Layout("Line"):
            h   = section*4
            h2  = section*2
            
            cone = Mesh.Cone(radius_bottom=h2, depth=h)
            
            with Mesh.Switch(use_ext) as line:
                d_int = d - h
                
                line_int = Curve.Line((0, 0, h), (0, 0, d_int))
                line_int = line_int.to_mesh(profile_curve=Curve.Circle(radius=section/2))
                
                line_int += Mesh(cone).transform(translation=(0, 0, d_int))
                line_int += Mesh(cone).transform(translation=(0, 0, h), rotation=(0, pi, 0))
                
                line_int.out("False")
                
            with line:
                line_ext = Curve.Line((0, 0, 0), (0, 0, d))
                line_ext = line_ext.to_mesh(profile_curve=Curve.Circle(radius=section/2))
                
                h_in = 0.75*h
                
                line_ext += Mesh(cone).transform(translation=(0, 0, -h_in))
                line_ext += Mesh(cone).transform(translation=(0, 0, d + h_in), rotation=(0, pi, 0))
                
                line_ext.out("True")

            line.transform(translation=pos, rotation=Rotation().align_z_to_vector(line_dir))
            
            line = Mesh(line)
            
            line.faces.material = material
            
        with Layout("Label"):
            s = (d*100).to_string(decimals=1)
            label = Curve(s.to_curves(size=font_size).realize())
            label = label.fill()
            label.transform(rotation=(pi/2, 0, 0))
            
            with Layout("Z Rotation"):
                z_rot = Float.Switch(invert, 0, pi) + Float.Switch(i_axis.equal(0), pi/2)
                label.transform(rotation=(0, 0, z_rot))
                
            bounds = label.points.attribute_statistic(nd.position).node
            vmin = bounds.min
            vmax = bounds.max
            
            lx0, ly0, lz0 = vmin.xyz
            size_x, size_y, size_z = (vmax - vmin).xyz
            
            offset = Vector.IndexSwitch(
                Vector.Switch(use_ext,
                    Vector((-size_x/2 - lx0, 0, section*3)),
                    Vector((d/2 + h + font_size/3 - lx0, 0, -size_z/2))
                    ),
                Vector.Switch(use_ext,
                    Vector((0, -size_y/2 - ly0, section*3)),
                    Vector((0, d/2 + h + font_size/3 - ly0, -size_z/2))
                    ),
                Vector((0,  font_size/3 - ly0, -size_z/2)),
                index=i_axis)
                
            label.transform(translation=pos + line_dir.scale(d/2) + offset)
            
            with Layout("Finalize"):
                label.faces.material = material

                line += label
                
                line = Mesh(line).faces.set_shade_smooth()
                
        with Layout("User Offset"):
            
            dir_a = Vector.IndexSwitch(
                Vector((0, 1, 0)),
                Vector((0, 0, 1)),
                Vector((1, 0, 0)),
                index = i_axis)
            
            dir_b = Vector.IndexSwitch(
                Vector((0, 0, 1)),
                Vector((1, 0, 0)),
                Vector((0, 1, 0)),
                index = i_axis)
            
            p = pos + line_dir.scale(d/2) + dir_a.scale(offset_a) + dir_b.scale(offset_b)
            placement = geo.bundle["Placement", Bundle]
            transform = placement["Transform", Matrix]
            transform.switch_false(transform.exists, Matrix.CombineTransform())
            gizmo_position = transform.transform_point(p)
            origin = transform.transform_point(Vector(0))
            gizmo_dir_a = transform.transform_point(dir_a) - origin
            gizmo_dir_b = transform.transform_point(dir_b) - origin
            offset_a.linear_gizmo(position=gizmo_position, direction=gizmo_dir_a, color_id='PRIMARY')
            offset_b.linear_gizmo(position=gizmo_position, direction=gizmo_dir_b, color_id='SECONDARY')
            
            line.transform(translation=dir_a.scale(offset_a) + dir_b.scale(offset_b))
            
        line = Mesh(line)
        flags = Integer.IndexSwitch(COTE_X, COTE_Y, COTE_Z, index=i_axis) | COTES | CONSTRUCTION
        line.points["Part Flags"] = flags
        line.faces["Part Flags"] = flags
        line.faces["Board ID"] = Integer(0)
        Build._finalize(geo, line.switch_false(show)).out()

    # ===========================================================================
    # Block dimensions
    # ===========================================================================

    @modifier("Block")
    def block():
        """## Add depth, width and height dimensions to a selected block.

        :width: 600

        - Place after Block and any construction modifiers whose bounds are measured.
        - Index selects a block on this object, including enclosing block zero.
        - Inner selects the remaining free space; otherwise measure Outer bounds.
        - Depth, Width and Height independently enable the X, Y and Z dimensions.
        - Invert turns the corresponding label by 180 degrees.
        - Two pinned offset gizmos per dimension move it perpendicular to its axis.
        - Labels display centimeters; Assembly controls placement and visibility.
        - Preserve existing geometry, Resources and block bounds.
        """
        geo = Geometry()
        index = Integer(0, "Index", 0,
            tip="Block to measure; use Blocks Show Indices to display undivided blocks.")
        inner = Boolean(False, "Inner", tip="Measure free Inner space instead of exterior Outer bounds.")
        bundle = geo.bundle
        blocks = Build._get_blocks_bundle(bundle)
        valid = bundle["Blocks", Bundle].exists & (index >= 0) & (index < blocks.list_length())
        valid.bnot().error("Block index not found.")
        block = blocks.get_list_item(index)
        position = Vector.Switch(inner, block["Outer Position", Vector], block["Inner Position", Vector])
        size = Vector.Switch(inner, block["Outer Size", Vector], block["Inner Size", Vector])

        with Panel("Aspect"):
            font_size = Float.Distance(0.1, "Font Size", 0.01)
            section = Float.Distance(0.01, "Section", MIN_SIZE)
            material = Material(None, "Material")

        for axis, name in enumerate(("Depth", "Width", "Height")):
            with Panel(name, create_layout=True):
                show = Boolean(True, "Show " + name)
                invert = Boolean(False, "Invert")
                offset_a = Float.Distance(0, "Offset A", hide_in_modifier=True)
                offset_b = Float.Distance(0, "Offset B", hide_in_modifier=True)
                offset_a.pin_gizmo = True
                offset_b.pin_gizmo = True
                geo = Cotes._add_cote_line(
                    geo, show=show & valid, position=position, axis=axis,
                    value=size.xyz[axis], invert=invert,
                    font_size=font_size, section=section, material=material,
                    cote_offset_a=offset_a, cote_offset_b=offset_b)
        geo.out()

    # ===========================================================================
    # Distance between block sides
    # ===========================================================================

    @modifier("Line")
    def line():
        """## Measure between two block sides along one direction.

        :width: 600

        - Direction defaults to Width (Y); Depth uses X and Height uses Z.
        - Each endpoint selects a block on this object or on another object.
        - Minimum means Back/Left/Bottom; Maximum means Front/Right/Top.
        - Inner selects the free-space bounds independently for each endpoint.
        - Other objects' bounds are converted into the current Assembly frame.
        - The line measures projected distance along Direction, not diagonal distance.
        - Two pinned gizmos offset the line perpendicular to its measured direction.
        - Preserve incoming geometry and its bundle.
        """
        geo = Geometry()
        show = Boolean(True, "Show")
        axis = Integer.MenuSwitch(
            {"Depth": 0, "Width": 1, "Height": 2},
            menu=Input("Direction", default="Width", expanded=True),
            default_menu="Width")
        line_dir = Vector.IndexSwitch((1, 0, 0), (0, 1, 0), (0, 0, 1), index=axis)
        placement = geo.bundle["Placement", Bundle]
        target_transform = placement["Transform", Matrix]
        target_transform.switch_false(target_transform.exists, Matrix.CombineTransform())
        target_inverse = target_transform.invert()
        positions = []
        valid = Boolean(True)
        for label, default_side in (("From", "Maximum"), ("To", "Minimum")):
            with Panel(label, create_layout=True):
                use_object = Boolean.MenuSwitch(
                    {"This Object": False, "Object": True},
                    menu=Input("Source", default="This Object", expanded=True),
                    default_menu="This Object")
                obj = Object(None, "Object", tip="Object carrying the block to measure.")
                index = Integer(0, "Index", 0)
                inner = Boolean(False, "Inner")
                side = Float.MenuSwitch(
                    {"Minimum": 0.0, "Center": 0.5, "Maximum": 1.0},
                    menu=Input("Side", default=default_side, expanded=True,
                        tip="Minimum: Back/Left/Bottom. Maximum: Front/Right/Top, according to Direction."),
                    default_menu=default_side)
                source = Geometry.Switch(use_object, geo, obj.info().geometry)
                bundle = source.bundle
                blocks = Build._get_blocks_bundle(bundle)
                endpoint_valid = bundle["Blocks", Bundle].exists & (index >= 0) & (index < blocks.list_length())
                endpoint_valid.bnot().error(label + " block index not found.")
                valid &= endpoint_valid
                block = blocks.get_list_item(index)
                position = Vector.Switch(inner, block["Outer Position", Vector], block["Inner Position", Vector])
                size = Vector.Switch(inner, block["Outer Size", Vector], block["Inner Size", Vector])
                # Select the side in the source block's local frame.
                point = position + line_dir * size * side
                source_placement = bundle["Placement", Bundle]
                source_transform = source_placement["Transform", Matrix]
                source_transform.switch_false(source_transform.exists, Matrix.CombineTransform())
                positions.append(target_inverse.transform_point(source_transform.transform_point(point)))

        start, end = positions
        value = (end - start).dot(line_dir)
        invert = Boolean(False, "Invert")
        with Panel("Aspect"):
            font_size = Float.Distance(0.1, "Font Size", 0.01)
            section = Float.Distance(0.01, "Section", MIN_SIZE)
            material = Material(None, "Material")
        offset_a = Float.Distance(0, "Offset A", hide_in_modifier=True)
        offset_b = Float.Distance(0, "Offset B", hide_in_modifier=True)
        offset_a.pin_gizmo = True
        offset_b.pin_gizmo = True
        Cotes._add_cote_line(
            geo, show=show & valid, position=start, axis=axis, value=value,
            invert=invert, font_size=font_size, section=section, material=material,
            cote_offset_a=offset_a, cote_offset_b=offset_b).out()

    # ===========================================================================
    # Distance from a coordinate to a block side
    # ===========================================================================

    @modifier("Block Position")
    def block_position():
        """## Measure from an entered coordinate to a selected block side.

        :width: 600

        - Direction defaults to Width (Y); Depth uses X and Height uses Z.
        - Value is the starting coordinate in the current Assembly local frame.
        - Select a block on this object or on another object, and Inner or Outer bounds.
        - Minimum means Back/Left/Bottom; Maximum means Front/Right/Top.
        - Other objects' bounds are converted into the current Assembly frame.
        - The line extends from Value to the selected side along Direction.
        - Two pinned gizmos move it perpendicular to the measured direction.
        - Preserve incoming geometry and block data; use Assembly visibility settings.
        """
        geo = Geometry()
        show = Boolean(True, "Show")
        axis = Integer.MenuSwitch(
            {"Depth": 0, "Width": 1, "Height": 2},
            menu=Input("Direction", default="Width", expanded=True),
            default_menu="Width")
        coordinate = Float.Distance(0, "Value",
            tip="Starting coordinate along Direction in the current Assembly local frame.")
        line_dir = Vector.IndexSwitch((1, 0, 0), (0, 1, 0), (0, 0, 1), index=axis)

        with Panel("Block", create_layout=True):
            use_object = Boolean.MenuSwitch(
                {"This Object": False, "Object": True},
                menu=Input("Source", default="This Object", expanded=True),
                default_menu="This Object")
            obj = Object(None, "Object", tip="Object carrying the block to measure.")
            index = Integer(0, "Index", 0)
            inner = Boolean(False, "Inner")
            side = Float.MenuSwitch(
                {"Minimum": 0.0, "Center": 0.5, "Maximum": 1.0},
                menu=Input("Side", default="Minimum", expanded=True,
                    tip="Minimum: Back/Left/Bottom. Maximum: Front/Right/Top, according to Direction."),
                default_menu="Minimum")
            source = Geometry.Switch(use_object, geo, obj.info().geometry)
            bundle = source.bundle
            blocks = Build._get_blocks_bundle(bundle)
            valid = bundle["Blocks", Bundle].exists & (index >= 0) & (index < blocks.list_length())
            valid.bnot().error("Block index not found.")
            block = blocks.get_list_item(index)
            position = Vector.Switch(inner, block["Outer Position", Vector], block["Inner Position", Vector])
            size = Vector.Switch(inner, block["Outer Size", Vector], block["Inner Size", Vector])
            point = position + line_dir * size * side

        source_placement = bundle["Placement", Bundle]
        source_transform = source_placement["Transform", Matrix]
        source_transform.switch_false(source_transform.exists, Matrix.CombineTransform())
        placement = geo.bundle["Placement", Bundle]
        target_transform = placement["Transform", Matrix]
        target_transform.switch_false(target_transform.exists, Matrix.CombineTransform())
        end = target_transform.invert().transform_point(source_transform.transform_point(point))
        value = end.dot(line_dir) - coordinate
        start = end - line_dir.scale(value)

        invert = Boolean(False, "Invert")
        with Panel("Aspect"):
            font_size = Float.Distance(0.1, "Font Size", 0.01)
            section = Float.Distance(0.01, "Section", MIN_SIZE)
            material = Material(None, "Material")
        offset_a = Float.Distance(0, "Offset A", hide_in_modifier=True)
        offset_b = Float.Distance(0, "Offset B", hide_in_modifier=True)
        offset_a.pin_gizmo = True
        offset_b.pin_gizmo = True
        Cotes._add_cote_line(
            geo, show=show & valid, position=start, axis=axis, value=value,
            invert=invert, font_size=font_size, section=section, material=material,
            cote_offset_a=offset_a, cote_offset_b=offset_b).out()
