# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.shadernodes.sockets.float
# Description: Handwritten Float socket specialization for Shader Nodes.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# ==================================================================================================

"""Handwritten Float socket specialization for Shader Nodes."""

from ...root.float import Float as RootFloat


class Float(RootFloat):
    __slots__ = ()

    def out(self, name=None, **props):
        """Send to a group output, material thickness, or a named value AOV."""
        if self._tree._is_group:
            return super().out(name=name, **props)
        if name is None:
            self._tree.set_thickness(self)
        else:
            self._tree.aov_output(name=name, value=self)
