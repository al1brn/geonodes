"""Select versioned generation data without initializing a core API."""

from importlib import import_module
from pathlib import Path

import bpy

_data_name = f'api_{bpy.app.version[0]}_{bpy.app.version[1]}'
_data_folder = Path(__file__).resolve().parent / _data_name
if not (_data_folder / '__init__.py').is_file():
    raise FileNotFoundError(f'Generation descriptions not found: {_data_folder}')

config = import_module('.' + _data_name + '.config', __package__)
node_dims = import_module('.' + _data_name + '.node_dims', __package__)
kernel = import_module('.' + _data_name + '.kernel', __package__)

# Explicit engine dependencies, all sourced from the selected version.
ATTRIBUTE_CLASSES = kernel.ATTRIBUTE_CLASSES
CLASS_NAMES = kernel.CLASS_NAMES
CamelCase = kernel.CamelCase
DATA_TYPE_HOMONYMS = kernel.DATA_TYPE_HOMONYMS
DOMAIN_CLASSES = kernel.DOMAIN_CLASSES
GEOMETRY_CLASSES = kernel.GEOMETRY_CLASSES
POINT_DOMAIN_CLASSES = kernel.POINT_DOMAIN_CLASSES
PYTHON_TYPES = kernel.PYTHON_TYPES
SOCKET_SHAPES = kernel.SOCKET_SHAPES
TREE_MODULES = kernel.TREE_MODULES
TREE_TYPES = kernel.TREE_TYPES
get_class_name = kernel.get_class_name
get_param_ui_name = kernel.get_param_ui_name
get_singular = kernel.get_singular
get_socket_type = kernel.get_socket_type
snake_case = kernel.snake_case

ADDITIONAL_IMPLEMENTATIONS = config.ADDITIONAL_IMPLEMENTATIONS
ADD_LOOP = config.ADD_LOOP
AUTO_INPUT_TYPE_NODES = config.AUTO_INPUT_TYPE_NODES
DEFAULT_IMPLEMENTATION = config.DEFAULT_IMPLEMENTATION
DEPRECATED_NODES = config.DEPRECATED_NODES
HANDWRITTEN_IMPLEMENTATIONS = config.HANDWRITTEN_IMPLEMENTATIONS
ITEM_IMPLEMENTATION = config.ITEM_IMPLEMENTATION
LOOP_ONLY = config.LOOP_ONLY
NO_STATIC_CODE = config.NO_STATIC_CODE
PROPERTIES = config.PROPERTIES
REPLACE = config.REPLACE
STATIC_IMPLEMENTATIONS = config.STATIC_IMPLEMENTATIONS
STATIC_IMPLEMENTATION_ONLY = config.STATIC_IMPLEMENTATION_ONLY

