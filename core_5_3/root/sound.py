# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.root.sound
# Description: Shared Sound socket root and handwritten operations.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# ==================================================================================================

"""Shared sound socket root."""
from .socket import Socket


class Sound(Socket):
    __slots__ = ()
    SOCKET_TYPE = 'SOUND'
