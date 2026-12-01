# Migrating existing scripts

The function decorators provide a common way to declare modifiers, reusable
groups, tools, shader groups and materials. Explicit tree contexts are still
supported. You can migrate one tree at a time.

## From a tree context to a builder

Before:

```python
from geonodes import *

with GeoNodes("Shift Mesh", is_group=True):
    mesh = Mesh(name="Mesh")
    offset = Vector((0, 0, 1), name="Offset")
    mesh.set_position(offset=offset).out()
```

After:

```python
from geonodes import *

@group("Shift Mesh")
def shift_mesh(mesh: Mesh, offset: Vector = (0, 0, 1)):
    mesh.set_position(offset=offset).out()

shift_mesh.build()
```

Choose `@modifier()` for a modifier, `@tool()` for a tool,
`@shader_group()` for a shader group, or `@shader()` for a material. Move tree
options onto the decorator and remove `is_group`: the decorator sets it.

Parameter names become interface socket names. If an existing `.blend` relies
on exact names, panels, descriptions or limits, keep the explicit named socket
constructors in the builder instead of replacing them with function parameters.

## Separate construction from insertion

Use `shift_mesh.build()` to rebuild a definition outside a tree. Inside a tree,
`shift_mesh(mesh, offset=...)` inserts a Group node. Arguments connect sockets;
they do not rerun the builder with Python configuration values. Keep `.out()`
for Blender outputs; replacing it with `return` does not expose an output.

A direct call builds missing dependencies automatically. Use
`.build(full=True)` to also refresh existing dependencies after changing their
Python definitions. `.build(rebuild=True)` is not a supported signature.

`Group(...)` and `G()` remain useful for preexisting Blender groups. Calling an
imported decorated builder also knows how to construct its missing definition.

## Organize a collection

Collect related definitions in a [Package](packages.md). Class packages use
ordinary decorators and no `self` or `cls` parameter. Instance packages use
`@package.group(...)`, `@package.modifier(...)`, and the corresponding shader
and tool decorators. Both forms expose `.build()` and `.build(full=True)`.

## Shader scripts

Use `nd` inside both Geometry Nodes and Shader Nodes builders; the active tree
selects the node environment. New shader scripts should not depend on `snd`.

`Shader.out()` connects Surface, and `VolumeShader.out()` connects Volume in a
material. For the other material inputs, use
`Tree.current_tree().displacement = value` and
`Tree.current_tree().thickness = value`. In a shader group, `.out("Name")`
creates a group output instead. See [Shaders](shaders.md).

Set `@shader(target='CYCLES')` or `@shader(target='EEVEE')` for a material-specific
default target. The default is `'ALL'`. Explicit `set_*` calls can select a
different target when a material needs several output nodes.

## Menu Switch instance methods (5.2 and 5.3)

`value.menu_switch(named_sockets={}, menu=None, **sockets)` is generated from
its socket type. The original value becomes the first item, named after its
node label (or its socket name). Pass additional items in `named_sockets` or
as keywords, and select an item with `menu`:

```python
value = Float(1)
value.node_label = "Original"
result = value.menu_switch(Other=2., menu="Other")
```

Replace the old `self_name="Original"` option by setting `value.node_label`,
and replace `default_menu="Other"` with `menu="Other"`. These old keywords
are interpreted as item names by the generated method, not as options.
The method returns the selected value as a socket and leaves `value` unchanged.
You can change the selection later with `result.menu = "Original"`.

`nd.menu_switch(named_sockets={"One": 1., "Two": 2.}, menu="Two", data_type="FLOAT")`
also returns the output socket directly. The separate handwritten class
constructor `Float.MenuSwitch(..., default_menu=...)` remains available.
Menu Switch is available in Geometry Nodes in Blender 5.2, and in both
Geometry Nodes and Shader Nodes in Blender 5.3.

## Mesh Boolean operations

Use `mesh.union(*others)`, `mesh.intersect(*others)` or
`mesh.difference(*others)`. Each method fixes the operation and connects the
original mesh to the correct input. The general instance method
`mesh.boolean(..., operation=...)` is no longer generated: Blender disables
its separate first input for Union and Intersect.

`nd.mesh_boolean(..., operation=...)` remains available for explicit node calls.

## Version scope

These guides describe the current decorator API. Blender 5.3 loads `core_5_3`, Blender 5.4 loads `core_5_4`, and so on.
Each major/minor release has its own API package; patch releases share that
package. A missing package raises an error, with no fallback to another version.
