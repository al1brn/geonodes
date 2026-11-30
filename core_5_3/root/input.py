# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.root.input
# Description: Shared Input socket root and handwritten operations.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

"""Shared Input socket root and handwritten operations.

$ DOC transparent
"""

from .socket import Socket

__author__ = "Alain Bernard"
__email__  = "lesideesfroides@gmail.com"
__copyright__ = "Copyright (c) 2025, Alain Bernard"
__license__ = "GNU GPL V3"

from .tree import Tree


# ====================================================================================================
# Input socket
# ====================================================================================================

class Input(Socket):

    __slots__ = Socket.__slots__ + ('name', 'panel', 'props')

    SOCKET_TYPE = 'CUSTOM'

    def __init__(self, name: str = None, panel: str = "", **props):
        """ Input Socket wrapping an output virtual socket.

        When plugging to the input socket of a Node, a New socket is creaated.

        Parameters
        ----------
        name : str, optional
            the name to give to the output default=None.

        panel : str, optional
            the panel to create if possible default="".

        props : dict
            socket properties

        """

        innode = Tree.current_tree().get_input_node()

        bsocket = None
        for bsock in innode._bnode.outputs:
            if bsock.type == 'CUSTOM':
                bsocket = bsock
                break

        if bsocket is None:
            raise RuntimeError(f"Impossible to initialize an Input socket: no output virtual socket found in node {innode}.")
        
        super().__init__(bsocket)

        self.name  = name
        self.panel = panel
        self.props = {**props}
