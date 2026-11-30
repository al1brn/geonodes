# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.constants
# Description: Active generated configuration and shared runtime constants for this API.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

"""Active generated configuration and shared runtime constants for this API.

$ DOC hidden
"""

__author__ = "Alain Bernard"
__email__  = "lesideesfroides@gmail.com"
__copyright__ = "Copyright (c) 2025, Alain Bernard"
__license__ = "GNU GPL V3"
# Set / unset to debug somewhere in the package
GLOBAL_DEBUG = False

# ====================================================================================================
# Import from last generated module
# ====================================================================================================

#from .config_5_0_0 import *
#from .config_5_1_0 import *
#from .config_5_2_0_LTS import *
#from .config_5_3_0_Beta import *
from .config_5_3_0 import *

# ====================================================================================================
# OPTIONS
# ====================================================================================================

SWITCH_JUMP = True

# ====================================================================================================
# Constants
# ====================================================================================================

EMPTY_SOCKET = 'EMPTY_SOCKET'

# ====================================================================================================
# SOCKET_SHAPES
# ====================================================================================================

SOCKET_SHAPES = {
    'Auto'      : 'AUTO',
    'Dynamic'   : 'DYNAMIC',
    'Field'     : 'FIELD',
    'Grid'      : 'GRID',
    'List'      : 'LIST',
    'Single'    : 'SINGLE',
}

# ====================================================================================================
# Array type combination
# ====================================================================================================

ARRAY_TYPES = {
    'VECTOR'  : {'shape': (3,),  'combine': 'Combine XYZ',    'init': 'Vector',   'param': 'vector'},
    'ROTATION': {'shape': (3,),  'combine': 'Combine XYZ',    'init': 'Rotation', 'param': 'rotation'},
    'RGBA'    : {'shape': (4,),  'combine': 'Combine Color',  'init': 'Color',    'param': 'color'},
    'MATRIX'  : {'shape': (16,), 'combine': 'Combine Matrix', 'init': None},
}

TOOL_ONLY = (
    '3D Cursor',
    'Mouse Position',
    'Viewport Transform',
    'Active Element',
    'Selection',
    'Set Selection',
    'Face Set',
    'Set Face Set',
)

MODIFIER_ONLY = (
    'Simulation Input',
    'Viewer',
)

PAIRED_NODES = {
    'GeometryNodeRepeatOutput'                  : 'GeometryNodeRepeatInput',
    'GeometryNodeSimulationOutput'              : 'GeometryNodeSimulationInput',
    'GeometryNodeForeachGeometryElementOutput'  : 'GeometryNodeForeachGeometryElementInput',
    'NodeClosureOutput'                         : 'NodeClosureInput',
}

# ====================================================================================================
# Ignored Sockets
# ====================================================================================================

# Some sockets are not available for all tree

IGNORED_SOCKETS = {
    'ShaderNodeCombineColor' : ('alpha',), # Shader combinaison doesn't support Alpha
}

