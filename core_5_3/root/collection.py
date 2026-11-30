# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.root.collection
# Description: Shared Collection socket root and handwritten operations.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

"""Shared Collection socket root and handwritten operations.

$ DOC transparent
"""

from .socket import Socket

__author__ = "Alain Bernard"
__email__  = "lesideesfroides@gmail.com"
__copyright__ = "Copyright (c) 2025, Alain Bernard"
__license__ = "GNU GPL V3"


class Collection(Socket):
    """ Collection Socket.

    The Collection can be read from bpy.data.collections or passed with its name.

    ``` python
    import bpy
    from geonodes import GeoNodes, Collection, nd

    for c in "ABC":
        test_name = f"Test Coll {c}"
        coll = bpy.data.collections.get(test_name)
        if coll is None:
            coll = bpy.data.collections.new(test_name)
            bpy.context.collection.children.link(coll)

    with GeoNodes("Collection Test"):

        g = Collection("Test Coll A").info(transform_space='RELATIVE')
        g += Collection(name="From Input'").info(separate_children=True, reset_children=True)
        g += nd.collection_info("Test Coll B")
        g += nd.collection_info(bpy.data.collections["Test Coll C"])

        g.out()
    ```
    """

    SOCKET_TYPE = 'COLLECTION'

    # ====================================================================================================
    # Class test    
    # ====================================================================================================

    @classmethod
    def _class_test(cls):

        import bpy
        from geonodes import GeoNodes, Collection, nd

        for c in "ABC":
            test_name = f"Test Coll {c}"
            coll = bpy.data.collections.get(test_name)
            if coll is None:
                coll = bpy.data.collections.new(test_name)
                bpy.context.collection.children.link(coll)


        with GeoNodes("Collection Test"):

            g = Collection("Test Coll A").info(transform_space='RELATIVE')
            g += Collection(name="From Input'").info(separate_children=True, reset_children=True)
            g += nd.collection_info("Test Coll B")
            g += nd.collection_info(bpy.data.collections["Test Coll C"])

            g.out()


