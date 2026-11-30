# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.geonodes.sockets.texture
# Description: Handwritten Texture socket specialization for Geometry Nodes.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# ==================================================================================================

"""Handwritten Texture socket specialization for Geometry Nodes."""

from ...root.texture import Texture as RootTexture


class Texture(RootTexture):
    __slots__ = ()
