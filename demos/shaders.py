# ==================================================================================================
# geonodes
# Module: geonodes.demos.shaders
# Description: Reusable shader groups and demonstration materials.
# Updated: 2026-11-26
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

from geonodes import *

def demo(full=False):
    Colored.build(full=full)
    transparent.build(full=full)
    arrow.build(full=full)
    atom.build(full=full)
    formula.build(full=full)
    glass.build(full=full)
    chrome.build(full=full)
    Wood.build(full=full)
    Marble.build(full=full)
    basket_ball.build(full=full)

# ====================================================================================================
# Attribute-based coloration
# ====================================================================================================

class Colored(Package):

    @shader_group()
    def coloration_attributes(rebuild=False):
        """Expose the geometry attributes Color and Transparency."""

        Color(nd.attribute(
            attribute_type='GEOMETRY', attribute_name="Color",
        ).vector).out("Color")

        nd.attribute(
            attribute_type='GEOMETRY', attribute_name="Transparency",
        ).factor.out("Transparency")

    @shader()
    def colored_shiny():
        """Shiny colored material.
        
        Color and Transparency are defined by the geometry
        """

        roughness = 0.0
        coloration = Colored.coloration_attributes()
        
        shader = Shader.Principled(
            base_color=coloration,
            roughness=roughness,
        )
        shader.mix(
            shader=Shader.Transparent(), factor=coloration.transparency_,
        ).out()

    @shader()
    def colored():
        """Sating colored material.
        
        Color and Transparency are defined by the geometry
        """

        roughness = 0.5
        coloration = Colored.coloration_attributes()
        
        shader = Shader.Principled(
            base_color=coloration,
            roughness=roughness,
        )
        shader.mix(
            shader=Shader.Transparent(), factor=coloration.transparency_,
        ).out()

    @shader()
    def colored_mat():
        """Sating colored material.
        
        Color and Transparency are defined by the geometry
        """
        roughness = 1.0
        coloration = Colored.coloration_attributes()
        
        shader = Shader.Principled(
            base_color=coloration,
            roughness=roughness,
        )
        shader.mix(
            shader=Shader.Transparent(), factor=coloration.transparency_,
        ).out()

# ====================================================================================================
# Transparent
# ====================================================================================================

@shader()
def transparent():
    """A fully transparent material named Transparent."""
    Shader.Transparent(color=(1.0, 1.0, 1.0, 1.0)).out()

# ====================================================================================================
# Used by other demos
# ====================================================================================================

@shader()
def arrow():
    """ Arrow default shader.

    Read Color, Negative and Transparency attributes from Geometry
    """

    pos_color = Color(nd.attribute(attribute_type='GEOMETRY', attribute_name="Color").vector)
    negative  = nd.attribute(attribute_type='GEOMETRY', attribute_name="Negative").factor
    transp    = nd.attribute(attribute_type='GEOMETRY', attribute_name="Transparency").factor

    neg_color = pos_color.hue_saturation_value(hue=.5, saturation=.9, value=.9)
    color = pos_color.mix(neg_color, factor=negative)

    ped = Shader.Principled(
        base_color = color,
        roughness  = negative.map_range(to_min=.1, to_max=.9),
    )

    shader = ped.mix(shader=Shader.Transparent(), factor=transp)

    shader.out()

@shader()
def atom():
    """ Atom default shader.

    Read Color and Transparency attributes from Geometry
    """

    color = Color(nd.attribute(attribute_type='GEOMETRY', attribute_name="Color").vector)
    transp = nd.attribute(attribute_type='GEOMETRY', attribute_name="Transparency").factor

    ped = Shader.Principled(
        base_color = color,
        roughness  = 0.1,
    )

    shader = ped.mix(shader=Shader.Transparent(), factor=transp)

    shader.out() 

@shader()
def formula():
    """ Atom default shader.

    Read face_color and Transparency attributes from Geometry
    """

    color  = Color(nd.attribute(attribute_type='GEOMETRY', attribute_name="face_color").vector)
    transp = nd.attribute(attribute_type='GEOMETRY', attribute_name="Transparency").factor

    ped = Shader.Principled(
        base_color = color,
        roughness  = 1.0,
    )
    shader = ped.mix(shader=Shader.Transparent(), factor=transp)

    shader.out()        

@shader()
def glass():
    """Glass using the geometry float attribute 'IOR' for refraction.

    A zero or missing attribute falls back to ior (1.45 by default).
    """

    color=(1.0, 1.0, 1.0, 1.0)
    roughness=0.0
    ior=1.45

    geometry_ior = nd.attribute(
        attribute_type='GEOMETRY', attribute_name="IOR",
    ).factor
    effective_ior = geometry_ior + geometry_ior.compare(0.0, epsilon=0.0) * ior

    transp_fac = nd.attribute(
        attribute_type='GEOMETRY', attribute_name="Transparency",
    ).factor

    glass = Shader.Glass(
        color=color,
        roughness=roughness,
        ior=effective_ior,
    )

    glass.mix(Shader.Transparent(), factor=transp_fac).out()

@shader()
def chrome():
    """Chrome shader.

    Color, Roughness and Transparency are read from geometry
    """

    color = Color(nd.attribute(attribute_type='GEOMETRY', attribute_name="Color").vector)
    transp = nd.attribute(attribute_type='GEOMETRY', attribute_name="Transparency").factor
    roughness = nd.attribute(attribute_type='GEOMETRY', attribute_name="Roughness").factor

    ped = Shader.Principled(
        base_color=color,
        metallic=0.97,
        roughness=roughness,
    )

    shader = ped.mix(Shader.Transparent(), factor=transp)
    shader.out()

# ====================================================================================================
# Woods
# ====================================================================================================

class Wood(Package):

    prefix = "Wood"

    @shader()
    def handle():
        """Varnished brown wood with fine grain along the local Z axis.

        Rotation (Euler angles in radians) adjusts the grain direction.
        Generated coordinates keep the grain independent of object dimensions.
        """
        
        color1          ="#301407"
        color2          ="#965025"
        roughness       =0.22
        coat_roughness  =0.08
        rotation        =(0, 0, 0)

        with Layout("Wood Grain"):
            coord = nd.texture_coordinate().generated
            coord = nd.mapping(vector=coord, rotation=rotation)
            coord = nd.mapping(vector=coord, scale=(6, 6, 0.35))

            grain = Texture.Noise(
                vector=coord, scale=5, detail=3, roughness=0.65,
                distortion=0.3,
            )
            fine_grain = Texture.Noise(
                vector=coord, scale=35, detail=2, roughness=0.5,
            )
            factor = (grain.factor * 0.85 + fine_grain.factor * 0.15)
            factor = factor.map_range(
                from_min=0.25, from_max=0.75,
                interpolation_type="SMOOTHSTEP",
            )
            color = Color(color1).mix(Color(color2), factor=factor)

        with Layout("Polished Wood"):
            normal = nd.bump(
                strength=0.12, distance=0.015, height=fine_grain.factor,
            )
            Shader.Principled(
                base_color=color,
                roughness=roughness,
                normal=normal,
                coat_weight=1.0,
                coat_roughness=coat_roughness,
                coat_ior=1.5,
            ).out()

    @shader_group()
    def planks_splitter():

        vector = Vector(None, "Vector")

        with Panel("Planks"):
            scale      = Float(.6, "Scale")
            length     = Float(1, "Length")
            width      = Float(.2, "Width")
            gap        = Float(.002, "Gap")
            gap_smooth = Float.Factor(.73, "Gap Smooth", 0, 1)

        bricks = Texture.Brick(vector=vector, color1=.05, color2=1, mortar=0, bias=0,
                scale=scale, mortar_size=gap, mortar_smooth=gap_smooth, brick_width=length, row_height=width)

        bricks_offset = Texture.Brick(vector=vector, color1=.05, color2=1, mortar=0, bias=0,
                scale=scale, mortar_size=0, mortar_smooth=0, brick_width=length, row_height=width).factor

        is_mortar = bricks.factor.less_than(.01)
        offset = Vector(bricks_offset).scale(10)

        is_mortar.out("Mortar")
        (vector + offset).out("Vector")
        bricks.out("Color")
        offset.out("Offset")

    @shader_group()
    def base():

        vector = Vector(None, "Vector")

        with Panel("Colors"):
            col1 = Color("#181007FF", "Color 1")
            col2 = Color("#BD8B35FF", "Color 2")
            col1_fac = Float.Factor(.32, "Factor 1", 0, .5)
            col2_fac = Float.Factor(.45, "Factor 2", 0, .5)
            detail   = Float(5, "Detail", 0)

        with Panel("Coordinates"):
            scale      = Float(1.5, "Scale")
            stretch    = Float.Factor(.25, "Stretch", 0, 10)
            dist       = Float(2, "Distorsion")
            rot        = Float.Angle(0, "Rotation")

        with Panel("Appearance"):
            rough1 = Float.Factor(.23, "Roughness Min", 0, 1)
            rough2 = Float.Factor(.72, "Roughness Max", 0, 1)
            bump_fac = Float.Factor(.17, "Bump", 0, 1)
            bump_inv = Boolean(True, "Invert Bump")

        with Layout("Base"):
            sx = stretch
            sy = 1/stretch

            coord = nd.mapping(vector=vector, rotation=(0, 0, rot), scale=(sx, sy, sy))

            noise1 = Texture.Noise(vector=coord, scale=scale, detail=detail, distortion=dist).factor
            noise2 = Texture.Noise(vector=noise1, scale=3, detail=11, roughness=.7, lacunarity=2, distortion=0).factor

        with Layout("Color"):
            fac = noise2.map_range(col1_fac, 1 - col2_fac)
            col = col1.mix(col2, factor=fac)

        with Layout("Roughness"):
            roughness = noise2.map_range(to_min=rough1, to_max=rough2)

        with Layout("Bump"):
            bump = nd.bump(strength=bump_fac, height=noise2)
            bumpi = nd.bump(strength=bump_fac, height=noise2, invert=True)

            bump = bump.mix(bumpi, factor=bump_inv)

        ped = Shader.Principled(
            base_color = col,
            roughness  = roughness,
            normal     = bump,
            )

        ped.out()

    @shader_group()
    def planks_base():

        splitter = Wood.planks_splitter().link_inputs()

        wood = Wood.base(vector=splitter.vector_).link_inputs()

        m_color = Color("#2E150AFF", "Gap Color", panel="Colors")

        mortar = Shader.Principled(
            base_color = m_color,
            normal = nd.bump(strength=1, height=splitter.mortar_, invert=True),
            )

        shader = wood.mix(mortar, factor=splitter)

        shader.out()

    @shader(prefix=False)
    def wood():

        coord = nd.texture_coordinate().object

        Wood.base(vector=coord).out()

    @shader()
    def planks():

        coord = nd.texture_coordinate().object

        Wood.planks_base(vector=coord).out()


# ====================================================================================================
# Marble
# ====================================================================================================

class Marble(Package):

    prefix = "Marble"

    @shader_group()
    def base():
        """Polished white marble with smoky veins and fine mineral filaments.

        Two stages of coordinate distortion break up the veins. A soft halo
        surrounds their dark cores; finer veins and cloudy mineral variations
        add detail without carving deep grooves into the polished surface.
        Scale is independent of the tile dimensions. Object coordinates keep
        the pattern continuous on solid objects.
        """
        vector = Vector(None, "Vector")
        normal_input = Vector(None, "Normal")

        with Panel("Colors"):
            stone = Color("#F1EFE9FF", "Stone Color")
            cloud_color = Color("#B5B8B8FF", "Cloud Color")
            vein = Color("#424951FF", "Vein Color")

        with Panel("Veins"):
            scale = Float(1.8, "Scale", 0.001)
            distortion = Float(1.7, "Distortion", 0)
            detail = Float(5, "Detail", 0)
            vein_width = Float.Factor(0.065, "Vein Width", 0.001, 0.3)
            fine_amount = Float.Factor(0.28, "Fine Veins", 0, 1)
            rotation = Float.Angle(0.35, "Rotation")

        with Panel("Appearance"):
            roughness = Float.Factor(0.23, "Roughness", 0, 1)
            bump_strength = Float.Factor(0.035, "Bump", 0, 1)
            subsurface = Float.Factor(0.06, "Subsurface", 0, 1)
            coat = Float.Factor(0.12, "Coat", 0, 1)

        with Layout("Coordinate Distortion"):
            coord = nd.mapping(vector=vector, rotation=(0, 0, rotation),
                               scale=(scale, scale, scale))
            broad = Texture.Noise(vector=coord, scale=0.8, detail=3,
                                  roughness=0.65)
            warped = coord + (Vector(broad.color) - Vector((0.5, 0.5, 0.5))).scale(distortion)
            turbulence = Texture.Noise(vector=warped, scale=2.8, detail=detail,
                                       roughness=0.7)
            warped += (Vector(turbulence.color) - Vector((0.5, 0.5, 0.5))).scale(0.24)
            stretched = nd.mapping(vector=warped, scale=(1, 0.18, 1))

        with Layout("Veins and Mineral Clouds"):
            field = Texture.Noise(vector=stretched, scale=1.5, detail=1,
                                  roughness=0.6).factor
            # Local thickness variations keep the veins from looking drawn on.
            width_variation = turbulence.factor.map_range(to_min=0.4, to_max=1.4)
            distance = abs(field - 0.5) / width_variation
            core = distance.map_range(
                from_min=vein_width * 0.08, from_max=vein_width * 0.45,
                to_min=1, to_max=0, interpolation_type="SMOOTHSTEP",
            )
            halo = distance.map_range(
                from_min=vein_width * 0.3, from_max=vein_width * 2.5,
                to_min=1, to_max=0, interpolation_type="SMOOTHSTEP",
            )
            fine_field = Texture.Noise(vector=warped, scale=5.5, detail=3,
                                       roughness=0.65).factor
            fine = abs(fine_field - 0.5).map_range(
                from_min=0.001, from_max=0.009, to_min=1, to_max=0,
                interpolation_type="SMOOTHSTEP",
            )
            # Break the fine lines into mineral filaments rather than a grid.
            fine *= turbulence.factor.map_range(from_min=0.42, from_max=0.65)
            clouds = Texture.Noise(vector=warped, scale=3.2, detail=detail,
                                   roughness=0.7).factor
            color = stone.mix(cloud_color, factor=clouds * 0.32)
            color = color.mix(cloud_color, factor=halo * 0.65)
            color = color.mix(vein, factor=core * 0.85)
            color = color.mix(vein, factor=fine * fine_amount)

        with Layout("Polished Stone"):
            micro = Texture.Noise(vector=coord, scale=120, detail=2).factor
            normal = nd.bump(strength=bump_strength, distance=0.002, normal=normal_input,
                             height=clouds * 0.7 + micro * 0.03 - core * 0.1)
            surface_roughness = roughness + (clouds - 0.5) * 0.06
            Shader.Principled(
                base_color=color, roughness=surface_roughness, ior=1.5,
                normal=normal, subsurface_weight=subsurface,
                subsurface_radius=(1, 0.7, 0.45), subsurface_scale=0.025,
                coat_weight=coat, coat_roughness=0.16,
            ).out()

    @shader(prefix=False)
    def marble():
        """Continuous marble using object coordinates."""
        Marble.base(vector=nd.texture_coordinate().object).out()

    @shader_group()
    def tiles_splitter():
        """Split the local XY plane into square tiles by default.

        Length and Width are independent for rectangular tiles. Gap is the
        full joint width, in the same units as the coordinates. Each tile gets
        a constant random offset so its marble veins differ from its neighbors.
        Outputs: Mortar mask, Vector, and Offset.
        """
        vector = Vector(None, "Vector")

        with Panel("Tiles"):
            length = Float(1, "Length", 0.001)
            width = Float(1, "Width", 0.001)
            gap = Float(0.008, "Gap", 0)
            smooth = Float(0.004, "Gap Smooth", 0.0001)

        with Layout("Tile Grid"):
            x, y, z = vector.xyz
            u, v = x / length, y / width
            fu, fv = u.fract(), v.fract()
            edge = (fu.min(1 - fu) * length).min(fv.min(1 - fv) * width)
            mortar = edge.map_range(
                from_min=gap / 2, from_max=gap / 2 + smooth,
                to_min=1, to_max=0, interpolation_type="SMOOTHSTEP",
            )
            cell = Vector((u.floor(), v.floor(), 0))
            random = Texture.WhiteNoise(vector=cell)
            offset = Vector(random.color).scale(20)
            # A different in-plane orientation for each cut tile.
            coord = nd.mapping(vector=Vector((fu * length, fv * width, z)),
                               rotation=(0, 0, random.value * 2 * pi)) + offset

        mortar.out("Mortar")
        coord.out("Vector")
        offset.out("Offset")

    @shader()
    def tiles():
        """Square marble tiles with light gray grout, using object coordinates.

        The Tiles Splitter group controls tile dimensions and joint width.
        The Base group controls the marble appearance.
        """
        splitter = Marble.tiles_splitter(vector=nd.texture_coordinate().object)
        edge_normal = nd.bump(strength=0.4, distance=0.012,
                              height=1 - splitter.mortar_)
        marble = Marble.base(vector=splitter.vector_, normal=edge_normal)
        grain = Texture.Noise(vector=nd.texture_coordinate().object,
                              scale=180, detail=2).factor
        mortar = Shader.Principled(
            base_color=Color("#777A7AFF"), roughness=0.85,
            normal=nd.bump(strength=0.15, distance=0.002, height=grain,
                           normal=edge_normal),
        )
        marble.mix(mortar, factor=splitter.mortar_).out()


# ====================================================================================================
# Basket Ball
# ====================================================================================================

@shader()
def basket_ball():
    
    with Layout("UV Map"):
        uv = nd.uv_map(uv_map="UVMap").uv
        
        u, v, _ = uv.xyz
        lat = gnmath.cos((v - 0.5)*pi)
        
    with Layout("Skin"):
        size = 500
        
        fac = gnmath.sin(u*size)*gnmath.sin(v*size)
        fac = fac.map_range(.1, .9, interpolation_type="Smooth Step")
        
        orange1 = Color("#D65F0EFF") #D65F0EFF
        orange2 = Color("#7B381CFF")

        color = orange2.mix(orange1, factor=fac)
        
    with Layout("Black Lines"):

        black_color = Color("Black")

        line_width = 0.003
        softness = 0.5

        lat_safe = lat.max(0.01)
        outer_width = line_width / lat_safe
        inner_width = outer_width * (1 - softness)

        def meridian(center):

            delta = abs(u - center)

            # Distance circulaire dans l'intervalle UV [0, 1].
            # Par exemple, 0.99 est à une distance 0.01 de 0.
            distance = delta.min(1.0 - delta)

            return distance.map_range(
                from_min=inner_width,
                from_max=outer_width,
                to_min=1.0,
                to_max=0.0,
                interpolation_type="SMOOTHSTEP",
            )

        black = meridian(0.00)
        black = black.max(meridian(0.25))
        black = black.max(meridian(0.50))
        black = black.max(meridian(0.75))
    
    with Layout("Ellipses"):

        line_width = 0.003
        softness = 0.5

        def ellipse(center_u):

            radius = 0.125
            half_height = 0.40
            roundness = 3 #2.7

            du = abs(u - center_u)
            du = du.min(1.0 - du)

            du_normalized = du / radius
            dv_normalized = abs(v - 0.5) / half_height

            distance = radius * (
                du_normalized**roundness
                + dv_normalized**roundness
            ) ** (1.0 / roundness)

            outline_distance = abs(distance - radius)

            inner_width = line_width * (1.0 - softness)
            outer_width = line_width

            return outline_distance.map_range(
                from_min=inner_width,
                from_max=outer_width,
                to_min=1.0,
                to_max=0.0,
                interpolation_type="SMOOTHERSTEP",
            )

        ellipse_1 = ellipse(0.0)
        ellipse_2 = ellipse(0.5)

        black = black.max(ellipse_1)
        black = black.max(ellipse_2)
        
    with Layout("BSDF"):
        color = color.mix(
            black_color,
            factor=black,
        ) 

        
        ped = Shader.Principled(
            base_color = color,
        )
        
        ped.out()
        

    with Layout("Displacement"):

        # Relief des points orange
        skin_height = 0.0015

        # Profondeur des rainures noires
        groove_depth = 0.01

        # Les points orange ressortent.
        # (1 - black) évite d’ajouter des bosses dans les rainures.
        skin_displacement = fac * (1.0 - black) * skin_height

        # Les lignes noires sont creusées.
        groove_displacement = black * groove_depth

        height = skin_displacement - groove_displacement

        disp = nd.displacement(
            height=height,
            midlevel=0.0,
            scale=1.0,
        )

        disp.out()        
        
        
