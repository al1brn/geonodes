# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.root.menu
# Description: Shared Menu socket root and handwritten operations.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

"""Shared Menu socket root and handwritten operations.

$ DOC transparent
"""

from .socket import Socket

__author__ = "Alain Bernard"
__email__  = "lesideesfroides@gmail.com"
__copyright__ = "Copyright (c) 2025, Alain Bernard"
__license__ = "GNU GPL V3"

class Menu(Socket):
    """ Menu Socket.

    There are two main ways to create a Menu:
    - In a single instruction using the constructor : `geo = Geometry.MenuSwitch(...)`
    - Item per item using the `with` context : `with Geometry.MenuSwitch() as geo:`
    - From 5.2 : `Menu(str)` is accepted

    One can prefer the second method when the items need a lot of instructions to be built.
    Each context management creates a Layout.

    ``` python
    # First way
    item1 = Mesh.Cube()
    item2 = Mesh.UVSphere()
    item2 = Mesh.Cone()
    geo = Geometry.MenuSwitch({'Cube': item1, 'Sphere': item2, 'Cone': item3})

    # Second way
    with Geometry.MenuSwitch() as geo:
        Mesh.Cube().out("Cube")
        Mesh.UVSphere().out("Sphere")
        Mesh.Cone().out("Cone")

    # Or, to make the code clearer
    # Cube construction
    with Geometry.MenuSwitch() as geo:
        Mesh.Cube().out("Cube")

    # Sphere construction
    with geo:
        Mesh.UVSphere().out("Sphere")

    # Cone construction
    with geo:
        Mesh.Cone().out("Cone")

    # Tree output socket

    geo.out("Selected Geometry")
    ```

    In general, the selection socket is linked to the group input. Use the `Input` virtual socket
    to connect the Menu selector.


    ``` python
    from geonodes import GeoNodes, Geometry, Mesh, Menu, Input, Curve
    
    with GeoNodes("Menu Demo") as tree:
        
        # ----------------------------------------------------------------------------------------------------
        # First Menu
        # ----------------------------------------------------------------------------------------------------
        
        simple = Geometry().menu_switch("Input", {
            "Cube": Mesh.Cube(),
            "Ico": Mesh.IcoSphere(),
            "Cone": Mesh.Cone(), 
            },
            menu=Input("Simple Mesh", default="Ico"), 
            )

        # ----------------------------------------------------------------------------------------------------
        # Second Menu
        # ----------------------------------------------------------------------------------------------------
            
        profile = Curve.Circle(radius=.1)
            
        with Geometry.MenuSwitch() as from_curve:
            simple.out("Simple Mesh")
            
        with from_curve:
            Curve.Spiral().to_mesh(profile_curve=profile).out("Spiral")
            
        with from_curve:
            Curve.Circle().to_mesh(profile_curve=profile).out("Circle")
            
        from_curve.node.menu = Input("From Curve", default="Simple Mesh")
        
        # ----------------------------------------------------------------------------------------------------
        # Index Switch
        # ----------------------------------------------------------------------------------------------------
        
        curve = Curve.IndexSwitch(index=Input("Curve Index"))
        with curve:
            Curve.Spiral().out()
            
        with curve:
            Curve.Circle().out()
            
        with curve:
            Curve.Quadrilateral().out()
            
        # ----------------------------------------------------------------------------------------------------
        # Switch
        # ----------------------------------------------------------------------------------------------------
        
        curve.switch(Input("Mesh/Curve"), from_curve).out()
    ```
    """

    SOCKET_TYPE = 'MENU'

    # ====================================================================================================
    # Class test    
    # ====================================================================================================

    @classmethod
    def _class_test(cls):

        from geonodes import GeoNodes, Geometry, Mesh, Menu, Input, Curve
        
        with GeoNodes("Menu Demo") as tree:
            
            # ----------------------------------------------------------------------------------------------------
            # First Menu
            # ----------------------------------------------------------------------------------------------------
            
            simple = Geometry().menu_switch("Input", {
                "Cube": Mesh.Cube(),
                "Ico": Mesh.IcoSphere(),
                "Cone": Mesh.Cone(), 
                },
                menu=Input("Simple Mesh", default="Ico"), 
                )

            # ----------------------------------------------------------------------------------------------------
            # Second Menu
            # ----------------------------------------------------------------------------------------------------
                
            profile = Curve.Circle(radius=.1)
                
            with Geometry.MenuSwitch() as from_curve:
                simple.out("Simple Mesh")
                
            with from_curve:
                Curve.Spiral().to_mesh(profile_curve=profile).out("Spiral")
                
            with from_curve:
                Curve.Circle().to_mesh(profile_curve=profile).out("Circle")
                
            from_curve.node.menu = Input("From Curve", default="Simple Mesh")
            
            # ----------------------------------------------------------------------------------------------------
            # Index Switch
            # ----------------------------------------------------------------------------------------------------
            
            curve = Curve.IndexSwitch(index=Input("Curve Index"))
            with curve:
                Curve.Spiral().out()
                
            with curve:
                Curve.Circle().out()
                
            with curve:
                Curve.Quadrilateral().out()
                
            # ----------------------------------------------------------------------------------------------------
            # Switch
            # ----------------------------------------------------------------------------------------------------
            
            curve.switch(Input("Mesh/Curve"), from_curve).out()

                




