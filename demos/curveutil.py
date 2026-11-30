# ==================================================================================================
# geonodes
# Module: geonodes.demos.curveutil
# Description: Curve utilities, rounded polylines and Bezier examples.
# Updated: 2026-11-26
# SPDX-License-Identifier: GPL-3.0-only
# ==================================================================================================

import bpy

from geonodes import *
from . import shaders

def demo(full=False):
    cross_splines.build(full=full)
    subdivide_segment.build(full=full)
    build_poly_line.build(full=full)
    joint_arc.build(full=full)
    round_corners.build(full=full)
    surrounding_shape.build(full=full)
    Bezier.build(full=full)

# ====================================================================================================
# Curve utilities
# ====================================================================================================

# ----------------------------------------------------------------------------------------------------
# Cross Splines
# ----------------------------------------------------------------------------------------------------

@modifier()
def cross_splines():
    """# Cross Splines
    
    Curves
    """
    curve = Curve()
    use_resample = Boolean(False, "Resample")
    count = Integer(12, "Resolution")
    as_mesh = Boolean(False, "As Mesh")

    with Layout("Resample"):
        curve.switch(use_resample, Curve(curve).resample(count=count))
        nsplines = curve.splines.count
        npoints = curve.points.count // nsplines

    with Layout("Create crossed splines"):
        c = Curve.Line().resample(count=nsplines)
        bb = Cloud.Points(count=npoints)
        new_curve = Curve(bb.instance_on_points(instance=c).realize())

    # Example with nsplines = 3, npoints = 5
    #
    # Input
    # 0 > 0, 1, 2, 3, 4
    # 1 > 5, 6, 7, 8, 9
    # 2 > 10, 11, 12, 13, 14
    #
    # Output
    # 0> 0, 5, 10
    # 1> 1, 6, 11
    # 2> 2, 7, 12
    # 3> 3, 8, 13
    # 4> 4, 9, 14

    with Layout("Set position"):
        i_spline = (nd.index % nsplines)._lc("i Spline")
        i_point = (nd.index // nsplines)._lc("i Point")

        idx = i_spline*npoints + i_point
        new_curve.position = curve.points.sample_index(nd.position, index=idx)
        new_curve.radius = curve.points.sample_index(nd.radius, index=idx)

    with Layout("Mesh"):
        grid = Mesh.Grid(vertices_x=npoints, vertices_y=nsplines)
        grid.position = curve.points.sample_index(nd.position, index=i_spline*npoints + i_point)

    Geometry.Switch(as_mesh, new_curve, grid).out()
    npoints.out("Splines Count")
    nsplines.out("Points Count")

# ----------------------------------------------------------------------------------------------------
# Subdivide segment
# ----------------------------------------------------------------------------------------------------

@group()
def subdivide_segment():
    """# Subdivide Segment
    
    Curves
    """

    curve = Curve()
    index = Integer(0, "Index", 0)
    sub = Integer(0, "Subdivisions")
    is_cyclic = Boolean(False, "Cyclic")

    count = curve.points.count
    index = gnmath.min(index, count-2)

    p0 = curve.points.sample_index(nd.position, index=index)
    p1 = curve.points.sample_index(nd.position, index=index+1)

    new_segment = Curve.Line(start=p0, end=p1).resample(count=2 + sub)
    new_curve = Curve.Line().resample(count=count + sub)
    new_curve.switch(is_cyclic, Curve.Circle(resolution=count + sub))

    new_curve.position = curve.points.sample_index(nd.position, index=nd.index)
    new_curve((nd.index>index) & (nd.index <= index + sub)).position = new_segment.points.sample_index(nd.position, nd.index - index)
    new_curve(nd.index > index + sub).position = curve.points.sample_index(nd.position, index=nd.index - sub)

    new_curve.out()

# ----------------------------------------------------------------------------------------------------
# Joint Arc
# ----------------------------------------------------------------------------------------------------

@group()
def joint_arc():
    """ Rounded angle in the plane XZ.

    Positive is Z to X
    """
    
    pos = Vector(name="Position")
    start_angle = Float.Angle(0.0, "Start Angle")
    angle = Float.Angle(0, "Angle")
    resol = Integer(5, "Resol", 1)
    length = Float(1, "Length")
    
    with Layout("Preparation"):
        # Resol is the number of output points (one means a sharp joint).
        count = resol.max(1)
        turn = angle.clamp(-pi + .001, pi - .001)
        magnitude = turn.abs()
        is_null = magnitude < .00001
        safe_angle = magnitude.max(.00001)
        arc_length = length.max(0.0)
        radius = arc_length / safe_angle
        trim = radius * (magnitude / 2).tan()
        sign = Float.Switch(turn < 0, 1.0, -1.0)

    with Layout("Tangent Arc"):
        arc = Curve.Line().resample(count=count)
        t = nd.index / (count - 1).max(1)
        theta = magnitude * t
        local = Vector((sign * radius * (1.0-theta.cos()), 0,
                        radius * theta.sin() - trim))
        local = local.switch(is_null, Vector((0,0,(t-.5)*arc_length)))
        local = local.switch(count == 1, Vector((0,0,0)))
        arc.points.position = Rotation((0,start_angle,0)) @ local + pos

    arc.out()

# ----------------------------------------------------------------------------------------------------
# Build a Poly Line
# ----------------------------------------------------------------------------------------------------

@modifier()
def build_poly_line():
    """# Build Poly Line
    
    Append a vertex to an open polyline.
    """
    curve = Curve()
    use_position = Boolean(False, "Use Position")
    position = Vector((0,0,0), "Position")
    angle = Float.Angle(0.0, "Angle")
    length = Float.Distance(1.0, "Length", 0.0)
    plane_index = Integer.MenuSwitch({
        'XY': 0,
        'XZ': 1,
        'YZ': 2,
    }, menu=Input('Plane'), default_menu='XY')
    radius = Float(1.0, "Radius")

    with Layout("New Curve"):
        count = curve.points.count
        is_new = count < 2
        cag, sag = angle.cos(), angle.sin()
        target = Vector.Switch(use_position,
                Vector.IndexSwitch((cag, sag, 0), (sag, 0, cag), (0, cag, sag), index=plane_index).scale(length),
                position)
        new_curve = Curve.Line(end=target)
        new_curve.radius = radius

    with Layout("Target Point"):
        p0 = curve.points.sample_index(nd.position, index=count-2)
        p1 = curve.points.sample_index(nd.position, index=count-1)
        vect = (p1 - p0).normalize().scale(length)
        rot = Rotation.IndexSwitch((0, 0, angle), (0, angle, 0), (angle, 0, 0), index=plane_index)
        target = Vector.Switch(use_position,
                    p1 + rot @ vect,
                    position)

    with Layout("Append Point"):
        new_count = Integer(gnmath.max(count+1, 2))
        extended = Curve.Line().resample(count=new_count)
        extended.points.position = curve.points.sample_index(nd.position, index=nd.index)
        extended.points.radius = curve.points.sample_index(nd.radius, index=nd.index)

        last_sel = nd.index == new_count-1
        extended.points(last_sel).position = target
        extended.points(last_sel).radius = radius

    extended.switch(is_new, new_curve).out()

# ----------------------------------------------------------------------------------------------------
# Round corners
# ----------------------------------------------------------------------------------------------------

# Round every interior corner, retaining the ends and the spline structure.
@modifier()
def round_corners():
    """# Round Corners
    
    Round every interior corner, retaining the ends and the spline structure.
    """
    curve = Curve()
    selection = Boolean(True, "Selection", hide_value=True,
                        tip="Curve points whose corners should be rounded.")
    resolution = Integer(5, "Resolution", 0, 128)
    length = Float.Distance(1.0, "Length", 0.0,
        tip="Requested arc length at each corner, limited to fit adjacent segments.")
    original = Curve(curve)

    with Layout("Corner Geometry"):
        before = nd.offset_point_in_curve(point_index=nd.index, offset=-1)
        after = nd.offset_point_in_curve(point_index=nd.index, offset=1)
        p0 = curve.points.sample_index(nd.position, index=before.point_index_)
        p1 = curve.points.sample_index(nd.position, index=after.point_index_)
        incoming = nd.position-p0
        outgoing = p1-nd.position
        turn = incoming.normalize().dot(outgoing.normalize()).clamp(-1.0,1.0).acos()
        valid = selection & before & after & (turn > .00001) & (turn < pi-.00001)
        straight = curve.points.capture_attribute(
            selection & before & after & (turn <= .00001))
        radius = Float(0.0).switch(valid, length.max(0.0)/turn.max(.00001))

    with Layout("Rounded Polyline"):
        curve = curve.fillet(radius=radius, limit_radius=True, mode='Poly', count=resolution)

    with Layout("Straight Joints"):
        # Fillet adds Resolution points at a corner, but skips straight
        # joints. Insert the same number there, spread over Length.
        base = Curve(curve)
        previous = nd.offset_point_in_curve(point_index=nd.index, offset=-1)
        following = nd.offset_point_in_curve(point_index=nd.index, offset=1)
        p0 = base.points.sample_index(nd.position, index=previous.point_index_)
        p1 = base.points.sample_index(nd.position, index=following.point_index_)
        half_length = gnmath.min(length.max(0.0)/2,
            gnmath.min((nd.position-p0).length(), (p1-nd.position).length())/2)
        extent = (p1-nd.position).normalize().scale(half_length)
        for rep in repeat(base.points.count, curve=curve, added=Integer(0)):
            selected = base.points.sample_index(straight, index=rep.iteration)
            cuts = Integer.Switch(selected, 0, resolution)
            index = rep.iteration + rep.added
            center = base.points.sample_index(nd.position, index=rep.iteration)
            delta = base.points.sample_index(extent, index=rep.iteration)
            result = Curve(rep.curve)
            result.subdivide(cuts=Integer.Switch(nd.index == index, 0, cuts))
            t = Float(nd.index-index)/resolution.max(1)
            result.points((cuts > 0) & (nd.index >= index)
                          & (nd.index <= index+cuts)).position = center + delta.scale(2*t-1)
            rep.curve = result
            rep.added += cuts
        curve = rep.curve

    with Layout("Output"):
        curve = curve.switch(resolution == 0, original)
        curve.out()

# ----------------------------------------------------------------------------------------------------
# A rounded shape surrounding a curve
# ----------------------------------------------------------------------------------------------------

# Surrounding Shape
@modifier()
def surrounding_shape():
    """# Surrounding Shape
    """
    
    curve = Curve()
    resol = Integer(32, "Resolution", 12, 128)
    width = Float(1.0, "Width", 0)
    inflate = Float(1.0, "Inflate", 1.0)

    with Layout("Rounded Bezier"): 
        
        npoints = curve.points.count
        
        v0 = (nd.position - curve.points.sample_index(nd.position, index = nd.index - 1)).normalize()
        v1 = (curve.points.sample_index(nd.position, index = nd.index + 1) - nd.position).normalize()
        ag = gnmath.asin(v0.cross(v1).abs())
        
        xscale = width/2
        extend0 = curve.points.sample_index(nd.position - v1.scale(xscale), index=0)
        extend1 = curve.points.sample_index(nd.position + v0.scale(xscale), index=npoints - 1)
        
        ag.switch((nd.index == 0) | (nd.index==npoints - 1))
        
        curve.points.radius = ag.map_range(from_max=pi/2, to_min=1, to_max=inflate)
        
        curve.splines.type = 'BEZIER'
        curve.handle_type = 'Auto'
        curve.splines.resolution = 12

    with Layout("To mesh"):
        line = Curve.Line(start=(-width/2, 0, 0), end=(width/2, 0, 0))
        mesh = curve.to_mesh(profile_curve=line, scale=nd.radius)
        
    with Layout("Curve"):
        
        n = mesh.points.count
        n2 = n //2
        
        # Two additional points, exemple with n = 10, n2=5
        # [0, 1, 2, 3, 4] idx0=n2 [6, 7, 8, 9, 10] idx1=n + 1
        shape = Curve.Circle(resolution=n + 2)
        
        idx0 = n2
        idx1 = n + 1
        
        shape.points(nd.index < n2).position = mesh.points.sample_index(nd.position, index=nd.index*2)
        shape.points(nd.index > n2).position = mesh.points.sample_index(nd.position, index=n - (nd.index - n2 - 1)*2 - 1)
        
        shape.points(nd.index == idx0).position = extend1
        shape.points(nd.index == idx1).position = extend0
        
    with Layout("Back to Bezier for rounded extremities"):
        
        shape.splines.type = 'BEZIER'
        shape.handle_type = 'Auto'
        shape.resample(mode='Length', length=width/5)
        shape.resample(count=resol)
        
    shape.out()

# ====================================================================================================
# Bezier utilities
# ====================================================================================================

class Bezier(Package):

    prefix = "Bezier"


    # ----------------------------------------------------------------------------------------------------
    # Set a bezier point with relative left and right offsets
    # ----------------------------------------------------------------------------------------------------

    @group()
    def _set_point():
        """ ## Set a bezier point with handles

        Handles are set relatively to point position
        """
    
        c = Curve()
        index = Integer(0, "Index")
        pos = Vector(name="Position")
        left = Vector(name="Left")
        right = Vector(name="Right")
        
        
        sel = nd.index == index
        c(sel).position = pos
        c(sel).left_handle_position = pos + left
        c(sel).right_handle_position = pos + right
        
        c.out()

    # ----------------------------------------------------------------------------------------------------
    # Symmetrical copy of position and handles
    # ----------------------------------------------------------------------------------------------------
        
    @group()
    def _point_symmetry():
        """ ## Symmetrical copy a position and handles
        """
        
        c = Curve()
        index = Integer(0, "Index")
        sym = Integer.MenuSwitch({'X': 0, 'Y': 1, 'Z': 2}, menu=Input("Symmetry"))
        from_index = Integer(0, "From Index")
        
        hpos = nd.curve_handle_positions(relative=True).node
        
        pos0 = c.points.sample_index(nd.position, index=from_index)
        left0 = c.points.sample_index(hpos.left, index=from_index)
        right0 = c.points.sample_index(hpos.right, index=from_index)
        
        pos1 = Vector.IndexSwitch(
            (pos0 * (-1,  1,  1)),
            (pos0 * ( 1, -1,  1)),
            (pos0 * ( 1,  1, -1)),
            index=sym)
            
        left1 = Vector.IndexSwitch(
            (left0 * (-1,  1,  1)),
            (left0 * ( 1, -1,  1)),
            (left0 * ( 1,  1, -1)),
            index=sym)
        
        right1 = Vector.IndexSwitch(
            (right0* (-1,  1,  1)),
            (right0 * ( 1, -1,  1)),
            (right0 * ( 1,  1, -1)),
            index=sym)
            
        Bezier._set_point(c, index, pos1, right1, left1).out()

    # ====================================================================================================
    # Bezier Curly Bracket
    # ====================================================================================================

    @modifier(prefix=False)
    def curly_bracket():

        shaders.Colored.build()
        
        show = Float.Factor(1.0, "Show", 0, 1)
        height = Float(1.0, "Height")
        width  = Float(1.0, "Width")
        use_fill = Boolean(True, "Fill")
        mat = Material("Colored Mat", "Material")
        col = Color("White", "Color")
        
        
        with Layout("Base"):
            bracket = Curve.Circle().resample(count=11)
            bracket.splines.type = "Bezier"
            bracket.handle_type = 'Vector'
            
        with Layout("Dims"):
            h = (height/2)._lc("h")
            th_top = (h/12)._lc("h top")
            th_vrt = (1.15*th_top)._lc("h top")
            th_mid = (1.1*th_top)._lc("h top")
            x_vrt = (0.5*width)._lc("x vrt")
            
        with Layout("Build"):
            bracket = Bezier._set_point(bracket, 0, (x_vrt - th_vrt/2, h/2, 0), (0, -h/3, 0), (0, h/3, 0))
            bracket = Bezier._set_point(bracket, 1, (0, h - th_top, 0), (width/3, 0, 0), (0, th_top/3, 0))
            bracket = Bezier._set_point(bracket, 2, (0, h, 0), (0, -th_top/3, 0), (width/2, 0, 0))
            bracket = Bezier._set_point(bracket, 3, (x_vrt + th_vrt/2, h/2, 0), (0, h/3, 0), (0, -h/3, 0))
            bracket = Bezier._set_point(bracket, 4, (width, th_mid/2, 0), (-width/3, 0, 0), (0, -th_mid/3, 0))

            bracket = Bezier._set_point(bracket, 10, (width -th_top,  0, 0), (-width/3, 0, 0), (-width/3, 0, 0))
            
        with Layout("Y Symmetry"):
            for i in range(5):
                bracket = Bezier._point_symmetry(bracket, index=9-i, symmetry='Y', from_index=i)
                
        with Layout("Mesh"):
            mesh = Curve(bracket).fill()
            mesh.faces.material = mat
            mesh.faces['Color'] = col
            mesh.faces['Transparency'] = 1 - show
            
            bracket.switch(use_fill, mesh).switch(show == 0).out()

    # ====================================================================================================
    # Bezier Circle
    # ====================================================================================================

    @modifier()
    def circle():
        
        OFS = 0.552125
        
        radius = Float(1.0, "Radius")
        
        circle = Curve.Circle().resample(count=4)
        circle.splines.type = 'Bezier'
        circle.set_handle_type('Vector')
        
        circle.left_handle_position  = nd.position + Rotation((0, 0,  -pi/2 + nd.index*(pi/2))) @ (OFS, 0, 0)
        circle.right_handle_position = nd.position + Rotation((0, 0,  pi/2 + nd.index*(pi/2))) @ (OFS, 0, 0)
        
        circle.transform(scale=radius)
        
        circle.out()

    # ====================================================================================================
    # Rounded Rectangle
    # ====================================================================================================

    @modifier(prefix=False)
    def rounded_rectangle():
        
        sx = Float(1, "Size X")/2
        sy = Float(.5, "Size Y")/2
        rd_fac = Float.Factor(0.1, "Rounded", 0, 1)
        use_radius = Boolean(False, "Use Radius")
        radius = Float(0.01, "Radius", 0)
        resolution = Integer(12, "Resolution", 2, 128)
        fill_mesh = Boolean(False, "Fill Mesh")
        
        rd_size = gnmath.min(sx, sy)    
        rd = Float.Switch(use_radius, rd_size*rd_fac, radius.max(0).min(rd_size))
        
        line = Curve.Line().resample(count=8)
        
        line.splines.type = "BEZIER"
        
        corners = [
            Vector((-sx+rd, -sy,    0)),
            Vector(( sx-rd, -sy,    0)),
            Vector(( sx,    -sy+rd, 0)),
            Vector(( sx,     sy-rd, 0)),
            Vector(( sx-rd,  sy,    0)),
            Vector((-sx+rd,  sy,    0)),
            Vector((-sx,     sy-rd, 0)),
            Vector((-sx,    -sy+rd, 0)),
        ]
        
        tg=rd*0.552125

        # The other handle lies on the point to keep the straight sections straight.
        zero = (0, 0, 0)
        handles = [
            ((-tg, 0, 0), zero),
            (zero, (tg, 0, 0)),
            ((0, -tg, 0), zero),
            (zero, (0, tg, 0)),
            ((tg, 0, 0), zero),
            (zero, (-tg, 0, 0)),
            ((0, tg, 0), zero),
            (zero, (0, -tg, 0)),
        ]
        for i, (position, (left, right)) in enumerate(zip(corners, handles)):
            line = Bezier._set_point(
                line, index=i, position=position, left=left, right=right,
            )
        
        line.is_cyclic = True

        # Sample each rounded corner from the same Bezier control points.
        # Rounded Box needs exactly 4 * Resolution vertices, in stable order.
        count = resolution.max(2)
        mesh = Mesh.Circle(vertices=4*count, fill_type='N-Gon')
        corner = nd.index // count
        t = (nd.index % count) / (count - 1)
        starts = [corners[i] for i in (1, 3, 5, 7)]
        ends = [corners[i] for i in (2, 4, 6, 0)]
        control1 = [corners[i] + handles[i][1] for i in (1, 3, 5, 7)]
        control2 = [corners[i] + handles[i][0] for i in (2, 4, 6, 0)]
        p0 = Vector.IndexSwitch(*starts, index=corner)
        p1 = Vector.IndexSwitch(*control1, index=corner)
        p2 = Vector.IndexSwitch(*control2, index=corner)
        p3 = Vector.IndexSwitch(*ends, index=corner)
        mesh.position = (
            p0 * (1 - t)**3 + p1 * (3*(1 - t)**2*t)
            + p2 * (3*(1 - t)*t*t) + p3 * t**3
        )
        mesh = mesh.faces(fill_mesh.bnot()).delete(mode="Only Faces")

        with Geometry.MenuSwitch(menu=Input("Geometry"), default_menu='Curve') as geometry:
            line.out("Curve")
            mesh.out("Mesh")
        geometry.out()
