# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.geonodes.domains.corner
# Description: Handwritten Corner geometry-domain specialization.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

"""Handwritten Corner geometry-domain specialization.

$ DOC transparent
"""

__author__ = "Alain Bernard"
__email__  = "lesideesfroides@gmail.com"
__copyright__ = "Copyright (c) 2025, Alain Bernard"
__license__ = "GNU GPL V3"


from .domain import Domain


class Corner(Domain):
    """ > Corner domain of a <!Mesh>
    """

    DOMAIN_NAME = 'CORNER'

    @property
    def count(self):
        """ > Socket 'Corner Count' of node <&Node Domain Size>

        Returns
        -------
        Integer
        """
        return self._geo.domain_size().face_corner_count
