# ==================================================================================================
# geonodes
# Module: geonodes.demos.common
# Description: Shared node groups and utilities used by the demonstrations.
# Updated: 2026-11-26
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

from geonodes import *
from . import shaders


def demo(full=False):

    shaders.Colored.build()
    shaders.formula.build()

    Inputs.build(full=full)
    _join_mesh_with_show.build(full=full)
    _string_to_curves.build(full=full)
    value_display.build(full=full)
    


class Inputs(Package):

    @group()
    def _vector_input():
        """ ## Proposes various ways to input a vector

        The type of input is driven by a Menu allowing:
        - XYZ
        - Cylindrical
        - Spherical
        - Object Location
        - Curve Position
        - Curve Tangent 
        - Track to
        - Track to Bundle
        """

        geo = Geometry()

        input_index = Integer.MenuSwitch({
            'XYZ' : 0,
            'Cylindrical' : 1,
            'Spherical' : 2,
            'Object Location' : 3,
            'Curve Position' : 4,
            'Curve Tangent' : 5,
            'Track to' : 6,
            'Track to Bundle' : 7,
        }, menu=Input("Type"))

        vector = Vector(None, "Vector")
        R = Float(None, "R")
        phi = Float.Angle(None, "Phi")
        z = Float(None, "z")
        theta = Float.Angle(None, "Theta")

        # Curve
        obj = Object(name="Curve")
        curve_fac = Float.Factor(0.5, "Curve Factor", 0, 1)
        curve_scale = Float(1.0, "Curve Scale")

        # Bundle
        use_bundle = Boolean(False, "From Bundle")
        bundle_index = Integer(0, "List Index", 0)
        self_pos = Vector(None, "Self Position", hide_value=True)

        with Layout("Curve & Tracking"):
            obj_info = obj.info()
            obj_geo = obj_info.geometry

            curve_node = Curve(obj_geo).sample_factor(factor=curve_fac).node

            obj_pos = obj_info.location
            bund_pos = obj_geo.get_bundle().separate(signature={'Position': Vector}).position

            obj_pos = (obj_pos - self_pos).normalize()
            bund_pos = (bund_pos - self_pos).normalize()

        with Layout("User Input"):
            vec = Vector.IndexSwitch(

                vector,
                G().combine_cylindrical(R=R, phi=phi, z=z),
                G().combine_spherical(R=R, phi=phi, theta=theta),

                obj_info.location,

                curve_node.position,
                curve_node.tangent.scale(curve_scale),

                obj_pos,
                bund_pos,

                index=input_index)

        with Layout("From Bundle"):
            bundle = geo.get_bundle().separate(signature={
                'Vectors': Vector,
                'Vector Names': String})

            count = bundle.vectors.list_length()
            error = bundle_index.greater_equal(count)

            bundle_vec = bundle.vectors[bundle_index]
            vec_name = bundle.vector_names[bundle_index]
            vec.switch(use_bundle, bundle_vec)

            (use_bundle & error.bnot()).info("Bundle: " + vec_name)
            (use_bundle & error).error("Bundle index " + bundle_index.to_string() + ' > ' + count.to_string())

        vec.out()

    @group()
    def _direction_input():
        """ ## Direction input

        The type of input is driven by a Menu allowing:
        - Angles
        - Vector
        - Object Location
        - Object Target
        - Geometry Target
        """

        location = Vector(0, "Location")
        #dir_axis = Integer.MenuSwitch({"X": 0, "Y": 1, "Z": 2}, menu=Input("Direction"), default_menu="X")
        #up_axis  = Integer.MenuSwitch({"X": 0, "Y": 1, "Z": 2}, menu=Input("Up"), default_menu="Z")
        #dir_vector = Vector.MenuSwitch({"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}, menu=Input("Direction"), default_menu="X")
        #up_vector  = Vector.MenuSwitch({"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}, menu=Input("Up"), default_menu="Z")

        dir_mode = Integer.MenuSwitch({
            "Angles" : 0,
            "Vector" : 1,
            "Object Location" : 2,
            "Object Target" : 3,
            "Geometry Target" : 4,
            }, menu=Input("Direction"))

        # --------------------------------------------------
        # Inputs
        # --------------------------------------------------

        angles = Vector.Euler(0, "Angles", dimensions=3)
        vector = Vector((0, 0, 1), "Vector")
        obj = Object(None, "Object")
        geo = Geometry(None, "Geometry")

        # --------------------------------------------------
        # Vector
        # --------------------------------------------------

        vect_rot = Rotation().align_z_to_vector(
            vector, 
        )

        # --------------------------------------------------
        # Target
        # --------------------------------------------------

        obj_loc = obj.info().location
        geo.switch(dir_mode==3, obj_loc.geometry)

        geo_target = geo.get_bundle().get_item("Target", socket_type='VECTOR')

        obj_loc.switch(dir_mode != 2, geo_target)

        v = (obj_loc - location).normalize()
        target_rot = Rotation().align_z_to_vector(v)

        # --------------------------------------------------
        # Result
        # --------------------------------------------------
        rot = Rotation.IndexSwitch(
            angles, vect_rot, target_rot, target_rot,target_rot,
            index=dir_mode
        ) 
        rot.out()

    @group()
    def _value_input():
        """ ## Value input

        The value can be entered directly of read from a bundle
        """

        geo = Geometry()

        value = Float(0, "Value")

        use_bundle = Boolean(False, "From Bundle")
        bundle_index = Integer(0, "List Index", 0)

        with Layout("From Bundle"):
            bundle = geo.get_bundle().separate(signature={
                'Values': Float,
                'Value Names': String})

            count = bundle.values.list_length()
            error = bundle_index.greater_equal(count)

            bundle_val = bundle.values[bundle_index]
            val_name = bundle.value_names[bundle_index]
            value.switch(use_bundle, bundle_val)

            (use_bundle & error.bnot()).info("Bundle: " + val_name)
            (use_bundle & error).error("Bundle index " + bundle_index.to_string() + ' > ' + count.to_string())

        value.out()

@group()
def _join_mesh_with_show():
    """ ## Join a geometry with a show factor

    # Show is between 0 and 1
    # Add the attribute Transparency = 1 - show on mesh faces before joining
    """
    geo = Geometry(name="Geometry")

    mesh = Mesh(name="Mesh")
    show = Float.Factor(1.0, "Show", 0, 1)

    mesh.switch(show.equal(0))
    mesh.faces["Transparency"] = 1.0 - show

    (geo + mesh).out()

@group()
def _string_to_curves():
    """ ## Encapsulate strings to curves to centralize the font
    """

    node = Node("String to Curves").link_inputs()

    node.out()

@modifier()
def value_display():
    """ ## Display a value

    The value can be entered in different ways.

    The modifier uses ".String To Curves" custom group where the font selection is
    centralized.

    Displaying the value is controlled via a "Show" factor which set the attribute
    "Transparency". The display controls requires a material reading this attribute
    such as "Colored".
    """

    geo = Geometry()
    
    show = Float.Factor(1.0, "Show", 0, 1)
    offset = Vector(0, "Offset")

    position = geo.get_bundle().separate(signature={'Position': Vector}).position
    position += offset

    use_string = Boolean(False, "Use String")
    value = Inputs._value_input(geo).link_inputs()
    decimals = Integer(2, "Decimals", 0, 5)
    string_value = String("", "String")

    size = Float(1.0, "Size")
    mat = Material("Formula", "Material")
    color = Color("Black", "Color")
    
    s = value.to_string(decimals=decimals)
    s.switch(use_string, string_value)

    curves = _string_to_curves(
        s,
        size = size,
        align_x = Input("X Align"),
        align_y = Input("Y Align"),
    )

    text = Curve(curves.realize()).fill()
        
    text.faces.material = mat
    text.faces["face_color"] = color

    with Layout("Orientation"):
        track_to = Boolean(False, "Track to")
        obj = Object(None, "Tracked")

        with Rotation.Switch(track_to) as rot:
            Rotation.MenuSwitch({
                    'XY' : (0.0, 0.0, 0.0),
                    'XZ' : (pi/2, 0.0, 0.0),
                    'YZ' : (pi/2, 0.0, pi/2),
                }, menu=Input("Plane"),
            ).out("False")

        with rot:
            cam_info = obj.info(transform_space='RELATIVE')

            to_camera = cam_info.location - position
            camera_up = cam_info.rotation.rotate_vector((0.0, 1.0, 0.0))

            Rotation.FromAxes(
                to_camera,
                camera_up,
                primary_axis='Z',
                secondary_axis='Y',
            ).out("True")


        text.transform(translation=position, rotation=rot)

    _join_mesh_with_show(geo, text, show).out()

