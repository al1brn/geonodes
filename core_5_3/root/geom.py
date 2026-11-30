# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.root.geom
# Description: Geometry helper class and domain-oriented operations.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

"""Geometry helper class and domain-oriented operations.

$ DOC transparent
"""

__author__ = "Alain Bernard"
__email__  = "lesideesfroides@gmail.com"
__copyright__ = "Copyright (c) 2025, Alain Bernard"
__license__ = "GNU GPL V3"

from ..common.scripterror import NodeError
from ..common.logging_utils import get_logger
from ..common.sockettype import SocketType
from ..common import utils as utils
from ..root.tree import Tree

logger = get_logger()

# =============================================================================================================================
# Interface for Geometry and Domain
# =============================================================================================================================

class Geom:

    __slots__ = ()

    """ Interface for Geometry and Domain.

    Child classes must implement properties:
    - _geo : pointing on the actuel Geometry instant
    - _selection : value of selection socket
    - _raw_sel : 


    Implement auto selection mechanism.
    """

    # ====================================================================================================
    # Returns the Geometry type (Mesh, Curve,...)
    # ====================================================================================================

    @property
    def _geo_type(self):
        return type(self._geo)
    
    @property
    def _is_domain(self):
        return self._geo != self
    
    # ====================================================================================================
    # Selection mechanism
    # ====================================================================================================

    # ----- Set the selection
    # Domain array index can be:
    # - a boolean
    # - an int -> int == index
    # - a tuple of ints -> or on (int == index)
    # - a slice -> index matches the slice

    # ----------------------------------------------------------------------------------------------------
    # Set the selection with the argument
    # Will be consumed later
    # ----------------------------------------------------------------------------------------------------

    def __call__(self, selection):
        if isinstance(selection, tuple):
            KO =  SocketType(selection[0]).type == 'STRING'
        else:
            KO =  SocketType(selection).type == 'STRING'
        if KO:
            raise NodeError(f"Domain(select) doesn't accept strings. Perhaps you want to write domain[{selection!r}].")
        self._selection = selection
        return self

    # ----------------------------------------------------------------------------------------------------
    # Consume the selection
    # ----------------------------------------------------------------------------------------------------

    def get_selection(self):

        from geonodes import nd, Layout, Float

        selection = self._selection
        self._selection = None

        if selection is None:
            return None
        
        # ---------------------------------------------------------------------------
        # Slice
        # ---------------------------------------------------------------------------

        if isinstance(selection, slice):
            with Layout(f"selection = {selection}", color='AUTO_GEN'):
                if selection.start is None:
                    selection = nd.index.less_than(selection.stop)
                elif selection.stop is None:
                    selection = nd.index.greater_equal(selection.start)
                else:
                    a = (selection.start + selection.stop)/2
                    dist = a - selection.start + .1
                    selection = Float(nd.index).equal(a, epsilon=dist)

        # ---------------------------------------------------------------------------
        # Tuple
        # ---------------------------------------------------------------------------

        elif isinstance(selection, tuple):
            with Layout(f"selection = tuple", color='AUTO_GEN'):
                sel = None
                idx = nd.index
                for item in selection:
                    if sel is None:
                        sel = idx.equal(item)
                    else:
                        sel |= idx.equal(item)

                selection = sel

        # ---------------------------------------------------------------------------
        # Index
        # ---------------------------------------------------------------------------

        else:
            socket_type = SocketType(selection)
            if socket_type.type in ['INT', 'VALUE', 'FLOAT']:
                with Layout(f"selection = []", color='AUTO_GEN'):
                    selection = nd.index.equal(selection)

        return selection

