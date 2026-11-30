# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.shadernodes
# Description: Lazy access to the Shader Nodes environment.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# ==================================================================================================

"""shadernodes environment; concrete classes are loaded lazily."""
from .shadernodes import ShaderNodes


def __getattr__(name):
    from importlib import import_module
    if name in ('sockets', 'generated'):
        return import_module('.' + name, __name__)
    generated = import_module('.generated', __name__)
    return getattr(generated, name)
