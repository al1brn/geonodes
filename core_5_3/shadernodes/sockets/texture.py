# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.shadernodes.sockets.texture
# Description: Handwritten Texture socket specialization for Shader Nodes.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# ==================================================================================================

"""Handwritten Texture socket specialization for Shader Nodes."""

from ...root.texture import Texture as RootTexture


class Texture(RootTexture):
    __slots__ = ()
