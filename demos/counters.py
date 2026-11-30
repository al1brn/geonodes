# ==================================================================================================
# geonodes
# Module: geonodes.demos.counters
# Description: Digital counters, mechanical counters and clock demonstrations.
# Updated: 2026-11-26
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from geonodes import *
from .curveutil import Bezier
from .objects import rounded_box

def demo(full=False):
    Counters.build(full=full)

class Counters(Package):

    # ====================================================================================================
    # Shaders for digits
    # ====================================================================================================

    @shader(name="LCD On")
    def lcd_on():
        ped = Shader.Principled(
            base_color = nd.attribute("Color").color,
            roughness  = .3,
            metallic   = .2,
        )
        ped.out()

    @shader(name="LCD Off")
    def lcd_off():
        ped = Shader.Principled(
            base_color = (.1, .1, .1),
            roughness  = .3,
            metallic   = .2,
        )
        ped.out()

    @shader()
    def wheel_figure():
        wheel_index = nd.attribute("Wheel").factor
        black = Color((.05, .05, .05))
        red   = Color((.95, .05, .05))

        col = black.mix(red, factor=wheel_index.compare(0))

        ped = Shader.Principled(
            base_color = col,
            roughness  = .3,
            metallic   = .2,
        )

        ped.out()

    @shader()
    def wheel_background():
        ped = Shader.Principled(
            base_color = (.95, .95, .95),
            roughness  = .3,
            metallic   = .2,
        )
        ped.out()

    @shader()
    def box():
        ped = Shader.Principled(
            base_color = nd.attribute("Box Color").color,
            roughness  = .1,
            metallic   = .95,
        )
        ped.out()

    # ====================================================================================================
    # A digital digit : each light item is a face
    # ====================================================================================================

    @modifier(name="G Digit")
    def g_digit():
        """ ## Elementary LCD Digit
        """

        size = Float(1, "Size", 0)

        with Panel("Appearance"):
            on_mat     = Material("LCD On", "On")
            off_mat    = Material("LCD Off", "Off")
            shear      = Float.Factor(.4, "Shear", 0, 1)

        with Panel("Options"):
            ok_0       = Boolean(True, "Display 0")
            minus      = Boolean(False, "Minus Sign", tip="Only minus sign")
            positive   = Boolean(False, "Positive", tip="Sign is off (True) or on (False)")

        # ----- Dimensions

        with Layout("Dimensions"):

            X = size
            Z = size*1.8
            z1 = Z/2
            z0 = -z1
            x1 = X/2
            x0 = -x1

            d = Z*.1
            d2 = d/2
            e = d/10
        
        with Layout("0x10 : Hrz Bottom"):
            item0 = Mesh.Circle(vertices=4, fill_type='NGON')
            item0(0).position = (x0 + e, 0, z0)
            item0(1).position = (x1 - e, 0, z0)
            item0(2).position = (x1 - d - e, 0, z0 + d)
            item0(3).position = (x0 + d + e, 0, z0 + d)

            item0.faces.Mask = int(0x10)
            digit = Mesh(item0)

        with Layout("0x20 : Hrz Middle"):
            item = Mesh.Circle(vertices=6, fill_type='NGON')
            item(0).position = (x0, 0, 0)
            item(1).position = (x0 + d, 0, -d2)
            item(2).position = (x1 - d, 0, -d2)
            item(3).position = (x1, 0, 0)
            item(4).position = (x1 - d, 0, d2)
            item(5).position = (x0 + d, 0, d2)

            item.faces.Mask = int(0x20)
            digit += item

            with Layout("Minus sign"):
                minus_mesh = Mesh(item)
                #minus_mesh.material = Material(on_mat).switch(positive, off_mat)
                minus_mesh.material = Material.Switch(positive, on_mat, off_mat)

        with Layout("0x40 : Hrz Top"):
            item0.faces.Mask = int(0x40)
            digit += item0.transform(rotation=Rotation.FromEuler((0, pi, 0)))

        with Layout("0x01: Bottom Left"):
            item3 = Mesh.Circle(vertices=4, fill_type='NGON')
            item3(0).position = (x0, 0, z0 + e)
            item3(1).position = (x0 + d, 0, z0 + d + e)
            item3(2).position = (x0 + d, 0, -d2 - e)
            item3(3).position = (x0, 0, -e)
            
            item3.faces.Mask = int(0x01)

            digit += item3

        with Layout("0x02 : Top Left"):
            item4 = Mesh(item3).transform(scale=(1, 1, -1))
            item4.flip_faces()
            
            item4.faces.Mask= int(0x02)

            digit += item4

        with Layout("0x04 : Bottom Right"):
            item4.faces.Mask= int(0x04)
            digit += item4.transform(rotation=Rotation.FromEuler((0, pi, 0)))

        with Layout("0x08 : Top Right"):
            item3.faces.Mask = int(0x08)
            digit += item3.transform(rotation=Rotation.FromEuler((0, pi, 0)))

        with Layout("Shear"):
            digit.offset = (nd.position.z*.4*shear, 0, 0)
            
            
        # 0x10, 0x20, 0x40, Hrz from bot to top
        # 0x01, 0x02,       Vrt Left
        # 0x04, 0x08        Vrt Right

        mask = Integer.IndexSwitch(
            0x5F, # 0
            0x0C, # 1
            0x79, # 2
            0x7C, # 3
            0x2E, # 4
            0x76, # 5
            0x77, # 6
            0x4C, # 7
            0x7F, # 8
            0x7E, # 9
            index=Input("Value"))

        digit.faces.material = off_mat
        zero_off = Mesh(digit)

        digit.faces((Integer("Mask") & mask).not_equal(0)).material =  on_mat

        # 0x5F is mask for value 0
        with Layout("Display 0"):
            digit = zero_off.switch(ok_0 | mask.not_equal(0x5F), digit)

        digit.switch(minus, minus_mesh).out("Digit")

    # ====================================================================================================
    # A digital counter
    # ====================================================================================================

    @modifier()
    def counter_digital():
        """ ## A digital counter
        """

        value    = Integer(12, "Value", tip="Value to display")
        digits   = Integer(3, "Digits", 1, 10, tip="Number of digits")
        size     = Float(1, "Size", 0)
        y_offset = Float(-.01, "Y Offset")

        with Panel("Appearance"):
            color = Color((1, 0, 0), "Color")

        with Panel("Options"):
            merge      = Boolean(False, "Merge with Input")
            leading_0  = Boolean(False, "Leading 0", tip="Display leading zero value")
            minus      = Boolean(True, "Minus Sign")

        sign = gnmath.sign(value)
        value = gnmath.abs(value)
        
        size_factor = 1.25

        # Loop on the digits
        
        for rep in repeat(digits, Mesh=None, value=value):
            
            rep.mesh.transform(translation=(size_factor*size, 0, 0))
            digit_value = rep.value % 10
            res_value = (rep.value - digit_value)/10
            rep.value = res_value

            digit_node = Counters.g_digit(
                value = digit_value,
                size = size,
                display_0 = leading_0 | rep.iteration.equal(0) | res_value.not_equal(0),
                minus_sign = False,
            )
            digit_node.link_inputs('TREE', "Appearance", panel="Appearance")

            rep.mesh += digit_node.digit

        mesh = rep.mesh

        # Add the leading sign 

        with Layout("Sign"):

            signed_mesh = Mesh(mesh).transform(translation=(size_factor*size, 0, 0))

            digit = Counters.g_digit(
                size       = size,
                minus_sign = True,
                positive   = sign > 0,
            ).digit
            digit.node.link_inputs('TREE', "Appearance", panel="Appearance")
            signed_mesh = signed_mesh + digit

        # Combine

        mesh = Mesh(mesh).switch(minus, signed_mesh)
        mesh = Mesh(mesh.transform(translation=(0, y_offset, 0)))
        mesh.faces.store("Color", color)
        mesh += Geometry().switch_false(merge)

        mesh.out()

    # ====================================================================================================
    # A digital clock
    # ====================================================================================================

    @modifier()
    def clock_digital():
        """ ## A digital clock
        """

        minutes = Integer(132, "Minutes", tip="Time in minutes")
        size    = Float(1, "Size", 0)

        with Panel("Options"):
            dots_on    = Boolean(True, "Dots are On")
            merge      = Boolean(False, "Merge with Input")
            with_box   = Boolean(True, "With Box")
            box_color  = Color(1, "Box Color")
            box_mat    = Material("Box", "Material")

        with Layout("Minutes and hours"):
            mins  = minutes % 60
            hours = (minutes - mins)/60

        with Layout("Minutes"):
            m_mesh = Counters.counter_digital(
                value            = mins,
                digits           = 2,
                leading_0        = True,
                minus_sign       = False,
                merge_with_input = False,
                y_offset         = 0,
            )

            m_mesh.node.link_inputs(None, "Appearance", panel="Appearance")
            m_mesh = m_mesh.transform(translation=(.8*size, 0, 0))

        with Layout("Hours"):

            h_mesh = Counters.counter_digital(
                value            = hours,
                digits           = 2,
                leading_0        = False,
                minus_sign       = False,
                merge_with_input = False,
                y_offset         = 0,
            )

            h_mesh.node.link_inputs(None, "Appearance", panel="Appearance")
            h_mesh = h_mesh.transform(translation=(-2.2*size, 0, 0))

        with Layout("Dots"):

            size = Float.Input("Size")
            shear = Float.Input("Shear")

            side = size*.15
            z    = size*.25
            square = Mesh.Grid(size_x=side, size_y=side, vertices_x=2, vertices_y=2).transform(rotation=(pi/2, 0, 0))
            square0 = Mesh(square).transform(translation=(0, 0, -z))
            square1 = square.transform(translation=(0, 0, z))
            squares = square0 + square1
            squares.offset = (nd.position.z*.4*shear, 0, 0)

            squares.material = Material.Input("Off").switch(dots_on, Material.Input("On"))
            squares.faces.Color = Color.Input("Color")

        with Layout("Merge components"):
            clock = h_mesh + squares + m_mesh

            clock += Geometry().switch_false(merge)

        with Layout("Box"):

            bbox = clock.bounding_box()
            clock_size = bbox.max - bbox.min
            x, y, z = clock_size.xyz

            delta = size*0.55

            box_size = (x + delta*3.0, z*0.9, z + delta*2.0)

            margin = 0.9*delta
            box = rounded_box(
                        size        = box_size, 
                        h_radius    = 0.1, 
                        v_radius    = 0.1, 
                        resolution  = 8, 
                        open        = True,
                        margin      = margin,
                        depth       = 0.5*delta,
                        color       = box_color,
                        material    = box_mat,
                        )
            clock = Mesh(clock).transform(translation=(0, -0.1*margin, 0))

            clock += box.switch_false(with_box)


        clock.out()

    # ====================================================================================================
    # A Figure
    # ====================================================================================================

    @modifier(name="G Figure")
    def g_figure():
        """ ## Analogic single figure
        """

        figure     = Float(8, "Figure", 0, tip="Figure with frac part")
        continuous = Boolean(False, "Continuous", tip="Move continuously between the figure and the next one using fract part")

        with Layout("Aspect"):
            font       = Font(None, "Font")
            size       = Float(1, "Size", 0)
            font_size  = Float(1, "Font Size", 0)
            fig_mat    = Material("Wheel Figure", "Figure material")
            with_back  = Boolean(True, "With Background")
            back_mat   = Material("Wheel Background", "Background material")

        figure = figure % 10

        fig0 = gnmath.floor(figure)
        fig1 = (fig0 + 1).switch(fig0.equal(9), 0)
        frac = figure - fig0

        with Layout("Figure and next"):
            curve0 = fig0.to_string().to_curves(size=font_size, align_x='CENTER', align_y='MIDDLE', font = font)
            curve1 = fig1.to_string().to_curves(size=font_size, align_x='CENTER', align_y='MIDDLE', font = font).transform(translation=(0, -size, 0))

            figure = Curve((curve0 + curve1).realize()).fill()

        with Layout("Intermediary factor"):
            fac = frac.map_range(.5, 1, 0, 1, interpolation_type="Smooth Step").switch(continuous, frac)

        with Layout("Move the figures"):
            figure = figure.transform(translation=(0, size*fac, 0))

        figure.material = fig_mat

        with Layout("Cut"):
            cut = Mesh.Cube((size, size*1.3, 1))
            figure = figure.intersect(cut)

        back = Mesh.Grid(size_x=size, size_y=1.4*size, vertices_x=2, vertices_y=2)
        back.material = back_mat
        back = back.transform(translation=(0, 0, size*(-.05)))

        figure.switch(with_back,back + figure)
        figure.transform(rotation=(pi/2, 0, 0))

        figure.out()

    # ====================================================================================================
    # Wheels counter

    @modifier()
    def counter_wheels():
        """ ## Simulate a counter made of wheels.
        """

        value      = Float(123, "Value", 0, tip="Counter value")
        count      = Integer(3, "Number of Wheels", 1, 10)
        size       = Float(1, "Size", 0)

        with Panel("Font"):
            fig_font   = Font(None, "Font")
            fig_size   = Float(1., "Size")
            fig_mat    = Material("Wheel Figure", "Figure material")

        with Panel("Box"):
            merge      = Boolean(False, "Merge with input")
            with_back  = Boolean(True, "With Background")
            with_box   = Boolean(True, "Create Box")
            back_mat   = Material("Wheel Background", "Background material")
            box_mat    = Material("Box", "Box material")
            box_color  = Color((.5, .5, .5), "Box Color")
            box_margin = Float(.3, "Box Margin", .01)
            box_depth  = Float(.5, "Box Depth", .01)

        for rep in repeat(count, wheels=None, value=value):

            rep.wheels.transform(translation=(size, 0, 0))

            fig = rep.value % 10
            new_figure = Counters.g_figure(
                figure              = fig,
                continuous          = rep.iteration.equal(0),

                font                = fig_font,
                size                = size,
                font_size           = fig_size,
                figure_material     = fig_mat,
                with_background     = with_back,
                background_material = back_mat,
            )

            new_figure.faces.Wheel = rep.iteration

            rep.wheels += new_figure

            ifig = gnmath.floor(fig)
            ok9 = ifig.equal(9)
            frac = fig - ifig

            value = gnmath.floor(rep.value/10)
            rep.value = value + Float(0).switch(ok9, frac)

        wheels = rep.wheels

        with Layout("Box"):

            bbox = wheels.bounding_box()
            center = (bbox.min_ + bbox.max_).scale(-.5)
            wheels = wheels.transform(translation=center)

            margin = gnmath.max(0.05, box_margin)
            depth  = gnmath.max(0.1, box_depth)

            bbox = wheels.bounding_box()
            wsize = bbox.max - bbox.min
            size = wsize + (margin, depth, margin)

            ext_box = rounded_box(size=size, h_radius=.1, v_radius=.1, resolution=8, material=box_mat)
            ext_box.faces.Color = box_color

            int_box = Mesh.Cube(size = wsize + (-.1, depth, -.1))
            int_box = int_box.transform(translation=(0, -depth/2, 0))

            box = ext_box.difference(int_box)
            box.transform(translation=(0, depth/5, 0))
            box.material = box_mat
            box.faces.Box_Color = box_color

        wheels += box.switch_false(with_box)
        wheels += Geometry().switch_false(merge)

        wheels.out()

    # ====================================================================================================
    # Analogic clock materials
    # ====================================================================================================

    @shader()
    def clock_background():
        ped = Shader.Principled(
            base_color = (1, 1, 1),
            roughness = .3,
            metallic = 0.,
        )
        ped.out()

    @shader()
    def clock_needle():
        ped = Shader.Metallic(
            base_color = (0.1, 0.05, 0.05),
            roughness = 0.1,
        )
        ped.out()

    @shader()
    def clock_seconds():
        ped = Shader.Principled(
            base_color = (1, 0, 0),
            roughness = 0.1,
        )
        ped.out()

    @shader()
    def clock_marks():
        ped = Shader.Metallic(
            base_color = (0.1, 0.05, 0.05),
            roughness = 0.1,
        )
        ped.out()

    @shader()
    def clock_outer():
        ped = Shader.Principled(
            base_color = nd.attribute("Color").color,
            roughness = 0.1,
        )
        ped.out()

    # ====================================================================================================
    # Analogic clock
    # ====================================================================================================

    @modifier()
    def clock_needles():
        """ ## A analogic clock with needles
        """

        t          = Float(438, "Time", tip="Time in seconds")

        show_hours = Boolean(True, "Hours")
        show_mins  = Boolean(True, "Minutes")
        show_secs  = Boolean(True, "Seconds")
        show_torus = Boolean(True, "Outer")

        radius     = Float(1, "Radius", 0)
        torus_r    = Float.Percentage(5, "Outer Radius", 1, 25)

        back_mat   = Material("Clock Background", "Background")
        marks_mat  = Material("Clock Marks", "Marks")
        needle_mat = Material("Clock Needle", "Needles")
        sec_mat    = Material("Clock Seconds", "Seconds Needle")
        torus_mat  = Material("Clock Outer", "Outer")

        color      = Color((0, 0, 1), "Color")

        with Panel("Brand"):
            brand = String("Les Idées Froides", "Brand")
            brand_font = Font(None, "Font")
            brand_mat = Material("Clock Outer", "Material")
            brand_col = Color(0, "Color")

        h_marks = .04
        h_needle = 0.01

        with Layout("Base Circle"):

            circle = Mesh.Circle(vertices=12).to_points()
            hours_circle = Cloud(circle.points((nd.index % 3).equal(0)).separate())
            min_circle = Cloud(hours_circle.inverted)

        with Layout("Minutes Marks"):

            l = .15
            scale = (1 - l/2)
            min_circle.transform(scale=scale)

            mark = Mesh.Cube(size=(l, .05, h_marks))
            marks = min_circle.instance_on_points(instance=mark, rotation=Rotation(DEFAULT).align_x_to_vector(nd.position))

        clock = marks


        with Layout("Hours Marks"):

            l = .25
            scale = (1 - l/2)
            hours_circle.transform(scale=scale)

            mark = Mesh.Cube(size=(l, .05, h_marks))

            marks = hours_circle.instance_on_points(instance=mark, rotation=Rotation(DEFAULT).align_x_to_vector(nd.position))

        clock += marks

        with Layout("Seconds Marks"):

            l = .1
            scale = (1 - l/2)
            sec_circle = Mesh.Circle(radius=scale, vertices=60).to_points()
            sec_circle.points((nd.index % 5).equal(0)).delete()

            mark = Mesh.Cube(size=(l, .01, h_marks))

            marks = sec_circle.instance_on_points(instance=mark, rotation=Rotation(DEFAULT).align_x_to_vector(nd.position))

        clock += marks
        clock.transform(translation=(0, 0, h_marks/2))
        clock.material = marks_mat

        with Layout("Hours Needle"):

            l = .5
            r = .1

            z = Float(h_marks + .1*h_needle)

            needle = Mesh.Grid(vertices_x=2, vertices_y=2, size_x=r, size_y=r).transform(translation=(0, 0, z), rotation=(0, 0, pi/4))
            needle.points(2).offset = (l - r/2, 0, 0)

            angle = gnmath.radians(((t/360) % 60)*(-6) + 90)
            needle.transform(rotation=(0, 0, angle))

            needle.faces.material = needle_mat

            needles = needle.switch_false(show_hours)
            z = z.switch(show_hours, z + 1.1*h_needle)

        with Layout("Minutes Needle"):

            l = .75
            r = .08

            needle = Mesh.Grid(vertices_x=2, vertices_y=2, size_x=r, size_y=r).transform(translation=(0, 0, z), rotation=(0, 0, pi/4))
            needle.points(2).offset = (l - r/2, 0, 0)

            angle = gnmath.radians(((t/60) % 60)*(-6) + 90)
            needle.transform(rotation=(0, 0, angle))

            needle.faces.material = needle_mat

            needles += needle.switch_false(show_mins)
            z = z.switch(show_mins, z + 1.1*h_needle)

        with Layout("Seconds Needle"):

            l = .9

            angle = gnmath.radians(gnmath.floor(t % 60)*(-6) + 90)
            needle = Mesh.Circle(radius=.04, fill_type='NGON').transform(translation=(0, 0, z))
            #needle.faces.smooth = True
            needle += Mesh.Grid(size_x = l, size_y=.02, vertices_x = 2, vertices_y=2).transform(translation=(l/2, 0, z)).transform(rotation=(0, 0, angle))

            needle.faces.material = sec_mat

            needles += needle.switch_false(show_secs)
            z = z.switch(show_secs, z + 1.1*h_needle)


        needles = (Mesh(needles).flip_faces() + Mesh(needles).faces.extrude(offset=(0, 0, h_needle))).merge_by_distance()
        clock += needles

        with Layout("Needle Center"):

            h = z + h_needle
            cyl = Mesh.Cylinder(radius=.01, vertices=12, fill_type='NGON', depth=h).transform(translation=(0, 0, h/2))
            cyl.faces.material = needle_mat
            cyl.faces.smooth=True

        clock += cyl

        with Layout("Background"):

            h = torus_r/100
            back = Mesh.Cylinder(radius=1.05 + h, vertices=64, fill_type='NGON', depth=h).transform(translation=(0, 0, -h/2))
            back.faces.material = torus_mat
            back.faces(0).material = back_mat


        clock += back

        with Layout("Torus"):

            r = torus_r/100

            torus = Curve.Circle(radius=1.05 + r, resolution=64).to_mesh(profile_curve=Curve.Circle(radius=r, resolution=12))
            torus.faces.material = torus_mat
            torus.faces.smooth = True

            clock += torus.switch_false(show_torus)

        clock = Mesh(clock)
        clock.faces.Color = color

        with Layout("Brand"):
            txt = brand.to_curves(
                size = 1,
                align_x = 'CENTER',
                align_y = 'MIDDLE',
                font=brand_font).realize()
            txt = Curve(txt).fill()

            stats = txt.points.attribute_statistic(nd.position)
            sx, sy, _ = (stats.max_ - stats.min_).xyz

            xmax, ymax = 1.25, 0.45
            scale = gnmath.min(xmax/sx, ymax/sy)
            txt.transform(translation = (0, -0.8*ymax, 0.01), scale=scale)

            txt = Mesh(txt)
            txt.faces.material = brand_mat
            txt.faces.Color = brand_col

            clock += txt

        with Layout("Finalize"):
            clock.transform(scale=radius, rotation=Rotation((pi/2, 0, 0)))

        clock.out()
