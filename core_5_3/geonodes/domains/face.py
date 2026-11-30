# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.geonodes.domains.face
# Description: Handwritten Face geometry-domain specialization.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

"""Handwritten Face geometry-domain specialization.

$ DOC transparent
"""

__author__ = "Alain Bernard"
__email__  = "lesideesfroides@gmail.com"
__copyright__ = "Copyright (c) 2025, Alain Bernard"
__license__ = "GNU GPL V3"


from .domain import Domain


class Face(Domain):
    """ > Face domain of a <!Mesh>
    """

    DOMAIN_NAME = 'FACE'

    @property
    def count(self):
        """ > Socket 'Face Count' of node <&Node Domain Size>

        Returns
        -------
        Integer
        """
        return self._geo.domain_size().face_count
