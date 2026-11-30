# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.geonodes.sockets.material
# Description: Handwritten Material socket specialization for Geometry Nodes.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# ==================================================================================================

"""Handwritten Material socket specialization for Geometry Nodes."""

from ...root.material import Material as RootMaterial


class Material(RootMaterial):
    __slots__ = ()
