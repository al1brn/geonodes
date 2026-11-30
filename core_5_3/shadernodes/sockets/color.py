# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.shadernodes.sockets.color
# Description: Handwritten Color socket specialization for Shader Nodes.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# ==================================================================================================

"""Handwritten Color socket specialization for Shader Nodes."""

from ...root.color import Color as RootColor


class Color(RootColor):
    __slots__ = ()

    def out(self, name=None, panel: str = ""):
        """Send to a group output or a color AOV."""
        if self._tree._is_group:
            return super().out(name=name, panel=panel)
        self._tree.aov_output(name='Color' if name is None else name, color=self)
