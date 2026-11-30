# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.geonodes.domains.spline
# Description: Handwritten Spline geometry-domain specialization.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

"""Handwritten Spline geometry-domain specialization.

$ DOC transparent
"""

__author__ = "Alain Bernard"
__email__  = "lesideesfroides@gmail.com"
__copyright__ = "Copyright (c) 2025, Alain Bernard"
__license__ = "GNU GPL V3"


from .domain import Domain


class Spline(Domain):
    """ > Curve, or Spline, domain of a <!Curve>

    Methods of **Spline** class are nodes which accept a SPLINE or CURVE domain.

    In addition, the node <*Node Points of Curve> is implemented as method <#points>.
    """

    DOMAIN_NAME = 'CURVE'

    @property
    def count(self):
        """ > Socket 'Spline Count' of node <&Node Domain Size>

        Returns
        -------
        Integer
        """
        return self._geo.domain_size().spline_count
