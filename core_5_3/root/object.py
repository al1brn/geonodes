# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.root.object
# Description: Shared Object socket root and handwritten operations.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

"""Shared Object socket root and handwritten operations.

$ DOC transparent
"""

from .socket import Socket

__author__ = "Alain Bernard"
__email__  = "lesideesfroides@gmail.com"
__copyright__ = "Copyright (c) 2025, Alain Bernard"
__license__ = "GNU GPL V3"


class Object(Socket):
    """ Object Socket.

    An object can be refered to using its name in bpy.data.objects.

    ``` python
    from geonodes import GeoNodes, Image, nd, Bundle, Object, Mesh, Input, Geometry

    with GeoNodes("Object Test"):
        
        # Default cube
        with Bundle() as b0:
            def_cube = Object("Cube")
            def_cube.info().out()
            
        # User object
        with Bundle() as b1:
            Object("Cube", name="Object").info().out()
            
        # Selft object
        with Bundle() as b2:
            sobj = nd.self_object
            nd.self_object.info().node.link_outputs(None, exclude=["Geometry"])
            Geometry().out()
            
        sig = b0.get_signature()
            
        bundle = Bundle.MenuSwitch(
            menu = Input("Object Selection", default_value="Self"),
            Cube = b0,
            Input = b1,
            Self  = b2)
            
        bundle.separate(signature=sig).out()    
    ```
    """

    SOCKET_TYPE = 'OBJECT'

    # ====================================================================================================
    # Class test    
    # ====================================================================================================

    @classmethod
    def _class_test(cls):

        from geonodes import GeoNodes, Image, nd, Bundle, Object, Mesh, Input, Geometry

        with GeoNodes("Object Test"):
            
            # Default cube
            with Bundle() as b0:
                def_cube = Object("Cube")
                def_cube.info().out()
                
            # User object
            with Bundle() as b1:
                Object("Cube", name="Object").info().out()
                
            # Selft object
            with Bundle() as b2:
                sobj = nd.self_object
                nd.self_object.info().node.link_outputs(None, exclude=["Geometry"])
                Geometry().out()
                
            sig = b0.get_signature()
                
            bundle = Bundle.MenuSwitch(
                menu = Input("Object Selection", default_value="Self"),
                Cube = b0,
                Input = b1,
                Self  = b2)
                
            bundle.separate(signature=sig).out()

            





