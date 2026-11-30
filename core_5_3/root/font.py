# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.root.font
# Description: Shared Font socket root and handwritten operations.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

"""Shared Font socket root and handwritten operations.

$ DOC transparent
"""

from .socket import Socket

__author__ = "Alain Bernard"
__email__  = "lesideesfroides@gmail.com"
__copyright__ = "Copyright (c) 2025, Alain Bernard"
__license__ = "GNU GPL V3"

class Font(Socket):
    """ Font Socket.

    A font object can be refered to by using its name in bpy.data.fonts.
    """

    SOCKET_TYPE = 'FONT'

    # ====================================================================================================
    # Class test    
    # ====================================================================================================

    @classmethod
    def _class_test(cls):

        from geonodes import GeoNodes, String, Font

        with GeoNodes("Font Test"):

            curves = String("Default Font").to_curves()
            curves += String("Input Font").to_curves(font=Font(None, "Font")).transform(translation=(0, 1.5, 0))
            curves += String("Arial Font (default if not found)").to_curves(font="Arial").transform(translation=(0, 3, 0))
            
            curves.out()






