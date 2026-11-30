# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.geonodes
# Description: Lazy access to the Geometry Nodes environment.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# ==================================================================================================

"""geonodes environment; concrete classes are loaded lazily."""
from .geonodes import GeoNodes


def __getattr__(name):
    from importlib import import_module
    if name in ('sockets', 'generated', 'domains'):
        return import_module('.' + name, __name__)
    generated = import_module('.generated', __name__)
    return getattr(generated, name)
