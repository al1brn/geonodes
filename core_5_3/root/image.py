# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.root.image
# Description: Shared Image socket root and handwritten operations.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

"""Shared Image socket root and handwritten operations.

$ DOC transparent
"""

from .socket import Socket

__author__ = "Alain Bernard"
__email__  = "lesideesfroides@gmail.com"
__copyright__ = "Copyright (c) 2025, Alain Bernard"
__license__ = "GNU GPL V3"

class Image(Socket):
    """ Image Socket.

    You can create an image with its name in `bpy.data.images`.

    Use the class `Texture` to create an Image from a Texture.

    ``` python
    from geonodes import GeoNodes, Image, nd, Texture, Geometry

    with GeoNodes("Image Test"):
        
        Geometry().out()
        
        img = Image(name="Image")
        img.info().out(panel="Image Info")
        
        Texture.Checker().out("Checker")
        
        img.image_texture().out("Image Texture")  
    ```  
    """

    SOCKET_TYPE = 'IMAGE'

    # ====================================================================================================
    # Class test    
    # ====================================================================================================

    # ====================================================================================================
    # Class test    
    # ====================================================================================================

    @classmethod
    def _class_test(cls):

        from geonodes import GeoNodes, Image, nd, Texture, Geometry

        with GeoNodes("Image Test"):
            
            Geometry().out()
            
            img = Image(name="Image")
            img.info().out(panel="Image Info")
            
            Texture.Checker().out("Checker")
            
            img.image_texture().out("Image Texture")




