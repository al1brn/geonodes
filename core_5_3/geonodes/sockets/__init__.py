# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.geonodes.sockets
# Description: Handwritten socket specializations for Geometry Nodes.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# ==================================================================================================

"""Environment-specific handwritten socket classes."""
from .matrix import Matrix
from .bundle import Bundle
from .material import Material
from .color import Color
from .vector import Vector
from .object import Object
from .float import Float
from .font import Font
from .boolean import Boolean
from .integer import Integer
from .menu import Menu
from .geometry import Geometry
from .collection import Collection
from .string import String
from .rotation import Rotation
from .image import Image
from .closure import Closure
from .geometries import Mesh, Curve, Cloud, Instances, GreasePencil, Volume
from .sound import Sound
from .texture import Texture
