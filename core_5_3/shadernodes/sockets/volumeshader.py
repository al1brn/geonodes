# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.shadernodes.sockets.volumeshader
# Description: Handwritten VolumeShader socket specialization for Shader Nodes.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# ==================================================================================================

"""Handwritten VolumeShader socket specialization for Shader Nodes."""

from ...root.shader import VolumeShader as RootVolumeShader


class VolumeShader(RootVolumeShader):
    __slots__ = ()

    def out(self, name=None, panel=""):
        """Send to a group output or the material volume."""
        if self._tree._is_group:
            return super().out(name, panel=panel)
        self._tree.output_node.set_input_socket('Volume', self, create=False)
