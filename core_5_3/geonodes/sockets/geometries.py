# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.geonodes.sockets.geometries
# Description: Handwritten Mesh, Curve, Cloud, Instances, GreasePencil and Volume classes.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

"""Handwritten Mesh, Curve, Cloud, Instances, GreasePencil and Volume classes.

$ DOC transparent
"""

__author__ = "Alain Bernard"
__email__  = "lesideesfroides@gmail.com"
__copyright__ = "Copyright (c) 2025, Alain Bernard"
__license__ = "GNU GPL V3"


import bpy

from ...common.scripterror import NodeError
from ... import constants
from ...common import utils as utils
from ...root.tree import Tree, Layout
from ...root.node import Node
from ...root.socket import NodeCache, Socket
from .geometry import Geometry
from ..domains import Vertex, Edge, Face, Corner, SplinePoint, Spline, CloudPoint, Instance, Layer

# =============================================================================================================================
# Mesh Geometry

class Mesh(Geometry):

    __slots__ = Geometry.__slots__ + ('points', 'edges', 'faces', 'corners')

    points: Vertex
    edges: Edge
    faces: Face
    corners: Corner

    """ > Mesh Geometry

    The **Mesh** exposes all methods specific to meshes.
    Since there is no ambiguity, the word **mesh** is omitted in the **snake_case** name of
    the methods:

    ``` python
    mesh = Mesh.Line() # Node 'Mesh Line'
    cloud = mesh.to_points() # Node 'Mesh to Points'
    ```

    Nodes requiring a domain parameter, are implemented in one of the four domains of Mesh: [`points`](#points),
    [`faces`](#faces), [`edges`](#edges) or [`corners`](#corners).

    Attributes
    ----------
    points : Vertex
        POINT domain
    faces : Face
        FACE domain
    edges : Edge
        EDGE domain
    corners : Corner
        CORNER domain
    """

    def _reset(self):

        super()._reset()

        self.points  = Vertex(self)
        self.edges   = Edge(self)
        self.faces   = Face(self)
        self.corners = Corner(self)

    # =============================================================================================================================
    # Operations

    def __sub__(self, other):
        if isinstance(other, tuple):
            return Mesh(self).difference(*other)
        else:
            return Mesh(self).difference(other)

# =============================================================================================================================
# Curve Geometry

class Curve(Geometry):

    __slots__ = Geometry.__slots__ + ('points', 'splines')

    points : SplinePoint
    splines : Spline

    """ > Curve Geometry

    The **Curve** class exposes all methods specific to curves.
    Since there is no ambiguity, the word **curve** is omitted in the name of
    the methods:

    ``` python
    curve = Curve.Line() # Node 'Curve Line'
    mesh= curve.fill() # Node 'Fill Curve'
    ```

    Nodes requiring a domain parameter, are implemented in one of the two domains of **Curve** <#points>,
    <#splines>.

    Attributes
    ----------
    points : SplinePoint
        POINT domain
    splines : Spline
        CURVE (or SPLINE) domain
    """

    def _reset(self):

        super()._reset()

        self.points  = SplinePoint(self)
        self.splines = Spline(self)


# =============================================================================================================================
# Cloud Geometry

class Cloud(Geometry):

    __slots__ = Geometry.__slots__ + ('points',)

    points : CloudPoint

    """ > Cloud of Points Geometry

    !!! note
        In Blender, the name can vary between **Point Cloud** and **Points**.
        In GeoNodes, the geometry is named **Cloud**.

    The **Cloud** exposes all methods specific to points cloud.
    Since there is no ambiguity, the word **points** is omitted in the name of
    the methods:

    ``` python
    curves = cloud.to_curves() # Node 'Points to Curves'
    ```

    Nodes requiring a domain parameter, are implemented in the domain <#points>.

    Attributes
    ----------
    points : CloudPoint
        POINT domain
    """

    def _reset(self):

        super()._reset()

        self.points  = CloudPoint(self)

# =============================================================================================================================
# Instances Geometry

class Instances(Geometry):

    __slots__ = Geometry.__slots__ + ('insts',)

    insts : Instance

    """ > Instances Geometry

    !!! note
        The name of geometry class is plural : **Instances** when the name of the
        domain is singular : <!Instance>. The named of the domain property is <#insts>.

    The **Instances** class exposes all methods specific to instances.
    Since there is no ambiguity, the word **instances** is omitted in the name of
    the methods:

    ``` python
    realized = instances.realize() # Node 'Realize Instances'
    ```
    Nodes requiring a domain parameter, are implemented in the domain <#insts>.

    Attributes
    ----------
    insts : Instance
        INSTANCES domain
    """

    def _reset(self):

        super()._reset()
        self.insts  = Instance(self)

# =============================================================================================================================
# Grease Pencil Geometry

class GreasePencil(Geometry):
    
    __slots__ = Geometry.__slots__ + ('layers',)

    layers : Layer

    """ > Grease Pencil Geometry

    Attributes
    ----------
    layers : Layer
        LAYER domain
    """
    def _reset(self):

        super()._reset()
        self.layers = Layer(self)

# =============================================================================================================================
# Volume Geometry

class Volume(Geometry):
    """ > Volume Geometry

    The **Volume** class exposes all methods specific to volume.
    Since there is no ambiguity, the word **volume** is omitted in the name of
    the methods:

    ``` python
    cube = Volume.Cube() # Node 'Volume Cube'
    ```
    """
    def _reset(self):
        super()._reset()
