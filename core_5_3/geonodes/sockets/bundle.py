# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.geonodes.sockets.bundle
# Description: Handwritten Bundle socket specialization for Geometry Nodes.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# ==================================================================================================

"""Handwritten Bundle socket specialization for Geometry Nodes."""

from ...root.bundle import Bundle as RootBundle
from ...common.sockettype import SocketType


class Bundle(RootBundle):
    __slots__ = ()

    def __getitem__(self, key):
        """Read an item by path, optionally with an explicit socket type."""
        if self._is_list:
            return super().__getitem__(key)
        if isinstance(key, tuple):
            if len(key) == 3:
                socket_shape = key[2]
                key = key[:2]
            else:
                socket_shape = None

            if len(key) != 2:
                raise ValueError('Bundle item access expects (path, socket_type, shape).')
            
            path, socket_type = key
            socket_type = SocketType.convert_type_for_node(
                socket_type, 'NodeGetBundleItem', 'socket_type')
            return self.get_item(path=path, socket_type=socket_type, shape=socket_shape)

        return self.get_item(path=key)

    def __setitem__(self, path, value):
        """Store an item through set_item, which updates this bundle."""
        self.store_item(path=path, item=value)
