# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.geonodes.domains.edge
# Description: Handwritten Edge geometry-domain specialization.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

"""Handwritten Edge geometry-domain specialization.

$ DOC transparent
"""

__author__ = "Alain Bernard"
__email__  = "lesideesfroides@gmail.com"
__copyright__ = "Copyright (c) 2025, Alain Bernard"
__license__ = "GNU GPL V3"


from .domain import Domain
from ...root.node import Node


class Edge(Domain):
    """ > Edge domain of a <!Mesh>
    """

    DOMAIN_NAME = 'EDGE'

    @property
    def count(self):
        """ > Socket 'Edge Count' of node <&Node Domain Size>

        Returns
        -------
        Integer
        """
        return self._geo.domain_size().edge_count

    # ----- To face groups

    @property
    def to_face_groups(self):
        """ > Node <&Node Edges to Face Groups>

        Returns
        -------
        Integer
        """
        return Node('Edges to Face Groups', named_sockets={'Boundary Edges': self.get_selection()})._out
