# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.geonodes.sockets.rotation
# Description: Handwritten Rotation socket specialization for Geometry Nodes.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# ==================================================================================================

"""Handwritten Rotation socket specialization for Geometry Nodes."""

from ...root.rotation import Rotation as RootRotation


class Rotation(RootRotation):
    __slots__ = ()
