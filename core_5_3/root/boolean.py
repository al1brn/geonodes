# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.root.boolean
# Description: Shared Boolean socket root and handwritten operations.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

"""Shared Boolean socket root and handwritten operations.

$ DOC transparent
"""

from .socket import Socket

__author__ = "Alain Bernard"
__email__  = "lesideesfroides@gmail.com"
__copyright__ = "Copyright (c) 2025, Alain Bernard"
__license__ = "GNU GPL V3"


from typing import Literal

from ..common.scripterror import NodeError

# =============================================================================================================================
# Boolean

class Boolean(Socket):
    """ Boolean socket

    !!! caution
        Boolean operations can't use python operator `and`, `or`,... use `&` `|` instead.


    ``` python
    from geonodes import *

    with GeoNodes("Boolean Test"):
        
        with Layout("Base"):
            a = Boolean(False, "False Entry")
            b = Boolean(True, "True Entry")
            # Constant
            c = Boolean(True)

            d = (a | b) & c
            d &= True
            
            d = d.bnot().warning("No output")
            
        with Layout("Named Attribute"):
            g = Mesh()
            g.points._Bool = a
            
            b = Boolean("Bool") | a
            g.faces.store("Another bool", b)

        with Layout("Grid Attribute"):
            vol = g.to_volume()
            vol.store_named_grid("Bool A", a)
        
        vol.enable_output(d).out()
    ```
    """

    SOCKET_TYPE = 'BOOLEAN'

    # ====================================================================================================
    # Class test    
    # ====================================================================================================

    @classmethod
    def _class_test(cls):

        from geonodes import GeoNodes, Mesh, Layout, Boolean

        with GeoNodes("Boolean Test"):
            
            with Layout("Base"):
                a = Boolean(False, "False Entry")
                b = Boolean(True, "True Entry")
                c = Boolean(True)

                d = (a | b) & c
                d &= True
                
                d = d.bnot().warning("No output")
                
            with Layout("Named Attribute"):
                g = Mesh()
                g.points._Bool = a
                
                b = Boolean("Bool") | a
                g.faces.store("Another bool", b)

            with Layout("Grid Attribute"):
                vol = g.to_volume()
                vol.store_named_grid("Bool A", a)
            
            vol.enable_output(d).out()


