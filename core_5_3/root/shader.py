# ==================================================================================================
# geonodes
# Module: geonodes.core_5_3.root.shader
# Description: Shared surface/volume shader roots and output helpers.
# Blender: 5.3.x
# Updated: 2026-11-25
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 Alain Bernard.
# ==================================================================================================

"""Shared surface/volume shader roots and output helpers.

$ DOC transparent
"""

from .socket import Socket

__author__ = "Alain Bernard"
__email__  = "lesideesfroides@gmail.com"
__copyright__ = "Copyright (c) 2025, Alain Bernard"
__license__ = "GNU GPL V3"


from ..common import utils as utils
from .socket import Socket
# =============================================================================================================================
# Shader Root for Shader and VolumeShader

class ShaderRoot:

    def surface_out(self, target=None):
        """ Connect the shader to the Surface socket of Material Output

        Parameters
        ----------
        target : str, optional
            parameter ' target' in ('ALL', 'EEVEE', 'CYCLES') default=None uses the tree target.

        """
        self._tree.set_surface(self, target=target)

    def volume_out(self, target=None):
        """ Connect the shader to the Volume socket of Material Output

        Parameters
        ----------
        target : str, optional
            parameter ' target' in ('ALL', 'EEVEE', 'CYCLES') default=None uses the tree target.

        """
        self._tree.set_volume(self, target=target)

    # =============================================================================================================================
    # Operations

    def __add__(self, other):
        return self.add(other)

    def __mul__ (self, other):
        if isinstance(other, tuple) and len(other) == 2:
            return self.mix(other[0], factor=other[1])
        else:
            return self.mix(other)

# =============================================================================================================================
# Surface Shader

class Shader(ShaderRoot, Socket):

    SOCKET_TYPE = 'SHADER'

    def __init__(self, 
        value: Socket = None,
        name: str = None,
        tip: str = '',
        panel: str = "",
        optional_label: bool = False,
        hide_value: bool = False,
        hide_in_modifier: bool = False,
        ):
        """ Socket of type Shader

        A group input socket of type Shader.

        Parameters
        ----------
        value : Socket
            initial value

        name : str, optional
            group input socket name if not None default=None.

        tip : str, default=''
            Property description

        panel : str, optional
            Panel name default="".

        optional_label : bool, default=False
            Property optional_label

        hide_value : bool, default=False
            Property hide_value

        hide_in_modifier : bool, default=False
            Property hide_in_modifier

        """

        bsock = utils.get_bsocket(value)
        if bsock is None:
            bsock = self._create_input_socket(name=name, tip=tip,
                panel=panel, optional_label=optional_label, hide_value=hide_value,
                hide_in_modifier=hide_in_modifier)

        super().__init__(bsock)



# =============================================================================================================================
# Volume Shader

class VolumeShader(ShaderRoot, Socket):

    pass
