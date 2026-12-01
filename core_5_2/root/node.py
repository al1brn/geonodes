"""
This file is part of the geonodes distribution (https://github.com/al1brn/geonodes).
Copyright (c) 2025 Alain Bernard.

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, version 3.

This program is distributed in the hope that it will be useful, but
WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program. If not, see <http://www.gnu.org/licenses/>.

$ DOC transparent

-----------------------------------------------------
Scripting Geometry Nodes
-----------------------------------------------------

module : nodeclass
------------------
- Node: base class to create a node


updates
-------
- creation : 2024/07/23
- update :   2024/09/04
- update :   2025/01/12
- update :   2025/01/18 # G as dynamic class
- update :   2025/03/27 # Blender 4.4 : panels can be nested
- update :   2025/11/20 # Blender 5.0
- update :   2025/11/30 # New structure
"""

__author__ = "Alain Bernard"
__email__  = "lesideesfroides@gmail.com"
__copyright__ = "Copyright (c) 2025, Alain Bernard"
__license__ = "GNU GPL V3"

import numpy as np
import bpy

from ..common import blender as blender
from ..common.scripterror import NodeError
from .. import constants
from ..common import utils as utils
from ..kernel.colors import SysColor
from ..common.sockettype import SocketType
from ..common.utils import Break
from ..common.signature import Signature
from .tree import Tree
from ..common.treeinterface import ItemPath, TreeInterface

from typing import Literal, Any

class Node: ...
class Socket: ...

IN_OUT = Literal['INPUT', 'OUTPUT']

# ====================================================================================================
# Sockets
# ====================================================================================================

class Sockets:

    __slots__ = ('_node', '_node_sockets', '_homonyms', '_multi_names', '_multi_type', '_parameter_names')

    def __init__(self, node_sockets: bpy.types.bpy_prop_collection, node: Node = None,
                 parameter_names=()):
        """ This class wrap Node inputs and outputs collection.
        """

        self._node = node
        self._node_sockets = node_sockets
        self._parameter_names = tuple(parameter_names)
        self._multi_names = []
        self._multi_type  = None

        # ---------------------------------------------------------------------------
        # Detect the homonyms
        # Consider as one socket all the sockets with the same name
        # but with different types and only of them enabled
        # ---------------------------------------------------------------------------

        groups = {}
        for bsocket in node_sockets:
            if bsocket.type == 'CUSTOM':
                continue

            if bsocket.is_multi_input:
                self._multi_names.append(bsocket.name)
                self._multi_names.append(utils.snake_case(bsocket.name))
                self._multi_type = SocketType(bsocket)

            name = utils.get_socket_name(bsocket)
            if name not in groups:
                groups[name] = {'count': 0, 'enabled': 0, 'socket_ids': set(), 'bsockets': []}
            groups[name]['count'] += 1
            if bsocket.enabled:
                groups[name]['enabled'] += 1
            groups[name]['socket_ids'].add(bsocket.bl_idname)
            groups[name]['bsockets'].append(bsocket)

        self._homonyms = []
        for name, d in groups.items():
            # A group is made with more than one socket
            if d['count'] == 1:
                continue

            # One socket only must be enabled
            if d['enabled'] != 1:
                continue

            # The number of socket ids must match the number of sockets in the group
            if len(d['socket_ids']) != d['count']:
                continue

            # We have an homonym
            self._homonyms.append(name)

        if self._multi_names:
            for name, socket in self.named_sockets:
                if socket.is_multi_input:
                    self._multi_names.extend((name, utils.snake_case(name)))

    # ====================================================================================================
    # Get the list of sockets
    # ====================================================================================================

    @property
    def named_sockets(self) -> list[(str, Socket)]:
        """ Returns list of couples (unique name, socket)

        Returns
        -------
        list of (name, socket)
        """
        used = {utils.snake_case(name) for name in self._parameter_names}
        sockets = []
        for socket in self._node_sockets:

            if socket.type == 'CUSTOM' or not socket.enabled:
                continue

            socket_name = utils.get_socket_name(socket)

            unique = socket_name
            index = 0
            while utils.snake_case(unique) in used:
                index += 1
                unique = f"{socket_name}_{index}"
            used.add(utils.snake_case(unique))

            if socket.is_output:
                socket = self._node._to_socket(socket) if self._node is not None else utils.to_socket(socket)

            sockets.append((unique, socket))

        return sockets
    
    def __iter__(self):
        return ((name, socket) for name, socket in self.named_sockets)
    
    @property
    def names(self) -> list[str]:
        return [d[0] for d in self.named_sockets]
    
    @property
    def keys(self) -> list[(str, str)]:
        return [(unique, socket.type) for unique, socket in self]
    
    # ====================================================================================================
    # By index
    # ====================================================================================================

    def by_index(self, index: int) -> Socket:
        return self.named_sockets[index]
    
    def by_identifier(self, identifier: str) -> Socket:
        for socket in self._node_sockets:
            if socket.identifier == identifier:
                return socket
        return None
            
    def by_name(self, name) -> Socket:

        if isinstance(name, tuple) and len(name) == 2:
            stype = SocketType.from_type(name[1]).type
            name  = name[0]
        else:
            stype = None

        if name.startswith('ID_'):
            return self.by_identifier(name[3:])

        for unique, socket in self:
            if name not in [unique, utils.snake_case(unique)]:
                continue
            if stype is not None and stype != socket.type:
                continue

            return socket

        return None
    
    def __getitem__(self, index) -> Socket:
        socket = None
        if isinstance(index, (int, np.int32, np.int64)):
            socket = self.by_index(index)
        elif isinstance(index, str) or isinstance(index, tuple):
            if isinstance(index, str):
                socket = self.by_identifier(index)
            if socket is None:
                socket = self.by_name(index)
        if socket is None:
            raise IndexError(f"Index {index} not valid in sockets {self.names}.")
        return socket
    
    # ====================================================================================================
    # Socket rank
    # ====================================================================================================

    def get_socket_rank(self, socket):
        bsocket = utils.get_bsocket(socket)
        rank = 0
        for _, sock in self:
            if utils.get_bsocket(sock) == bsocket:
                return rank
            rank += 1
        return None
    

# ====================================================================================================
# Node
# ====================================================================================================

class Node:
    __slots__ = (
        '_tree', '_bnode', '_inputs', '_outputs',
        '_created_sockets','_geo_classes',
        '_has_dyn_in', '_has_dyn_out',
        '_has_items', '_items',
        '_use_interface', '_interface', '_interface_in_out',
        '_is_paired_input', '_is_paired_output', '_paired_input_node', '_paired_output_node',
        '_link_ignore', '_stack',
    )
    
    def __init__(self, node_name: str, *args, named_sockets: dict | None = None, **parameters):
        """ Node wrapper.

        A node can have dynamic sockets in two ways:
        - _has_items : with an items collection
        - _use_interface : with a NodeTree

        Positional values populate the single active multi-input socket, or
        an items collection whose creation method has no name argument.
        Configure node parameters first, then positional values, then names.
        Named socket values must be passed with named_sockets= or keywords.

        Attributes
        ----------
        _tree : bpy.types.NodeTree
            the tree the node belongs to

        _bnode : bpy.types.Node
            the Blender wrapped Node

        _has_dyn_in : bool
            able to create dynamic input sockets

        _has_dyn_out : bool
            able to create dynamic output sockets

        _has_items : bool
            has at least one collection of dynamic items

        _items : dict['INPUT', 'OUTPUT']
            items collections or None

        _use_interface : bool
            the node dynamic sockets are managed with a NodeTree interface

        _interface : TreeInterface
            interface of the node if it exists

        _ _interface_in_out (dict['INPUT', 'OUTPUT']) : in_out argument to access the Tree
        _is_paired_input : bool
            the node is the input node of a zone of paired nodes

        _is_paired_output : bool
            the node is the output node of a zone of paired nodes

        _paired_input_node : Node
            paired input node

        _paired_output_node : Node
            paired output node

        - _link_ignore : ignore these sockets in link_inputs method (already set)
        - _stack : call stack for warnings

        !!! note
            NodeTree interface is used for Group Input and Output nodes and for Group node.

            - Group Node : the input sockets are interface sockets for the TreeNode
            - Group Input Node : the output sockets are input sockets of the interface
            - Group Output Node : the input sockets are output sockets of the interface

        !!! note
            The '_out' property returns the first enabled output socket

        Parameters
        ----------
        node_name : str
            Node name

        *args : value | Socket
            Values for the active multi-input socket or numbered items.

        named_sockets : dict, optional
            Initialization values for named input sockets; default=None.

        **parameters : dict
            node parameters and sockets
        """

        # ----------------------------------------------------------------------------------------------------
        # Initialize
        # ----------------------------------------------------------------------------------------------------

        self._stack = None

        self._tree = Tree.current_tree()
        if self._tree is not None and not self._tree._rebuild:
            raise Break()

        btree = self._tree._btree
        tree_type = btree.bl_idname

        # ----------------------------------------------------------------------------------------------------
        # Create node / load existing bnode
        # ----------------------------------------------------------------------------------------------------

        create_node = isinstance(node_name, str)
        if create_node:
            bl_idname = utils.get_node_bl_idname(node_name, tree_type)

            self._bnode = btree.nodes.new(type=bl_idname)
            self._bnode.select = False
            self._tree.check_node_validity(self._bnode)

        else:
            try:
                self._bnode = node_name
            except Exception as e:
                raise NodeError(f"Impossible to initialize Node with value <{node_name}>.\n" +
                                f"'node_name' must be either a node name or an existing node.\n. {str(e)}")
            bl_idname = self._bnode.bl_idname

        node_info = constants.NODE_INFO[bl_idname]
        self._inputs  = Sockets(self._bnode.inputs, node=self,
                                parameter_names=node_info['params'])
        self._outputs = Sockets(self._bnode.outputs, node=self)

        # ----------------------------------------------------------------------------------------------------
        # Dynamic sockets with items
        # ----------------------------------------------------------------------------------------------------

        self._created_sockets = {}
        self._geo_classes = {}

        # Able to create sockets
        self._has_dyn_in  = False
        self._has_dyn_out = False

        # Has items
        self._has_items = bl_idname in constants.ONE_ITEMS_NODES
        self._items = {'INPUT': None, 'OUTPUT': None}

        # Paired nodes
        self._is_paired_output = False
        self._is_paired_input  = False

        if self._has_items:
            items = getattr(self._bnode, constants.ONE_ITEMS_NODES[bl_idname])
            items.clear()

            found = False
            for in_out, socks in zip(('INPUT', 'OUTPUT'), (self._bnode.inputs, self._bnode.outputs)):
                for sock in socks:
                    if sock.type == 'CUSTOM':
                        found = True
                        self._items[in_out] = items
                        break
                if found:
                    break

            assert found, f"Algo error for node [{node_name}], no custom sockets for items '{constants.ONE_ITEMS_NODES[bl_idname]}'."

            self._has_dyn_in  = self._items['INPUT'] is not None
            self._has_dyn_out = self._items['OUTPUT'] is not None

        # ----------------------------------------------------------------------------------------------------
        # Parameters / sockets
        # ----------------------------------------------------------------------------------------------------

        params  = {}
        sockets = {}
        for name, value in parameters.items():
            if name in node_info['params']:
                params[name] = value
            else:
                sockets[name] = value

        # Parameters first to configure the node
        self.set_parameters(**params)

        # ----------------------------------------------------------------------------------------------------
        # Eliminate optional sockets
        # ----------------------------------------------------------------------------------------------------

        """
        if (named_sockets is not None) and ('_OPTIONAL_SOCKETS' in named_sockets):
            opts = named_sockets.pop('_OPTIONAL_SOCKETS')
            for sock_name, sock_value in named_sockets.copy().items():
                if sock_value is None:
                    named_sockets.pop(sock_name)
        """

        # ----------------------------------------------------------------------------------------------------
        # Dynamic sockets with NodeTree
        # ----------------------------------------------------------------------------------------------------

        self._use_interface = False

        if bl_idname == 'NodeGroupInput':

            self._use_interface = True

            self._interface = TreeInterface(self._tree._btree)
            self._interface_in_out  = {'INPUT': None, 'OUTPUT': 'INPUT'}
            self._has_dyn_out = True

        elif bl_idname == 'NodeGroupOutput':

            self._use_interface = True

            self._interface = TreeInterface(self._tree._btree)
            self._interface_in_out  = {'INPUT': 'OUTPUT', 'OUTPUT': None}
            self._has_dyn_in = True

        # ----------------------------------------------------------------------------------------------------
        # Group Node
        # Read only interface
        # ----------------------------------------------------------------------------------------------------

        elif bl_idname in ['GeometryNodeGroup', 'ShaderNodeGroup']:

            self._use_interface = True

            self._interface = TreeInterface(self._bnode.node_tree)
            self._interface_in_out  = {'INPUT': 'INPUT', 'OUTPUT': 'OUTPUT'}

        # ----------------------------------------------------------------------------------------------------
        # Node with both in / out items
        # ----------------------------------------------------------------------------------------------------

        elif bl_idname == 'NodeEvaluateClosure':
            self._has_dyn_in  = True
            self._has_dyn_out = True
            self._has_items   = True
            self._items['INPUT']  = self._bnode.input_items
            self._items['OUTPUT'] = self._bnode.output_items

        assert not (self._use_interface and self._has_items), f"Stange Node [{self._bnode.name}] with interface and items."

        # ----------------------------------------------------------------------------------------------------
        # Set the sockets
        # ----------------------------------------------------------------------------------------------------

        self._link_ignore = []

        named_sockets = named_sockets if named_sockets is not None else {}

        # unnamed sockets in args

        if len(args):

            # ----- Look for a multi input socket

            targets = [socket for socket in self._bnode.inputs
                       if socket.enabled and socket.is_multi_input]
            items = self._items['INPUT']
            if len(targets) > 1:
                raise TypeError(f"Node {self._bnode.name!r}: positional values are ambiguous "
                                f"between {len(targets)} multi-input sockets")

            # ----- There is a multi input socket

            if targets:
                target = targets[0]
                self._link_ignore.append(target.name)
                for value in reversed(args):
                    self.set_input_socket_value(target, value)

            # ----- No multi input, must be dynamic items such as in Index Switch

            elif items is not None and 'name' not in {
                    param.identifier for param in items.bl_rna.functions['new'].parameters
                    if not param.is_output}:
                for value in args:
                    items.new()
                    socket = self._bnode.inputs[-2]
                    self._socket_created(socket, value=value)
                    self._link_ignore.append(socket.name)
                    self.set_input_socket_value(socket, value)

            # ----- No reason to accept *args

            else:
                raise TypeError(f"Node {self._bnode.name!r}: positional values require one active "
                                "multi-input socket or anonymous items")

        # Menus need to set the socket before the selector

        if bl_idname == 'GeometryNodeMenuSwitch':
            menu_value = None
            for socket_values, python_name in ((named_sockets, False), (sockets, True)):
                for name, value in socket_values.items():
                    if name.lower() in ('menu', 'id_menu'):
                        menu_value = value
                        continue
                    self.set_input_socket(name, value, python_name=python_name)

            if menu_value is not None:
                self.set_input_socket("Menu", menu_value)
                if self._default_menu == "":
                    self._default_menu = menu_value
        else:
            for socket_values, python_name in ((named_sockets, False), (sockets, True)):
                for name, value in socket_values.items():
                    # In specific case the socket must be ignored
                    # example : Alpha socket for Shader Combine Colore
                    if isinstance(name, str) and utils.snake_case(name) in constants.IGNORED_SOCKETS.get(self._bnode.bl_idname, ()):
                        continue

                    # CAUTION NOT SURE: None could be default for a geometry
                    if value is not None:
                        self.set_input_socket(name, value, python_name=python_name)

        # ----------------------------------------------------------------------------------------------------
        # Register the node
        # ----------------------------------------------------------------------------------------------------

        self._tree.register_node(self)
    
    # ====================================================================================================
    # Utilities
    # ====================================================================================================

    def __str__(self):
        sname = self._bnode.label if self._bnode.label != "" else self._bnode.name
        if self._bnode.bl_idname == 'GeometryNodeGroup':
            sname += f" [{self._bnode.node_tree.name}]"
        return f"<Node '{sname}'>"

    def __repr__(self):
        s = str(self)
        s += "\nInputs\n   - "
        s += "\n   - ".join([bsock.name for bsock in self._bnode.inputs])
        s += "\nOutputs\n   - "
        s += "\n   - ".join([bsock.name for bsock in self._bnode.outputs])
        s += "\n"

        return s
    
    def _lc(self, label=None, color=None):
        """ Set node label and color.

        This method returns self to be chained:

        Parameters
        ----------
        label : str, optional
            node label default=None.

        color : color, optional
            node color default=None.


        Returns
        -------
        self
        """
        self._label = label
        self._color = color
        return self

    @property
    def _node_width(self):
        return self._bnode.width

    @_node_width.setter
    def _node_width(self, value):
        self._bnode.width = value

    def _custom_property(self, name, value):
        """Create or update a Blender custom property and return this node."""
        self._bnode[name] = value
        return self

    def _set_arrange(self, horizontal=None, vertical=None):
        """Store arrangement hints; None leaves the corresponding axis unchanged.

        Placement is performed separately by the tree arrangement algorithm.
        """
        axes = (
            ('arrange_horizontal', horizontal,
             ('outer_left', 'left', 'mid', 'right', 'outer_right')),
            ('arrange_vertical', vertical,
             ('outer_top', 'top', 'mid', 'bottom', 'outer_bottom')),
        )
        for name, value, choices in axes:
            if value is not None and value not in choices:
                raise ValueError(f'{name}: invalid value {value!r}; expected one of {choices}.')
        for name, value, _ in axes:
            if value is not None:
                self._custom_property(name, value)
        return self

    # ====================================================================================================
    # Specific nodes
    # ====================================================================================================

    @property
    def _is_menu_switch(self):
        return self._bnode.bl_idname == 'GeometryNodeMenuSwitch'

    @property
    def _is_index_switch(self):
        return self._bnode.bl_idname == 'GeometryNodeIndexSwitch'
    
    @property
    def _menu_items(self):
        if self._is_menu_switch:
            return [item.name for item in self._bnode.enum_items]
        else:
            return None
    
    @property
    def _default_menu(self):
        if self._is_menu_switch:
            return self._bnode.inputs[0].default_value
        else:
            return None
    
    @_default_menu.setter
    def _default_menu(self, value):
        
        if (not self._is_menu_switch) or (len(self._bnode.inputs) == 1):
            return
        
        try:
            self._bnode.inputs[0].default_value = value
            return
        except:
            pass

        items = self._menu_items
        if len(items):
            self._bnode.inputs[0].default_value = items[0]

    # ====================================================================================================
    # Set the node parameters
    # ====================================================================================================

    # ----------------------------------------------------------------------------------------------------
    # Set one parameter
    # ----------------------------------------------------------------------------------------------------

    def data_type_from_value(self, value, param_name: str = 'data_type', on_error: str = 'DEFAULT'):
        """ Get the data_type from the value to plug on socket

        Parameters
        ----------
        value
            the value to set on the socket

        param_name : {'data_type', 'input_type'}
            param name

        on_error : {'HALT', 'NONE', 'DEFAULT'}
            what to do if not found


        Returns
        -------
        data_type
            a valid data type

        """
        return SocketType.get_data_type_for_node(value, self._bnode.bl_idname, param_name, on_error='DEFAULT')

    # ----------------------------------------------------------------------------------------------------
    # Set one parameter
    # ----------------------------------------------------------------------------------------------------

    def set_parameter(self, name: str, value, halt: bool = True):
        """ Set a node parameter

        Arguments
        name : str
            parameter name

        value : any
            parameter value

        halt : bool, optional
            raise an error if name is not a parameter default=True.


        Returns
        -------
        str
            parameter name if properly set, None otherwise

        """
        from ..constants import NODE_INFO

        node_info = NODE_INFO[self._bnode.bl_idname]
        params = node_info['params']

        param_name = name

        prop = self._bnode.bl_rna.properties.get(param_name)
        if prop is None:
            if halt:
                raise NodeError(
                    f"Node {self} doesn't have a parameter named '{name}'. "
                    f"Valid parameters are: {list(params.keys())}.")
            else:
                return None
            
        if value is None:
            return param_name
        
        # ---------------------------------------------------------------------------
        # Enum validation
        # ---------------------------------------------------------------------------

        # Alternate value
        alt_value = None

        if prop.type == 'ENUM':

            if param_name in ['data_type', 'input_type']:
                param_value = value
                alt_value = SocketType.convert_type_for_node(value, self._bnode.bl_idname, param_name, on_error='HALT' if halt else 'DEFAULT')

            # Font
            elif param_name == 'font' and isinstance(value, str):
                param_value = blender.get_font(value)

            else:
                param_value = value

            if prop.is_enum_flag:

                if isinstance(param_value, str):
                    param_value = set(param_value)

                values = set()
                for v in param_value:
                    lvalue = v.lower()

                    ok = False
                    for enum_item in prop.enum_items:
                        if lvalue in (enum_item.name.lower(), enum_item.identifier.lower()):
                            values.add(enum_item.identifier)
                            ok = True
                            break

                    if not ok:
                        raise NodeError(f"Value '{v}' is not valid for node parameter [{self._bnode.name}].{name}.\n"
                            f"Valid values are {[enum_item.name for enum_item in prop.enum_items]}.")
                    
                setattr(self._bnode, param_name, values)
                
            else:
                lvalue = param_value.lower()
            
                for enum_item in prop.enum_items:
                    if lvalue in (enum_item.name.lower(), enum_item.identifier.lower()):
                        setattr(self._bnode, param_name, enum_item.identifier)
                        return param_name
                    
                if alt_value is not None:
                    setattr(self._bnode, param_name, alt_value)
                    return param_name

                raise NodeError(f"Value '{param_value}' is not valid for node parameter [{self._bnode.name}].{name}.\n"
                    f"Valid values are {[enum_item.name for enum_item in prop.enum_items]},\n"
                    f"or {[enum_item.identifier for enum_item in prop.enum_items]},"
                    )

        # ---------------------------------------------------------------------------
        # Not enum
        # ---------------------------------------------------------------------------

        else:
            setattr(self._bnode, param_name, value)

        return param_name
    
    # ----------------------------------------------------------------------------------------------------
    # Set several parameters
    # ----------------------------------------------------------------------------------------------------

    def set_parameters(self, **parameters):

        for param_name, param_value in parameters.items():
            self.set_parameter(param_name, param_value, halt=True)

    # ====================================================================================================
    # Accessing the sockets by their name, index or identifier
    # ====================================================================================================

    # ----------------------------------------------------------------------------------------------------
    # By identifier
    # ----------------------------------------------------------------------------------------------------

    def socket_by_identifier(self,
        in_out      : IN_OUT, 
        identifier  : str, 
        halt        : bool = True,
        ) -> Socket:
        if in_out == 'INPUT':
            for bsock in self._bnode.inputs:
                if bsock.identifier == identifier:
                    return bsock

        elif in_out == 'OUTPUT':
            for bsock in self._bnode.outputs:
                if bsock.identifier == identifier:
                    return self._to_socket(bsock)

        if halt:
            raise NodeError(f"{in_out} socket with identifier '{identifier}' not found in node '{self._bnode.name}'")

        return None

    # ----------------------------------------------------------------------------------------------------
    # List of sockets
    # ----------------------------------------------------------------------------------------------------

    def get_sockets(self, 
            in_out       : IN_OUT, 
            include      : list = None,
            exclude      : list = [],
            enabled_only : bool = True,
            free_only    : bool = False,
            panel        : str = "") -> list[(str, Socket)]:
        """ Build a list of sockets.

        Parameters
        ----------
        in_out : {'INPUT', 'OUTPUT'}
            input or output sockets

        include : list, optional
            sockets to include default=None.

        exclude : list, optional
            sockets to exclude default=[].

        enabled_only
            (bool = True) : ignore disabled sockets

        free_only
            (bool = False) : ignore linked sockets


        Returns
        -------
        list of sockets
        """

        assert(in_out in ('INPUT', 'OUTPUT'))

        # ====================================================================================================
        # Get from tree interface
        # ====================================================================================================

        if self._use_interface:

            intf_in_out = self._interface_in_out[in_out]
            if intf_in_out is None:
                return []
            
            isocks = self._interface.get_sockets(
                intf_in_out, 
                include      = include,
                exclude      = exclude,
                enabled_only = enabled_only,
                parent       = panel,
            )

            sockets = []
            for isock in isocks:
                path = ItemPath(isock) - ItemPath(panel)
                if in_out == 'INPUT':
                    socket = self._bnode.inputs[isock.identifier]

                    if free_only and not utils.is_free(socket):
                        continue

                else:
                    socket = self._to_socket(self._bnode.outputs[isock.identifier])

                sockets.append((path.path, socket))
            
            return sockets

        # ====================================================================================================
        # No tree interface
        # ====================================================================================================

        sockets = []

        socks = self._inputs if in_out == 'INPUT' else self._outputs

        panel_path = ItemPath(panel).ranked_long_name

        for name, socket in socks:

            if in_out == 'INPUT' and free_only and not utils.is_free(socket):
                continue

            if panel_path != "" and not name.startswith(panel_path):
                continue

            names = (name, utils.snake_case(name))
            if include is not None:
                ok = False
                for iname in include:
                    if iname in names:
                        ok = True
                        break
                if not ok:
                    continue

            ok = True
            for iname in exclude:
                if iname in names:
                    ok = False
                    break
            if not ok:
                continue

            sockets.append((name, socket))

        return sockets
    
    # ----------------------------------------------------------------------------------------------------
    # Get a socket by its index
    # ----------------------------------------------------------------------------------------------------

    def socket_by_index(self, 
            in_out       : IN_OUT, 
            index        : int, 
            enabled_only : bool = True) -> Socket:
        """ Get a socket by its index

        Parameters
        ----------
        in_out : {'INPUT', 'OUTPUT'}
            input or output sockets

        index : int
            socket index

        enabled_only
            (bool = True) : ignore disabled sockets


        Raises
        ------
        - IndexError if index is incorrect

        Returns
        -------
        Socket
        """
        sockets = self.get_sockets(in_out, enabled_only=enabled_only)
        return sockets[index][1]
    
    # ----------------------------------------------------------------------------------------------------
    # Get a socket by its name
    # ----------------------------------------------------------------------------------------------------

    def socket_by_name(self, 
            in_out       : IN_OUT, 
            name         : str, 
            socket_type  : str, 
            enabled_only : bool = True, 
            free_only    : bool = False, 
            halt         : bool = True) -> Socket:
        """ Get a socket by its name

        Get a socket by its name. Valid names are:
        - The socket name possibly suffixed by its rank (e.g. `value_1` for second socket named Value)
        - The python version

        Parameters
        ----------
        in_out : {'INPUT', 'OUTPUT'}
            input or output sockets

        name : str
            socket name

        socket_type : str
            socket_type

        enabled_only : bool
            ignore disabled sockets default=True

        free_only : bool, optional
            ignore linked sockets default=False.

        halt : bool, optional
            raises an error if not found default=True.


        Raises
        ------
        - AttributeError if name not found

        Returns
        -------
        Socket
        """

        # ====================================================================================================
        # Get from tree interface
        # ====================================================================================================

        if self._use_interface:

            intf_in_out = self._interface_in_out[in_out]
            if intf_in_out is not None:

                # All the interface socket matching the provided name
                # First With type

                isocks = self._interface.get_socket_by_python_name(
                    intf_in_out, name, socket_type, parent=self._tree.get_panel(), return_all=True)
                
                #print("DEBUG NODE 0", name, socket_type, '-->', isocks)
                
                # Second without type
                if not len(isocks):
                    isocks = self._interface.get_socket_by_python_name(
                        intf_in_out, name, None, parent=self._tree.get_panel(), return_all=True)
                    
                #print("DEBUG NODE 1", name, '-->', isocks)
                
                # Look for the first one matching the conditions
                for isock in isocks:
                    socket = self.socket_by_identifier(in_out, isock.identifier)
                    bsocket = utils.get_bsocket(socket)

                    if enabled_only and not bsocket.enabled:
                        continue

                    if in_out == 'INPUT' and free_only and not utils.is_free(socket):
                        continue

                    return socket
                
            if halt:
                if intf_in_out is None:
                    valids = []
                else:
                    valids = [s.name for s in self._interface.get_sockets(intf_in_out)]

                raise NodeError(f"Node {self} doesn't own an {intf_in_out} socket named '{name}'.\nValids are {valids}")

            return None

        # ====================================================================================================
        # No tree interface
        # ====================================================================================================

        path = (name if isinstance(name, str) and name.startswith('ID_')
                else ItemPath(name).ranked_long_name)

        socks = self._inputs if in_out == 'INPUT' else self._outputs
        socket = socks.by_name(path)

        if socket is None:
            if halt:
                raise NodeError(f"Node {self} doesn't own an {in_out} socket named '{name}'. Valid names are {socks.names}")
            
        return socket


    # ----------------------------------------------------------------------------------------------------
    # Get a socket by something
    # ----------------------------------------------------------------------------------------------------

    def get_socket(self, 
            in_out       : IN_OUT, 
            name         : str | int | Socket, 
            socket_type  : str,
            enabled_only : bool = True, 
            free_only    : bool = False, 
            halt         : bool = True) -> Socket:
        """ Get a socket by a reference

        Parameters
        ----------
        in_out : {'INPUT', 'OUTPUT'}
            input or output sockets

        name : str | int | Socket
            socket index, name, identifier or the socket itself

        socket_type : str
            socket type

        enabled_only : bool
            ignore disabled sockets default=True

        free_only : bool, optional
            ignore linked sockets default=False.

        halt : bool, optional
            raises an error if not found default=True.


        Returns
        -------
        Socket if found
        """

        # The result is provided
        socket = utils.get_bsocket(name)
        if socket is not None:
            return socket
        
        # By its index
        if isinstance(name, int):
            return self.socket_by_index(in_out, name, enabled_only=enabled_only)
        
        # Prefer the unique UI name among enabled sockets.
        socket = self.socket_by_name(in_out, name, socket_type,
                                     enabled_only=enabled_only, free_only=free_only, halt=False)
        if socket is not None:
            return socket

        # Fall back to an explicit physical identifier.
        socket = self.socket_by_identifier(in_out, name, halt=False)
        if socket is not None:
            return socket
        
        # Report the available UI names when no match was found.
        return self.socket_by_name(in_out, name, socket_type, enabled_only=enabled_only, free_only=free_only, halt = halt)
    
    # ====================================================================================================
    # Get default_name
    # ====================================================================================================

    def get_socket_default_name(self, in_out: IN_OUT, value) -> str:
        """ Get the socket default name from a value

        Parameters
        ----------
        in_out : {'INPUT', 'OUTPUT'}
            for input or output socket

        value : Any
            the value to name

        """
        if SocketType(value).type == 'GEOMETRY':
            if in_out == 'OUTPUT' and self._bnode.bl_idname == "GeometryNodeForeachGeometryElementOutput":
                return "Geometry"
            
            return type(value).__name__

        return utils.get_default_name(value)

    # ====================================================================================================
    # Create a new socket from a socket 
    # ====================================================================================================

    def _create_item(self, in_out, socket_type, name, panel=""):
        """Create an item using the collection's RNA signature."""
        if self._bnode.bl_idname == 'GeometryNodeForeachGeometryElementOutput':
            if utils.snake_case(panel) == "main":
                items = self._bnode.main_items
            else:
                items = self._bnode.generation_items
        else:
            items = self._items[in_out]

        signature = tuple(param.identifier
                          for param in items.bl_rna.functions["new"].parameters
                          if not param.is_output)
        parameters = set(signature)
        if parameters not in (set(), {'name'}, {'name', 'socket_type'}, {'name', 'type'}):
            raise NodeError(
                f"Unsupported item creation signature new{signature} "
                f"in node [{self._bnode.bl_idname}].")

        values = {'name': name, 'socket_type': socket_type, 'type': socket_type}
        return items.new(**{param: values[param] for param in signature})

    def create_from_socket(self,
            in_out  : IN_OUT, 
            socket  : Socket,
            name    : str = None, 
            panel   : str="", **props) -> Socket:
        """ Create a new socket from a socket and link them

        Parameters
        ----------
        in_out : {'INPUT', 'OUPUT'}
            input or output socket

        socket : Socket | bpy.types.NodeSocket
            socket to create from

        panel : str, optional
            creation panel default="".

        props : dict
            additional properties


        Raises
        ------
        - NodeError if impossible to create the socket

        Returns
        -------
        Socket
            the created socket

        """

        # ---------------------------------------------------------------------------
        # Creation must be possible
        # ---------------------------------------------------------------------------

        assert in_out in ('INPUT', 'OUTPUT')

        if (in_out == 'INPUT' and not self._has_dyn_in) or (in_out == 'OUTPUT' and not self._has_dyn_out):
            raise NodeError(f"Impossible to create a {in_out} socket for node {self} (name '{name}').")
        
        bsocket = SocketType.get_bsocket(socket)
        if bsocket is None:
            raise NodeError(f"Invalid socket: {socket}.")
        
        if name is None:
            name = utils.get_default_name(socket)

        # ---------------------------------------------------------------------------
        # Tree interface
        # ---------------------------------------------------------------------------

        if self._use_interface:

            intf_in_out = self._interface_in_out[in_out]
            if intf_in_out is None:
                assert False, f"Shouldn't happen"

            isock = self._interface.create_socket(intf_in_out, name, socket_type=None, parent=self._tree.get_panel(panel), from_socket=bsocket, **props)
            if isock is None:
                raise NodeError(f"Impossible to create the {intf_in_out} socket named in Node {self}", name=name, **props)
            
            created = self.socket_by_identifier(in_out, isock.identifier)        
        
        # ---------------------------------------------------------------------------
        # Items
        # ---------------------------------------------------------------------------

        else:
            full_name = (ItemPath(panel) + name).long_name
            items_type = SocketType(bsocket).items_type

            self._create_item(in_out, items_type, full_name, panel=panel)

            sockets = self._bnode.inputs if in_out == 'INPUT' else self._bnode.outputs
            created = sockets[-2]

        # ---------------------------------------------------------------------------
        # Link and return
        # ---------------------------------------------------------------------------

        if bsocket.is_output:
            self._tree.link(bsocket, created)
        else:
            self._tree.link(created, bsocket)

        self._socket_created(created, value=socket)

        return created
    
    # ====================================================================================================
    # Create a new socket
    # ====================================================================================================

    def create_socket(self, 
            in_out      : IN_OUT, 
            socket_type : str | SocketType, 
            name        : str, 
            panel       : str="",
            **props) -> Socket:
        """ Create a new socket.

        Parameters
        ----------
        in_out : {'INPUT', 'OUPUT'}
            input or output socket

        socket_type : str | Socket
            type of socket to create

        panel : str, optional
            creation panel default="".

        props : dict
            additional properties


        Raises
        ------
        - NodeError if impossible to create the socket

        Returns
        -------
        Socket (output) or bpy.types.NodeSocket (input) : the created socket
        """

        # ---------------------------------------------------------------------------
        # Creation must be possible
        # ---------------------------------------------------------------------------

        assert in_out in ('INPUT', 'OUTPUT')
        if socket_type is None:
            assert self._bnode.bl_idname in constants.AUTO_INPUT_TYPE_NODES
            socket_type = SocketType.from_type(self._bnode.data_type)

        if (in_out == 'INPUT' and not self._has_dyn_in) or (in_out == 'OUTPUT' and not self._has_dyn_out):            
            raise NodeError(f"Impossible to create a {in_out} socket for node {self} (name '{name}').")
        
        # ---------------------------------------------------------------------------
        # Socket type and sub type
        # ---------------------------------------------------------------------------

        socket_type = SocketType.from_type(socket_type)
        creation_props = socket_type.set_props({**props})

        # ---------------------------------------------------------------------------
        # Tree interface
        # ---------------------------------------------------------------------------

        if self._use_interface:

            intf_in_out = self._interface_in_out[in_out]
            if intf_in_out is None:
                assert False, f"Shouldn't happen"

            isock = self._interface.create_socket(intf_in_out, name, socket_type, parent=self._tree.get_panel(panel), **creation_props)
            if isock is None:
                raise NodeError(f"Impossible to create the {intf_in_out} socket named in Node {self}", name=name, stype=str(socket_type), **creation_props)
            
            socket = self.socket_by_identifier(in_out, isock.identifier)

        # ---------------------------------------------------------------------------
        # Items
        # ---------------------------------------------------------------------------

        else:

            full_name = (ItemPath(panel) + name).long_name
            self._create_item(in_out, socket_type.items_type, full_name, panel=panel)

            io_socks = self._bnode.inputs if in_out == 'INPUT' else self._bnode.outputs
            socket = io_socks[-2]

            # Default on input socket for paired input nodes
            if in_out == 'OUTPUT' and self._is_paired_input:
                def_val = props.get('default', props.get('default_value', None))
                if def_val is not None:
                    try:
                        self._inputs.by_name(full_name).default_value = def_val
                    except Exception as e:
                        pass
                        #raise RuntimeError(f"Erreor setting default val <{def_val}>, Node {self}, {name=}, {full_name=}: {str(e)}")


        self._socket_created(socket, value=socket_type)

        return socket
    
    # ====================================================================================================
    # Set a value to an input socket
    # ====================================================================================================

    def set_input_socket_value(self, socket, value):
        """ Set a value to an input socket

        Parameters
        ----------
        socket : Socket
            the input socket

        value : Any
            the value to set


        Returns
        -------
        socket
        """

        if value is None or getattr(value, '_is_default', False):
            return socket

        # ---------------------------------------------------------------------------
        # We take default value from empty socket
        # ---------------------------------------------------------------------------

        if utils.is_empty_socket(value):
            value = value._bsocket

        # ---------------------------------------------------------------------------
        # If the value is a Node, we take its default output socket
        # ---------------------------------------------------------------------------

        if '_bnode' in dir(value):
            value = value._out

        # ---------------------------------------------------------------------------
        # If the value is a domain, we take its geometry
        # ---------------------------------------------------------------------------

        if '_geo' in dir(value):
            value = value._geo

        # ---------------------------------------------------------------------------
        # We directly have a socket
        # ---------------------------------------------------------------------------

        out_socket = utils.get_bsocket(value)
        if out_socket is not None:
            return self._tree.link(out_socket, socket)

        # ---------------------------------------------------------------------------
        # We need to create a node if:
        # - in_socket.hide_value is True
        # - the value is an array containing sockets : vector((0, a, 1))
        # ---------------------------------------------------------------------------

        socket_type = SocketType(socket)
        if socket.hide_value:
            self._tree.link(utils.to_socket(value)._bsocket, socket)
            return socket

        # ---------------------------------------------------------------------------
        # Setting according to the socket type
        # ---------------------------------------------------------------------------

        if socket_type.type in constants.ARRAY_TYPES:

            if not hasattr(socket, 'default_value'):
                raise NodeError(f"Impossible to set the input socket {self}.'{socket.name}' with the value: <{value}>.")

            if socket_type.type == 'RGBA':
                a = SysColor(value).rgba

            else:
                spec = constants.ARRAY_TYPES[socket_type.type]
                a = utils.value_to_array(value, spec['shape'])

            # There is a bsocket in the array
            if utils.has_bsocket(a):
                v = utils.get_socket_class(socket_type)(a)
                self._tree.link(v, socket)

            else:
                try:
                    socket.default_value = list(a)
                except Exception as e:
                    raise NodeError(f"Impossible to set input socket [{socket.node.name}].{socket.name} with value <{value}>. {str(e)}")

        elif socket_type.class_name in ['Boolean', 'Integer', 'Float', 'String']:
            try:
                socket.default_value = value
            except Exception as e:
                raise NodeError(f"Impossible to set input socket [{socket.node.name}].{socket.name} with value <{value}>. {str(e)}")

        elif socket.type in ['OBJECT', 'COLLECTION', 'IMAGE', 'MATERIAL']:

            bobj = blender.get_resource(socket.type, value)

            if bobj is not None:
                socket.default_value = bobj

        elif socket.type == 'FONT':
            socket.default_value = blender.get_font(value)

        elif socket.type == 'MENU':

            try:    
                socket.default_value = str(value)

            except TypeError as te:
                s = str(te)
                nfi = "not found in "
                p = s.find(nfi)
                valids = eval(s[p + len(nfi):])

                ok = False
                sval = str(value).lower()
                for itm in valids:
                    if itm.lower() == sval:
                        socket.default_value = itm
                        ok = True
                        break

                if not ok:
                    raise NodeError(f"Impossible to set menu [{socket.node.name}]{socket.name} with value <{value}>. {str(te)}")

            except Exception as e:
                raise NodeError(f"Impossible to set menu [{socket.node.name}]{socket.name} with value <{value}>. {str(e)}")
            

        else:
            raise TypeError(f"Impossible to set input socket [{socket.node.name}].{socket.name} with value <{value}>. Unsupported socket type '{socket.type}'.")
                

        return socket
    
    # ====================================================================================================
    # Set an input socket
    # ====================================================================================================

    def set_input_socket(self, 
            name    : str | int, 
            value   : Any, 
            create  : bool = True, 
            panel   : str="",
            python_name : bool = False,
            **props):
        """ Set a value to an input socket.

        If name is None (for instance when called by Socket.out()):
        - The first free input socket of the proper type is chosen
        - If not found, a socket is created when possible

        Parameters
        ----------
        name : Socket | str | int | None
            socket name of socket index

        value : Socket or any value
            value to set to the socket

        create : bool, optional
            create the value (only for node with dynamic input sockets) default=True.

        panel : str, optional
            creation panel default="".

        python_name : bool, optional
            Whether ``name`` comes from a Python keyword. Underscores are
            replaced by spaces only when a dynamic socket is created.

        props : dict
            additional properties (ignored)


        Raises
        ------
        - AttributeError or IndexError if not found

        Returns
        -------
        The input socket
        """
        # ====================================================================================================
        # Multi input socket set with a list of value
        # ====================================================================================================

        # Parameters can rename sockets after Sockets was initialized (Mesh
        # Boolean: Mesh 2 -> Mesh). Resolve the current socket for list values.
        multi_socket = (self._bnode.inputs[name] if isinstance(name, int) else
                        self._inputs.by_name(name)) if isinstance(value, list) else None
        if multi_socket is not None and multi_socket.is_multi_input:
            sockets = []
            # Reversed for join strings !
            for v in reversed(value):
                sockets.append(self.set_input_socket(
                    name, v, create=False, panel=panel, python_name=python_name))
            return sockets
        
        # ====================================================================================================
        # The socket is set, it can ignored in a further link_inputs
        # ====================================================================================================

        if value is not None:
            self._link_ignore.append(name)

        # ====================================================================================================
        # No value: nothing to do, otherwise let's read the socket type
        # ====================================================================================================

        # If Value is None, the type is Geometry
        # We don't exit at this stage because it could be a request to create an input socket

        value_socket_type = SocketType(value)

        # ----------------------------------------------------------------------------------------------------
        # Special naming
        # ----------------------------------------------------------------------------------------------------
        
        # Preserve direct indexing; string names are resolved by get_socket.

        found_socket = None
        if not self._has_dyn_in and name is not None:
            if isinstance(name, int):
                found_socket = self._bnode.inputs[name]

        # ----------------------------------------------------------------------------------------------------
        # Virtual socket : the input socket must exist (or auto data type)
        # ----------------------------------------------------------------------------------------------------

        if value_socket_type.is_virtual:

            auto = self._bnode.bl_idname in constants.AUTO_INPUT_TYPE_NODES
            halt = name is not None and not auto

            full_name = ItemPath.get_full_name(name, panel)

            # The socket must exist
            if found_socket is None:
                in_socket = self.get_socket('INPUT', full_name, value_socket_type, free_only=True, halt=halt)
            else:
                in_socket = found_socket

            # However, if auto data type we can create it
            if in_socket is None and auto:
                in_socket = self.create_socket('INPUT', None, name=name, panel=panel, **props)

            # Error
            if in_socket is None:
                raise NodeError(
                    "Impossible plug an new Input to a new Output socket.\n"
                    "You tried to create a new input socket named '{name}' in node {self}. "
                    "But you used the virtual socket Input which has not type. "
                    "It is impossible to identify the type of socket you want to create.\n"
                    f"Use Float(name='{name}') rather than Input('{name}') to create a Float socket for instance."
                    )

            # Create / link the output socket
            value.node.create_from_socket('OUTPUT', in_socket, name=value.name, panel=value.panel, **value.props)

            return in_socket

        # ===========================================================================
        # Name is None: value must be a socket
        # ===========================================================================

        if name is None:
            # Specific case: index switch doesn't need a name to create a new socket
            if self._bnode.bl_idname == 'GeometryNodeIndexSwitch':
                name = str(len(self._bnode.index_switch_items) + 1)

        if name is None:

            # ----- First free input socket

            for _, socket in self.get_sockets('INPUT', free_only=True, panel=panel):

                if socket.type == value_socket_type.type:
                    self._tree.link(value, socket)
                    return socket
                
            # ----- Not found : we should be able to create it

            if not (create and self._has_dyn_in):
                raise NodeError(f"Error when setting an input socket to node {self}: no free input socket found for socket {value} of type: {value_socket_type.type}.")
            
            name = self.get_socket_default_name('OUTPUT', value)

        # ===========================================================================
        # Name is not None
        # ===========================================================================

        # ---------------------------------------------------------------------------
        # Get the input socket by its name
        # ---------------------------------------------------------------------------

        create_socket = create and self._has_dyn_in
        if found_socket is None:
            full_name = ItemPath.get_full_name(name, panel)
            socket = self.get_socket('INPUT', full_name, value_socket_type, free_only=True, halt=not create_socket)
        else:
            socket = found_socket

        # ---------------------------------------------------------------------------
        # Create the dynamic socket
        # ---------------------------------------------------------------------------

        if socket is None:

            if python_name and isinstance(name, str):
                name = name.replace('_', ' ')

            if utils.get_bsocket(value) is not None and SocketType(value) == SocketType(utils.get_bsocket(value)):
                return self.create_from_socket('INPUT', value, name=name, panel=panel, **props)

            socket_type = SocketType(value)
            socket = self.create_socket('INPUT', socket_type, name=name, panel=panel, **props)

            # Menus
            if self._is_menu_switch:
                if self._default_menu == "":
                    self._default_menu = name


        # ===========================================================================
        # Set a value to the socket
        # ===========================================================================

        return self.set_input_socket_value(socket, value)


    # ====================================================================================================
    # Item access
    # ====================================================================================================

    def __getitem__(self, name):
        return self.get_socket('OUTPUT', name, None)
    
    def __setitem__(self, name, value):
        self.set_input_socket(name, value)

    # ====================================================================================================
    # Attribute
    # ====================================================================================================

    def __getattr__(self, name):

        if name in {"__dict__", "__weakref__"}:
            raise AttributeError(name)

        try:
            return self.get_socket('OUTPUT', name, None)
        except NodeError as ne:
            raise AttributeError(str(ne))

    def __setattr__(self, name, value):
        if name in self.__slots__ or name in dir(Node):
            super().__setattr__(name, value)
            return

        self.set_input_socket(name, value)

    # ====================================================================================================
    # Returns the first enabled output socket
    # ====================================================================================================

    @property
    def _out(self) -> Socket:
        """ Returns the first enabled output socket.

        Returns
        -------
        Socket
            first enabled output socket

        """
        for bsock in self._bnode.outputs:
            if bsock.enabled and bsock.is_icon_visible and bsock.type != 'CUSTOM':
                return self._to_socket(bsock)
        return None

    def _second_out(self, default) -> Socket:
        """Return the second available output, or default if there is none."""

        counter = 1
        if len(self._bnode.outputs) > 2:
            if ((self._bnode.outputs[0].type == 'GEOMETRY') and
                (self._bnode.outputs[1].type == 'BOOLEAN') and
                (self._bnode.outputs[1].name == 'Selection')
                ):
                counter += 1

        for bsock in self._bnode.outputs:
            if bsock.enabled and bsock.is_icon_visible and bsock.type != 'CUSTOM':
                if counter==0:
                    return self._to_socket(bsock)
                counter -= 1
        return default
    
    # ====================================================================================================
    # Update
    # ====================================================================================================

    def _get_interface_socket(self, node_socket: bpy.types.NodeSocket):
        if not node_socket.is_linked:
            return None
        
        input_node = node_socket.links[0].from_node
        if input_node.bl_idname != 'NodeGroupInput':
            return
        
        input_socket = node_socket.links[0].from_socket
        return TreeInterface(self._tree._btree).by_identifier(input_socket.identifier)

    # ====================================================================================================
    # Wrap a Blender socket
    # ====================================================================================================

    def _to_socket(self, socket):
        """Wrap a Blender socket with the dynamic geometry class when known.
        """
        bsocket = utils.get_bsocket(socket)

        geo_classes = self._geo_classes
        if self._is_paired_output and self._paired_input_node is not None:
            geo_classes = self._paired_input_node._geo_classes

        geo_class = geo_classes.get(bsocket.name) or self._geo_classes.get(bsocket.name)
        
        if geo_class is not None:
            return geo_class(bsocket)

        return utils.to_socket(bsocket)

    # ====================================================================================================
    # Socket creation call back
    # ====================================================================================================

    def _socket_created(self, socket, value=None):
        """ Socket creation call back
        """

        from .geometry import Geometry

        # Store created sockets
        
        bsocket = utils.get_bsocket(socket)
        inout = 'OUTPUT' if bsocket.is_output else 'INPUT'

        d = self._created_sockets.get(inout, {})
        d[bsocket.name] = socket
        self._created_sockets[inout] = d

        # Geometry class

        if inout == 'INPUT' and SocketType(value).is_geometry:
            if value is None or isinstance(value, SocketType):
                self._geo_classes[bsocket.name] = Geometry
            else:
                self._geo_classes[bsocket.name] = type(value)

    # ====================================================================================================
    # Output sockets to list
    # ====================================================================================================

    def _outputs_to_list(self, *names, data_type='Float', return_names=False):
        """Collect node outputs into a list.

        The selected outputs are stored in the order in which they appear on
        the node. When ``names`` is empty, all outputs matching ``data_type``
        are collected.

        ``` python
        separate = Node('Separate XYZ', vector=vector)

        # List containing X, Y and Z
        components = separate._outputs_to_list(data_type='Float')

        # List containing X and Z, plus their names
        components, names = separate._outputs_to_list(
            'X', 'Z',
            data_type='Float',
            return_names=True,
        )
        ```

        Parameters
        ----------
        names : str
            Optional names of the outputs to collect.

        data_type : str, default='Float'
            Type of the outputs to collect.

        return_names : bool, default=False
            Also return a String list containing the selected socket names.

        Returns
        -------
        Socket or tuple(Socket, String)
            List of output values, optionally followed by the list of their
            names.

        Raises
        ------
        NodeError
            If the node has no output matching both ``names`` and
            ``data_type``.
        """

        from ..common.sockettype import SocketType
        from .string import String

        socket_type = SocketType.from_type(data_type).type

        sock_values = []
        sock_names = []
        all_socks = []
        for bsock in self._bnode.outputs:

            all_socks.append(bsock.name)

            if bsock.type != socket_type:
                continue

            if len(names) and bsock.name not in names:
                continue

            sock_values.append(self._to_socket(bsock))
            sock_names.append(bsock.name)

        if not len(sock_values):
            raise NodeError(f"Impossible to build a list of '{socket_type}' from Node {self} outputs.\n" +
                            f"- names args : {names}\n" +
                            f"- sockets : {all_socks}")

        val_list = sock_values[0].List(*sock_values)
        if return_names:
            name_list = String.List(*sock_names)
            return val_list, name_list
        else:
            return val_list

    def _list_to_inputs(self, *names, socket_list=None):
        """Feed node inputs with successive items from a list socket.

        When ``names`` is empty, all inputs whose type matches the list item
        type are used. Otherwise, only the named inputs are used. Inputs keep
        their order on the node.

        Parameters
        ----------
        names : str
            Optional names of the inputs to feed.

        socket_list : Socket
            List whose successive items are connected to the selected inputs.

        Returns
        -------
        Node
            This node.
        """
        socket_type = SocketType(socket_list).type

        input_sockets = []
        all_socks = []
        for bsock in self._bnode.inputs:

            all_socks.append(bsock.name)

            if bsock.type != socket_type:
                continue

            if len(names) and bsock.name not in names:
                continue

            input_sockets.append(bsock)

        if not len(input_sockets):
            raise NodeError(f"Impossible to feed inputs of type '{socket_type}' on Node {self}.\n" +
                            f"- names args : {names}\n" +
                            f"- sockets : {all_socks}")

        for index, bsock in enumerate(input_sockets):
            self._tree.link(socket_list[index], bsock)

        return self

    # ====================================================================================================
    # Signature
    # ====================================================================================================

    # ----------------------------------------------------------------------------------------------------
    # Get the signature
    # ----------------------------------------------------------------------------------------------------

    def get_signature(self, 
            include      : list = None, 
            exclude      : list = [], 
            enabled_only : bool = False, 
            free_only    : bool = False,
            with_sockets : bool = False) -> Signature:
        """ Build the signature of the node.

        Parameters
        ----------
        include : list, optional
            sockets to include default=None.

        exclude : list, optional
            sockets to exclude default=[].

        enabled_only
            (bool = True) : ignore disabled sockets

        free_only : bool, default=False
            ignore linked sockets

        with_sockets : bool, optional
            include sockets default=False.


        Returns
        -------
        Signature
        """

        sigs = []
        for in_out in ('INPUT', 'OUTPUT'):

            node_sockets = self.get_sockets(
                in_out, 
                include         = include, 
                exclude         = exclude, 
                enabled_only    = enabled_only, 
                free_only       = free_only)

            sig = {}
            #for name, socket in node_sockets.items():
            for name, socket in node_sockets:

                bsocket = utils.get_bsocket(socket)

                sig[name] = {
                    'socket_type' : SocketType(bsocket),
                    'identifier'  : bsocket.identifier,
                }
                
                if with_sockets:
                    sig[name]['socket'] = socket

            sigs.append(sig)

        return Signature(*sigs)

    # ----------------------------------------------------------------------------------------------------
    # Set input signature
    # ----------------------------------------------------------------------------------------------------

    def set_signature(self, 
        in_out      : Literal['INPUT', 'OUTPUT', 'BOTH'],
        signature   : Signature,
        panel       : str = ""):
        """ Set the signature .

        Parameters
        ----------
        in_out : {'INPUT, 'OUTPUT', 'BOTH'}
            input or output sockets or both

        signature : Signature
            the signature to apply

        panel : str, optional
            the panel where to create the sockets default="".


        Returns
        -------
        dict of created sockets
        """

        signature = Signature(signature)

        sigs = {}
        if in_out == 'INPUT':
            sigs['INPUT'] = signature.sockets
        elif in_out == 'OUTPUT':
            sigs['OUTPUT'] = signature.sockets
        else:
            sigs['INPUT'] = signature.inputs
            sigs['OUTPUT'] = signature.outputs

        created = {}

        for io, sockets in sigs.items():
            
            created[io] = {}

            for spec in sockets: #.items():
                name = spec['name']
                socket = spec.get('socket')

                if socket is None:
                    stype = spec.get('bl_idname', spec.get('socket_type', 'VALUE'))
                    created[io][name] = self.create_socket(io, stype, name=name, panel=panel)
                else:
                    created[io][name] = self.create_from_socket(io, socket, name=name, panel=panel)

        return created
    
    # ====================================================================================================
    # Plug the node
    # ====================================================================================================

    def out(self, panel: str = ""):
        """ Plug the output sockets to the current tree output.

        Parameters
        ----------
        panel : str, default=""
            panel to create the output sockets into

        """
        self.link_outputs(None, to_panel=panel)

    # ====================================================================================================
    # Sockets as tuple
    # ====================================================================================================

    def as_tuple(self):
        """ Returns the output sockets as a tuple

        Used in nodes such a separate_xyz to get the 3 components in a tuple

        ``` python
        v = Vector()

        # Split without node label
        x, y, z = v.xyz

        # Split with label
        x, y, z = v.separate_xyz()._lc("Size").as_tuple()
        ```

        Returns
        -------
        tuple
            tuple of enabled sockets

        """
        return tuple([socket for _, socket in self.get_sockets('OUTPUT')])

    # ====================================================================================================
    # Link input from another node
    # ====================================================================================================

    def link_inputs(self,
        from_node   : Node = None,
        from_panel  : str = "",
        *,
        include     : list =  None,
        exclude     : list  = [],
        panel       : str = "",
        reuse       : bool = True,
        ):
        """ Link input sockets from another node

        If from_node is None, the current input node is taken.

        Sockets which has been set at initialization time and sockets already linked are ignored.

        If from node is able to create output sockets, they are created, otherwise only the sockets
        with matching names and types are linked.

        Parameters
        ----------
        from_node : Node, default=None
            node to get output sockets from

        from_panel : str, default=""
            the panel to use in from_node

        include : list, default=None
            sockets to include

        exclude : list, default=[]
            sockets to exclude

        panel : str, default=""
            panel to select input socket

        Returns
        -------
        self
        """

        # ---------------------------------------------------------------------------
        # The list of input sockets to link
        # ---------------------------------------------------------------------------

        if from_node is None:
            from_node = self._tree.get_input_node()
        elif from_node in ['GROUP', 'TREE']:
            from_node = self._tree.input_node

        in_sockets = self.get_sockets(
            'INPUT',
            include      = include,
            exclude      = exclude + self._link_ignore,
            enabled_only = True,
            free_only    = True,
            panel        = panel,
            )
        
        # ---------------------------------------------------------------------------
        # Create the links
        # ---------------------------------------------------------------------------
        
        for name, in_socket in in_sockets:

            path = ItemPath(from_panel) + name
            copy_interface_properties = False

            if reuse:
                out_socket = from_node.socket_by_name('OUTPUT', path, SocketType(in_socket).type, halt=False)
            else:
                out_socket = None

            if out_socket is None:
                if from_node._has_dyn_out:
                    out_socket = from_node.create_from_socket('OUTPUT', in_socket, name=path)

                    # Copy the properties when both nodes have interface
                    if self._use_interface and from_node._use_interface:
                        copy_interface_properties = True

            if out_socket is not None:
                self._tree.link(out_socket, in_socket)
                # Menu items are inferred from the link; their defaults cannot
                # be assigned until the new interface socket is connected.
                if copy_interface_properties:
                    self._interface.copy_properties(
                        from_node._interface.by_identifier(out_socket._bsocket.identifier),
                        self._interface.by_identifier(in_socket.identifier)
                    )

        return self
    
    # ====================================================================================================
    # Link panel from another node
    # ====================================================================================================
    
    def link_panel(self, panel: str, from_node : Node = None):
        """ Link panel input sockets from another node

        If from_node is None, the current input node is taken.

        see `link_inputs``

        Call:

        ```python
            return self.link_inputs(from_node=from_node, from_panel=panel, panel=panel)
        ```

        Parameters
        ----------
        panel : str
            the panel to use in from_node and to select input sockets

        from_node : Node, default=None
            node to get output sockets from

        Returns
        -------
        self
        """
        if isinstance(panel, str):
            return self.link_inputs(from_node=from_node, from_panel=panel, panel=panel)
        
        for s in panel:
            self.link_panel(s, from_node=from_node)
        
        return self

    
    # ====================================================================================================
    # Link input from another node
    # ====================================================================================================

    def link_outputs(self,
        to_node     : Node = None,
        to_panel    : str = "",
        *,
        include     : list =  None,
        exclude     : list  = [],
        panel       : str = "",
        ):
        """ Link output socket to another node

        if to_node is None, the current output node is taken.

        If from node is able to create output sockets, they are created, otherwise only the sockets
        with matchin names and types are linked.

        Parameters
        ----------
        to_node : Node, default=None
            node to plug into

        to_panel : str, default=""
            the panel to use in to_node

        include : list, default=None
            sockets to include

        exclude : list, default=[]]
            sockets to exclude

        panel : str, default=""
            panel to select input socket in

        """

        # ---------------------------------------------------------------------------
        # The list of output sockets to link
        # ---------------------------------------------------------------------------

        if to_node is None:
            to_node = self._tree.get_output_node()

        out_sockets = self.get_sockets(
            'OUTPUT',
            include      = include,
            exclude      = exclude,
            enabled_only = True,
            panel        = panel,
            )
        
        # ---------------------------------------------------------------------------
        # Create the links
        # ---------------------------------------------------------------------------
        
        links = []
        
        for name, out_socket in out_sockets:

            path = (ItemPath(to_panel) + name).path

            in_socket = to_node.socket_by_name('INPUT', path, SocketType(out_socket).type, halt=False)

            if in_socket is None:
                if to_node._has_dyn_in:
                    in_socket = to_node.create_from_socket('INPUT', out_socket, name=path)

            if in_socket is not None:
                self._tree.link(out_socket, in_socket)
                links.append((out_socket, in_socket))

        return links
    
    # ====================================================================================================
    # Duplicate
    # ====================================================================================================

    def duplicate_node(self, links=True):

        bl_idname = self._bnode.bl_idname

        if isinstance(self, Group):
            new_node = Group(self._bnode.node_tree.name)
        else:
            new_node = Node(bl_idname)
        
        node_info = constants.NODE_INFO[bl_idname]
        for name in node_info['params']:
            setattr(new_node._bnode, name, getattr(self._bnode, name))

        assert len(self._bnode.inputs) == len(new_node._bnode.inputs), "Shouldn't happen !"

        for sock_from, sock_to  in zip(self._bnode.inputs, new_node._bnode.inputs):
            try:
                sock_to.default_value = sock_from.default_value
            except Exception:
                pass

            for link in sock_from.links:
                self._tree._btree.links.new(link.from_socket, sock_to)

        return new_node

    
    # ====================================================================================================
    # Method call
    # ====================================================================================================

    def method_call(self, *args, ret_class = None, **kwargs):
        """ Link the input sockets with method arguments

        Parameters
        ----------
        args : tuple
            values of the first sockets (but self_ if not None)

        ret_class : type
            output class

        kwargs : dict
            named sockets


        Returns
        -------
        Socket
            node._out

        """

        # ------------------------------------------------------------
        # Get the valid input sockets
        # ------------------------------------------------------------

        sockets = self.get_sockets('INPUT', enabled_only = False, free_only = False)
        
        # For error message
        sig = self.get_signature()
        ssocks = []
        for index, d in enumerate(sig.inputs):
            s = f"{utils.snake_case(d['name']):15s} : {SocketType.from_type(d['socket_type']).class_name}"
            if index < len(args):
                s += " (arg)"
            ssocks.append(s)
        valids = "\n- " + "\n- ".join(ssocks)

        # The number of arguments must not exceed the number of valid sockets
        n = len(args) + len(kwargs)
        if n > len(sockets):
            raise NodeError(
                f"Error when calling {self}: too many arguments.\n"
                f"The node has only {len(sockets)} input sockets but {n} arguments are provided.\n"
                f"Valid sockets are: {valids}\n")
        
        # ------------------------------------------------------------
        # Sockets set by arguments
        # ------------------------------------------------------------

        n = len(args)        
        arg_sockets = list(sockets[:n])
        remain      = list(sockets[n:])

        dones = []

        for (name, socket), arg in zip(arg_sockets, args):

            dones.append(f"{socket.name} <- <{arg}> (arg)")
            
            try:
                self.set_input_socket_value(socket, arg)
            
            except Exception as e:

                sdones = "\n - " + "\n - ".join(dones)

                raise NodeError(
                    f"Error when calling '{self}': impossible to set the socket '{socket.name}' with value <{arg}>.\n"
                    f"Valid sockets are: {valids}\n"
                    f"Sockets successfully set:{sdones}")

        # ------------------------------------------------------------
        # Sockets set by key word arguments
        # ------------------------------------------------------------

        for name, value in kwargs.items():
            self.set_input_socket(name, value)

        # ------------------------------------------------------------
        # Done
        # ------------------------------------------------------------

        if ret_class is None:
            return self._out
        else:
            return ret_class(self._out)

    # ====================================================================================================
    # Color and label
    # ====================================================================================================

    @property
    def _color(self):
        if self._bnode.use_custom_color:
            return SysColor(self._bnode.color)
        else:
            return SysColor(None)

    @_color.setter
    def _color(self, value):

        color = Tree._get_color(value)

        if color.is_none:
            self._bnode.use_custom_color = False
        else:
            self._bnode.use_custom_color = True
            self._bnode.color = color.bcolor

    @property
    def _label(self):
        return self._bnode.label

    @_label.setter
    def _label(self, value):
        if value is None:
            return
        self._bnode.label = value

    # ====================================================================================================
    # Pin gizmo
    # The first input socket
    # ====================================================================================================

    @property
    def pin_gizmo(self):
        return self._bnode.inputs[0].pin_gizmo

    @pin_gizmo.setter
    def pin_gizmo(self, value):
        self._bnode.inputs[0].pin_gizmo = value

    # ====================================================================================================
    # Context management
    # ====================================================================================================

    # ----------------------------------------------------------------------------------------------------
    # Push for capturing socket.out() and possibly zone input creation
    # ----------------------------------------------------------------------------------------------------

    def _push(self):

        # Becomes the output node
        self._tree._output_stack.append(self)

        # Becomes input node is possible
        if self._has_dyn_out:
            self._tree._input_stack.append(self)

    # ----------------------------------------------------------------------------------------------------
    # Pop capturing sockets in/out
    # ----------------------------------------------------------------------------------------------------

    def _pop(self, error: bool = False):

        assert self._tree._output_stack.pop() == self

        # Was input node
        if self._has_dyn_out:
            assert self._tree._input_stack.pop() == self

    # ----------------------------------------------------------------------------------------------------
    # Context management
    # ----------------------------------------------------------------------------------------------------

    def __enter__(self):
        self._push()
        return self

    def __exit__(self, type, exc_value, traceback):

        ok = exc_value is None or isinstance(exc_value, Break)

        self._pop(not ok)

    # ====================================================================================================
    # Class test    
    # ====================================================================================================

    @classmethod
    def _class_test(cls):

        from geonodes import GeoNodes, Node, Group, Closure, Layout, Bundle, Mesh, Vector, Boolean, Float
        
        group_name = "Group Demo"

        # ---------------------------------------------------------------------------
        # Group
        # ---------------------------------------------------------------------------
        
        with GeoNodes(group_name, is_group=True):
            
            # Link with two input values both named "Value"
            # Panel: Math
            node0 = Node('Math')
            node0._bnode.label = "A: From 'Add'"
            node0.link_inputs(None, "Add")
            
            # Link another Add node
            node1 = Node('Math')
            node1._bnode.label = "B: From A & 'Add'"
            node1.link_inputs(node0)            
            node1.link_inputs(None, "Add")
            node1.link_outputs(None, "Add")
            
            # A new math with "Value", "Multiplier", "Addend"
            node = Node('Math', operation='MULTIPLY_ADD')
            node._bnode.label = "C: panel 'Mul Add"
            node.link_inputs(None, "Mul Add", )
            node.link_inputs(None, "Mul Add")
            node.link_outputs(None, "Mul Add")

        # ---------------------------------------------------------------------------
        # Modifier
        # ---------------------------------------------------------------------------

        with GeoNodes("Node Class Test") as tree:
            
            with Layout("In/Out linked to Group", color=(.3, .1, .1)):
                node = Node('Raycast')
                node.link_inputs(None)            
                node.link_outputs(None)
                
            with Layout("In/Out linked to panel named \"Second\"", color=(.1, .4, .1)):                
                node = Node('Raycast')
                node.link_inputs(None, "Second")            
                node.link_outputs(None, "Second")
                
            with Layout("Filtering inputs and outputs sockets", color=(.1, .1, .4)):
                node = Node('Raycast')
                node.link_inputs(None, "Filtered", exclude=["Source Position", "Ray Direction"])
                node.link_outputs(None, "Filtered", include=["Hit Position"])
                
            with Layout("Node embedded in a closure", color=(.4, .1, .4)):
                with Closure() as cl:
                    node = Node('Raycast')
                    node.link_inputs(None, "Raycast", exclude=["Interpolation", ])
                    node.link_outputs(None, "Raycast", include=["Is Hit", "Hit Position"])
                    
                cl.out()
                    
            with Layout("Node feeding a Bundle", color=(.1, .4, .4)):
                with Bundle() as b:
                    node = Node('Raycast')
                    node.out()
                    
                b.out()
                
            with Layout("Create Separate Bundle from a Node", color=(.1, .4, .4)):
                b = Bundle(name="Bundle")
                with b.separate():
                    node = Node('Raycast')
                    node.link_inputs(None, exclude=["Interpolation"])
                    
            with Layout("Linking a Node Group"):
                g = Group(group_name)
                g.link_inputs(None, "Group 'Add'", panel="Add")
                g.link_outputs(None, "Group 'Mul Add'", panel="Mul Add")
                g.link_outputs(None, "Group 'Add New'", panel="Add")
                
                with Layout("To a Closure"):
                    with Closure() as cl:
                        g = Group(group_name)
                        g.link_inputs(None)
                        g.link_outputs(None)
                        
                cl.out()

            with Layout("Built in Group"):
                g = Group("Curve to Tube")
                g.link_inputs(None, "Tube")
                g.link_outputs(None, "Tube")

        # ---------------------------------------------------------------------------
        # Advanced
        # ---------------------------------------------------------------------------

        class Test(Mesh):
            pass

        with GeoNodes("Advanced Translation") as tree:
            mesh = Mesh()
            t = Vector(0, "Translation")
            s = Float(1., "Scale")
            mesh.offset = t*s
            mesh.out()

        tree.add_method(Test, self_attr="self", ret_class=Test)

        with GeoNodes("New Cube") as tree:
            Mesh.Cube(size=Float(1., "Size")).out()

        tree.add_method(Test, self_attr=None, ret_class=Test)

        with GeoNodes("Group Advanced Demo"):

            test = Test.new_cube(1.)
            test = test.advanced_translation((1, 1, 1))

            test.out()

# ====================================================================================================
# Group
# ====================================================================================================

class Group(Node):

    def __init__(self, group_name: str, named_sockets: dict = {}, **sockets):
        """ Node Group

        > Node <&Node Group>

        Create a node 'Group' with the tree provided with 'group_name' argument.

        The sockets can be initialized either using the sockets dictionary or using they snake_case name
        as kwargs arguments.

        ``` python
        # Create a utility group
        with GeoNodes("Add two values", is_group=True):

            a = Float(0, "a")
            b = Float(0, "b")

            (a + b).out("Sum")

        # A node calling the utility group
        with GeoNodes("Call a group"):

            Geometry().out()

            c = Group("Add two values", {'a': Float(10, 'a'), 'b': Float(10, 'b')}).sum
            node = Group("Add two values")

            node.a = 100
            node.b = 200

            c.out("c")
            node._out.out("d")
        ```

        Parameters
        ----------
        group_name : str
            name of the group to use

        named_sockets : dict
            sockets initialization values

        **sockets : dict, default={}
            sockets  initialization with their snake_case name

        Returns
        -------
        Node Group
        """

        tree = Tree.current_tree()

        # ----------------------------------------------------------------------------------------------------
        # Get the node group by its name
        # ----------------------------------------------------------------------------------------------------

        spec = utils.get_available_groups(tree._btree.bl_idname).get(group_name, {})
        node_tree = blender.load_node_group(spec)
        if node_tree is None:
            raise NodeError(f"Impossible to find the group named '{group_name}'")
        
        # ----------------------------------------------------------------------------------------------------
        # Super init
        # ----------------------------------------------------------------------------------------------------

        super().__init__('Group', named_sockets=named_sockets, node_tree=node_tree, **sockets)

    # ----------------------------------------------------------------------------------------------------
    # Prefixed instantiation
    # ----------------------------------------------------------------------------------------------------

    @classmethod
    def Prefix(cls, prefix, group_name, named_sockets={}, **sockets):
        """ Call a Group with a prefixed named.

        > Node <&Node Group>

        Using a prefix for groups of the same type can be usefull in big projects with
        a lot of groups.

        ``` python
        # Prefix used to identifiy utility groups
        UTIL = "UTIL"

        # Create a group utility
        with GeoNodes("Add two values", prefix=UTIL, is_group=True):

            a = Float(0, "a")
            b = Float(0, "b")

            (a + b).out("Sum")

        with GeoNodes("Call a group"):

            Geometry().out()

            # Call the the prefixed utility
            c = Group.Prefix(UTIL, "Add two values", {'a': Float(10, 'a'), 'b': Float(10, 'b')}).sum

            # Call the the prefixed utility
            node = Group.Prefix(UTIL, "Add two values")

            node.a = 100
            node.b = 200

            c.out("c")
            node._out.out("d")
        ```

        Parameters
        ----------
        prefix : str
            prefix

        group_name : str
            name of the group to use

        sockets : dict
            sockets initialization values

        **sockets : dict, default={}
            sockets  initialization with their snake_case name

        Returns
        -------
        Node Group
        """
        return cls(f"{str(prefix)} {group_name}", named_sockets=named_sockets, **sockets)
    
    # ====================================================================================================
    # Add a group as a class method
    # ====================================================================================================

    @staticmethod
    def add_method(
        group_name      : str, 
        target_class    : type, 
        *,
        func_name       : str = None,
        self_attr       : str = None,
        ret_class       : type = None, 
        prefix          : str = "",
        **fixed):
        """ Add a method calling the Group.

        The argument self_attr is the attribute to use to plug the node socket used as self:
        - None : the method is implemented as static method
        - "" : self is used directly
        - other = getattr(self, self_name) is plugged

        Parameters
        ----------
        group_name : str
            name of the Group

        target_class : type
            class to add the method to

        func_name : str, optional
            name of the method to create (snae case version of group name if None) default=None.

        self_attr : str, optional
            self name attribute name default=None.

        ret_class : type, optional
            class to use to transtype the output socket default=None.

        prefix : str, optional
            group prefix default="".

        self_attr : Any, optional
            which attr default=None.

        fixed : dict
            fixed values for sockets        

        """

        # ---------------------------------------------------------------------------
        # Get the node tree
        # ---------------------------------------------------------------------------

        if isinstance(group_name, bpy.types.NodeTree):
            btree = group_name
            group_name = btree.name
            full_name = btree.name

        else:
            pref = str(prefix)
            if pref != "":
                pref = pref + " "
            full_name = pref + group_name
            btree = bpy.data.node_groups.get(full_name)
            if btree is None:
                raise NodeError(f"Impossible to find the Group named '{full_name}'")

        # ---------------------------------------------------------------------------
        # The 3 possible calls
        # ---------------------------------------------------------------------------

        def self_method(self_, *args, **kwargs):
            node = Group(btree.name)
            return node.method_call(self_, *args, ret_class=ret_class, **kwargs, **fixed)
        
        def attr_method(self_, *args, **kwargs):
            node = Group(btree.name)
            return node.method_call(getattr(self_, self_attr), *args, ret_class=ret_class, **kwargs, **fixed)
        
        def static(*args, **kwargs):
            node = Group(btree.name)
            return node.method_call(*args, ret_class=ret_class, **kwargs, **fixed)
        
        # ---------------------------------------------------------------------------
        # Add the method to the class
        # ---------------------------------------------------------------------------
        
        if func_name is None:
            func_name = utils.snake_case(group_name)

        if func_name in dir(target_class):
            #raise NodeError(f"Impossible to add Node method '{func_name}'. This function already exists in class {target_class}.")
            print(f"CAUTION: the method '{func_name}' (implementing group '{full_name}') already exists in class {target_class}.")

        if self_attr is None:            
            setattr(target_class, func_name, staticmethod(static))

        elif self_attr.lower() in ["", "self"]:
            setattr(target_class, func_name, self_method)

        else:
            setattr(target_class, func_name, attr_method)


# ====================================================================================================
# G to expose groups as functions
# ====================================================================================================

class G:

    def __init__(self, prefix: str = ""):
        """ Group functional call

        This class is provided to expose ***Group*** nodes as functions with keyword arguments.
        When a Group named "Do Something" is created, it can be called with two syntaxes:
        - Using `Group` node: `node = Group("Do Something", ...)`
        - Using `G` function with the snake case name : `node = G().do_someting(...)`

        This facility can be particularilty usedful for projects with a lot of groups. The groups
        can be grouped by prefixes. The prefixes are hidden in the code.


        ``` python

        from geonodes import GeoNodes, Geometry, Float, Mesh, G

        with GeoNodes("Do Something", is_group=True, prefix="Utils"):
            
            g = Geometry()
            a = Float(3.14, "Pi")
            b = Float(6.28, "Tau")
            g += Mesh.Cube()
            
            g = Mesh(g)
            g.points.Pi = a + b
            
            g.out()

            a.out("Pi")
            
        with GeoNodes("Do Something Else", is_group=True, prefix="Utils"):
            
            g = Geometry()
            a = Float(3.14, "Pi")
            b = Float(6.28, "Tau")
            g += Mesh.Cube()
            
            g = Mesh(g)
            g.points.Pi = a + b
            
            g.out()
            
        with GeoNodes("Calling Groups"):
        
            utils = G("Utils")
            
            g = utils.do_something(Geometry(), pi=6.28)
            g = utils.do_something_else(g, g.pi, tau=7)
            g.out()   
        ```

        Parameters
        ----------
        prefix
            prefix to use when searching a tree

        """
        if prefix is None:
            self.prefix = ""
        else:
            self.prefix = str(prefix)
            if len(self.prefix):
                self.prefix += " "
        self.functions = {}

    # ====================================================================================================
    # Str returns a string to be compatible with prefix argument in Tree initialization

    def __str__(self):
        if self.prefix == "":
            return ""
        else:
            return self.prefix[:-1]

    # ====================================================================================================
    # Build a function from a node
    # ====================================================================================================

    @staticmethod
    def _call_group(group_name, *args, **kwargs):
        """Shared group invocation for G and decorated Python builders."""
        node = Group(group_name)
        return node.method_call(*args, **kwargs)

    def build_function(self, btree):
        """ Dynamically create a function to call the tree as Group

        The name of the function is the snake case version of the tree name.

        Parameters
        ----------
        btree : Blender GeometryNodeTree | ShaderNodeTree
            the tree

        Returns
        -------
        None
        """

        func_name = utils.snake_case(btree.name)
        if func_name in self.functions:
            return self.functions[func_name]['f']
        
        # ---------------------------------------------------------------------------
        # Calling the node
        # ---------------------------------------------------------------------------
        
        def f(*args, **kwargs):
            return self._call_group(btree.name, *args, **kwargs)
        
        # ---------------------------------------------------------------------------
        # Adding the function
        # ---------------------------------------------------------------------------
        
        self.functions[func_name] = {'f': f, 'source': ""}

        return f
    
    # ====================================================================================================
    # Source code
    # ====================================================================================================

    def error(self, f, exception=None):
        """ Raise an error when function call fails.

        Raises
        ------
        - NodeError

        Parameters
        ----------
        f : function
            the function in error

        exception : Exception
            the exception that was raised

        """

        spec = self.functions.get(f.__name__)
        if spec is None:
            source = f"No source code found for function: {f.__name__}. Existing functions are {list(self.functions.keys())}."
        else:
            source = spec['source']

        se = "No exception " if exception is None else str(exception)

        raise NodeError(f"Error when calling function '{f.__name__}' of group {self}.\n\n"
                        f"Signature is:\n\n{source}\n",
                        error_message = se)

    # ====================================================================================================
    # Get a tree by its name
    # ====================================================================================================

    @classmethod
    def get_tree(cls, name, tree_type = 'GeometryNodeTree'):

        for ng in bpy.data.node_groups:
            if ng.bl_idname != tree_type:
                continue
            if ng.name == name:
                return ng

        return None

    # ====================================================================================================
    # Get a tree by its snake case name
    # ====================================================================================================

    def __getattr__(self, name):

        if name in {"__dict__", "__weakref__"}:
            raise AttributeError(name)

        tree_type = Tree.current_tree()._btree.bl_idname
        groups = utils.get_available_groups(tree_type)

        target = utils.snake_case(self.prefix + name)
        group_name = utils.find_snake_case_name(target, list(groups.keys()))
        if group_name is None:
            raise AttributeError(f"Group '{self.prefix + name}' not found")
        
        group = blender.load_node_group(groups[group_name])

        return self.build_function(group)
    

    @staticmethod
    def _class_test():

        from geonodes import GeoNodes, Geometry, Float, Mesh, G

        with GeoNodes("Do Something", is_group=True, prefix="Utils"):
            
            g = Geometry()
            a = Float(3.14, "Pi")
            b = Float(6.28, "Tau")
            g += Mesh.Cube()
            
            g = Mesh(g)
            g.points.Pi = a + b
            
            g.out()

            a.out("Pi")
            
        with GeoNodes("Do Something Else", is_group=True, prefix="Utils"):
            
            g = Geometry()
            a = Float(3.14, "Pi")
            b = Float(6.28, "Tau")
            g += Mesh.Cube()
            
            g = Mesh(g)
            g.points.Pi = a + b
            
            g.out()
            
        with GeoNodes("Calling Groups"):
        
            utils = G("Utils")
            
            g = utils.do_something(Geometry(), pi=6.28)
            g = utils.do_something_else(g, g.pi, tau=7)
            g.out()  


# ====================================================================================================
# ====================================================================================================
# Specific nodes
# ====================================================================================================
# ====================================================================================================

# ====================================================================================================
# Color Ramp
# ====================================================================================================

class ColorRamp(Node):
    def __init__(self, fac=None, stops=None, interpolation='LINEAR'):
        """ Node <&Node Color Ramp>

        Exposes utilities to manage the color ramp

        ``` python
        ramp1 = Float(.5).color_ramp(stops=[.1, .9])
        ramp2 = ColorRamp(.5, stops=[(.1, (1, 0, 0)), (.5, 1), (.9, (0, 0, 1))])
        ```

        Parameters
        ----------
        fac : Float, optional

        stops : list[tuple[float, tuple]]
            stops made of (float, color as tuple of floats)

        interpolation : {'EASE', 'CARDINAL', 'LINEAR', 'B_SPLINE', 'CONSTANT'}

        """
        super().__init__('Color Ramp', named_sockets={'Fac': fac})
        self.color_ramp.interpolation = interpolation
        if stops is not None:
            self.set_stops(*stops)

    @property
    def color_ramp(self):
        """ Returns the node color_ramp structure

        Returns
        -------
        bpy.types.ColorRamp
        """
        return self._bnode.color_ramp

    @property
    def interpolation(self):
        """ Node color_ramp interpolation

        Returns
        -------
        str
        """
        return self.color_ramp.interpolation

    @interpolation.setter
    def interpolation(self, interpolation):
        utils.check_enum_arg(arg_name='interpolation', arg_value=interpolation, meth_name='interpolation',
            valids=('EASE', 'CARDINAL', 'LINEAR', 'B_SPLINE', 'CONSTANT'))
        self.color_ramp.interpolation = interpolation

    @property
    def stops(self):
        """ Get the list of stops

        Returns
        -------
        list of tuples : (float, color)
        """
        return utils.color_ramp_get_stops(self._bnode, as_str=False)

    @stops.setter
    def stops(self, stops):
        """ Set the color ramp stops

        Parameters
        ----------
        stops
            list of tuple (position, color)

        """
        if stops is not None:
            self.set_stops(*stops)

    def set_stops(self, *stops):
        if len(stops) == 0:
            return

        elements = self.color_ramp.elements
        for i, stop in enumerate(stops):

            position : float
            color    : tuple = None
            if isinstance(stop, (tuple, list)):
                if len(stop) == 2:
                    position = stop[0]
                    color    = stop[1]
                else:
                    raise NodeError(f"ColorRamp set_stops error: stops must be tuple(position, color) or single position, not {stop}")

            else:
                position = stop

            if color is not None:
                if hasattr(color, '__len__'):
                    if len(color) == 3:
                        color = color + (1,)
                else:
                    color = tuple(np.resize(color, 3)) + (1,)

            if i < len(elements):
                elements[i].position = position
            else:
                elements.new(position)

            if color is not None:
                elements[i].color = color

        for i in range(len(stops), len(elements)):
            elements.remove(elements[-1])

# ====================================================================================================
# Node Curves
# ====================================================================================================

class NodeCurves(Node):

    # =============================================================================================================================
    # Set / Get the curves

    # -----------------------------------------------------------------------------------------------------------------------------
    # curve 0 (for Float Curve)

    def get_curve(self):
        """ Get the Float Curve as a list of tuples

        Each tuple is a triplet
        x : float
            x position

        y : float
            y position

        handle_type : str
            handle type in ('AUTO', 'AUTO_CLAMPED', 'VECTOR')


        Returns
        -------
        list of 3-tuples : float, float, str in ('AUTO', 'AUTO_CLAMPED', 'VECTOR')
        """
        return self.get_curves()[0]

    def set_curve(self, curve):
        """ Set the Float Curve as a list of tuples

        !!! note
        > handle_type is optional, its default value is 'AUTO'. Valid values are ('AUTO', 'AUTO_CLAMPED', 'VECTOR')

        Parameters
        ----------
        curves
            list of 3-tuples (x, y, handle_type in ('AUTO', 'AUTO_CLAMPED', 'VECTOR'))


        Returns
        -------
        self
        """
        self.set_curves([curve])
        return self

    # -----------------------------------------------------------------------------------------------------------------------------
    # All curves (for Color Curves and Vector Curves)

    def get_curves(self):
        """ Get the curves as a list of list of tuples

        Each tuple is a triplet
        x : float
            x position

        y : float
            y position

        handle_type : str
            handle type in ('AUTO', 'AUTO_CLAMPED', 'VECTOR')


        Returns
        -------
        list of lists of triplets
        """
        return utils.curves_to_list(self._bnode.mapping.curves)

    def set_curves(self, curves):
        """ Set the curves points position

        !!! note
            handle_type is optional, its default value is 'AUTO'. Valid values are ('AUTO', 'AUTO_CLAMPED', 'VECTOR')

        Parameters
        ----------
        curves
            list of 3-tuples (x, y, handle_type) or list of such lists


        Returns
        -------
        self
        """
        if curves is not None:
            utils.list_to_curves(curves, self._bnode.mapping.curves)
        return self
    
