# ==================================================================================================
# geonodes
# Module: kernel
# Source: geonodes.generation.api_5_3.kernel
# Description: Exports of the version-local type mappings and naming utilities.
# Blender: 5.3.x
# Updated: 2026-11-26
# SPDX-License-Identifier: GPL-3.0-only
# ==================================================================================================

"""Exports of the version-local type mappings and naming utilities."""

from .constants import TREE_TYPES, TREE_MODULES
from .constants import CLASS_NAMES, GEOMETRY_CLASSES, DOMAIN_CLASSES, POINT_DOMAIN_CLASSES, ATTRIBUTE_CLASSES
from .constants import DATA_TYPE_HOMONYMS, PYTHON_TYPES, SOCKET_SHAPES

from .utils import snake_case, CamelCase, get_singular
from .utils import get_socket_type, get_class_name, get_param_ui_name, get_param_name
