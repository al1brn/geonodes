# Furniture

![Example cabinet built with the Furniture demo](images/demo_furniture.png)

## Building a piece of furniture

The workflow separates reusable resources from the objects that make up an
assembly. A cabinet model defines how to build a carcass; a block defines where
and at what size to build one instance of that carcass.

### Step 1 — Prepare reusable resources

Create a dedicated collection for resources and model previews. These objects
can be shared by several furniture assemblies.

1. Create a resources object. Add **Resource Board** for each board material,
   **Resource Standards** for standard dimensions and the plinth, and
   **Resource Named Value** for additional named dimensions.
2. If needed, add **Resource Handle** to this object and select the source handle
   geometry.
3. Create one model object per kind of cabinet, door or drawer. Add
   **Resource Cabinet**, **Resource Door** or **Resource Drawer**, respectively,
   and select the resources object on each model.
4. Use the model previews to check construction choices. Actual dimensions and
   placement will be supplied when fitting the model into an assembly.

### Step 2 — Assemble the furniture

Create a second dedicated collection for the actual furniture objects.

1. Create an assembly reference object with **Assembly**. Select the resources
   object, set the assembly's position and rotation, and choose its visualization
   options.
2. Create one object per cabinet or other constructed element. Start its modifier
   stack with **Block** and select the assembly reference object. Set the block's
   position and dimensions.
3. Add **Build Cabinet** to fit a cabinet model into that volume. Its panels
   define the remaining inner space.
4. Subdivide that space with **Block Divide**, or use **Build Shelves** to divide
   it and add shelves or vertical separators in one operation.
5. Fit **Build Door**, **Build Drawers** and **Build Filler** to the required
   blocks. Use **Blocks Show Indices** to identify their indices.
6. Add objects with **Build Decoration**. Use **Build Panel** on separate objects
   for standalone panels such as worktops or additional sides.
7. Add **Cotes Block** to display the selected block's depth, width and height.
   Move each dimension line with its two offset gizmos, and use Assembly to
   control visibility globally or per axis.
8. Create a separate **Cut Sheet** object, outside the assembly collection, and
   select the collection to collect the manufacturing records of all its panels.

A typical cabinet object's stack is:

```text
Block                 → define the volume and reference Assembly
Build Cabinet         → fit the reusable carcass model into block 0
Build Shelves         → create shelves and child blocks
Blocks Show Indices   → identify the child blocks
Build Door            → fit a door to the chosen block
Build Decoration      → place an object inside a chosen block
```

Several cabinet objects can reference the same Assembly and reusable models.
Their blocks belong to their own modifier stacks; block indices are local to
those objects.

## Generating the modifiers

```python
from geonodes.demos import furniture

furniture.demo(full=True)
```

The module contains three packages, `Resources`, `Build` and `Cotes`. They can also be
built separately:

```python
furniture.Resources.build(full=True)
furniture.Build.build(full=True)
furniture.Cotes.build(full=True)
```

To rebuild a single modifier, use its Python builder, for example:

```python
furniture.Build.set_element.build()  # Build Cabinet
```

UI names and Python method names are not always identical. The tables below
list both.

## Coordinates and dimensions

Construction uses the Assembly's local frame:

| Axis | Dimension | Positive direction |
| --- | --- | --- |
| X | Depth | Back to front |
| Y | Width | Left to right |
| Z | Height | Bottom to top |

Block positions describe their minimum corner. The lateral input can position
either the left or right edge; the stored position remains the minimum corner.
Elevation likewise selects **Bottom** (default) or **Top**. With Top selected,
the entered Z coordinate positions the upper edge and the stored bottom is
Z minus height. In Height / Target mode, the target is the opposite edge:
Bottom uses Target minus Elevation; Top uses Elevation minus Target. Direct or
referenced heights remain sizes. The same edge choices apply to Build Panel,
including its thickness alignment. Assembly placement applies a shared
translation and rotation to the generated geometry.

Value entry menus offer **Value**, **Named Value** and context-specific standard
dimensions. **Value** uses the explicit value and ignores `Offset`. **Named
Value** reads the resource identified by `Name` and adds `Offset`; standard
dimensions also include the offset.

Position and size panels can reference another element object. For example,
use its right edge to place the next cabinet beside it, or its top as a height
target. References use the block information stored on the selected object.

## Reusable resources

| Modifier | Python builder | Purpose |
| --- | --- | --- |
| **Resource Board** | `Resources.define_board` | Define a named board, its Board ID, thickness and material |
| **Resource Named Value** | `Resources.define_named_values` | Define up to ten named lengths per modifier |
| **Resource Standards** | `Resources.define_standard_dimensions` | Define standard dimensions and the plinth |
| **Resource Inspect** | `Resources.resources_dump` | Inspect resource paths and a named value |
| **Resource Cabinet** | `Resources.element` | Define and preview a reusable carcass |
| **Resource Handle** | `Resources.handle` | Capture handle geometry from a source object |
| **Resource Door** | `Resources.door` | Define and preview a reusable door |
| **Resource Drawer** | `Resources.drawer` | Define and preview a reusable drawer |

### Boards, standard dimensions and plinth

Construction selects a board by its **Name**. Its **Board ID** is a separate,
positive manufacturing identifier used by the cut sheet. Assign distinct IDs
to different board resources across the collected furniture; uniqueness is not
checked automatically. ID zero excludes a panel from the cut sheet.

Without defined resources, the built-in `Board` is 20 mm thick, uses the default
board material, and has Board ID zero. Define an explicit board with a positive
ID to include its panels in the cut sheet.

**Resource Standards** supplies depth, widths, heights, worktop and desk levels,
upper cabinet base level, setbacks and margins. It also defines the plinth's
level, setback, board and grain rotation. Standard dimensions remain accessible
as named values. **Resource Named Value** adds project-specific lengths.

### Cabinet models

**Resource Cabinet** defines the left, right, bottom, top and back panels.
Each panel has its own board, enabled state and grain rotation. Four independent
corner joints offer **Overlay**, **Inset** and **Mitered** construction. The back
has its own assembly mode and setback.

Preview dimensions and the preview plinth only affect the preview. The fitted
cabinet receives its actual position and dimensions from its destination block.

### Door, drawer and handle models

**Resource Door** defines inside or outside placement, margins, board and handle
settings. It can alternatively use supplied geometry with plane and resizing
options. Preview dimensions, hinge side and opening angles are preview settings;
they do not fix the corresponding choices on every fitted door.

**Resource Drawer** defines the facade, margins, handle alignment and optional
open-top drawer box. Its box has independent thickness, material and clearances.
The simplified box is excluded from the cut sheet; the facade uses its board ID.

**Resource Handle** stores source geometry on the resources object. The handle
faces +X; facade builders place its rear face against the facade.

## Assembly and blocks

| Modifier | Python builder | Purpose |
| --- | --- | --- |
| **Assembly** | `Build.assembly` | Capture resources and define shared placement and display |
| **Block** | `Build.block` | Create an empty reference volume |
| **Block Divide** | `Build.divide_block` | Subdivide a block without adding panels |
| **Blocks Show Indices** | `Build.show_block_ids` | Display undivided block indices and wire boxes |

**Assembly** captures the resources object's bundle. Its display panel controls
blocks, decoration, doors, and dimension visibility globally and per axis. Use
these settings before rebuilding or evaluating the objects that capture this
assembly reference.

**Block** creates the enclosing block at index **0**. Its Outer and Inner bounds
are initially identical. Each block stores Outer Position, Outer Size, Inner
Position, Inner Size and its Divided state. There is no named Root placeholder
or global block-name lookup in this API.

**Block Divide** divides the selected block's inner space. **Vertical** divides
along Z; **Horizontal** divides along Y. `Count` is the number of resulting
blocks. With `Even` enabled, the space is shared equally; otherwise, enter the
successive sizes and let the final block take the remainder. The modifier stops
when space is exhausted.

Children are appended without changing existing indices, and the parent is
marked divided. New children start empty and undivided. An already divided block
or a block with no inner volume cannot be divided. With `Count = 1`, the selected
block is reused without subdivision. Division alone creates no physical panels.

## Building and fitting elements

| Modifier | Python builder | Purpose |
| --- | --- | --- |
| **Build Panel** | `Build.panel` | Create a standalone positioned panel |
| **Build Cabinet** | `Build.set_element` | Fit a cabinet model into a block |
| **Build Door** | `Build.set_door` | Fit a single or double door |
| **Build Drawers** | `Build.set_drawer` | Optionally subdivide and fit one drawer per resulting block |
| **Build Filler** | `Build.set_filler` | Fit a fixed panel aligned with a door model |
| **Build Decoration** | `Build.set_decoration` | Place a decorative object inside a block |
| **Build Shelves** | `Build.shelves` | Subdivide and add shelves or vertical separators |

**Build Cabinet** selects a model in its `Element` input and fits it inside the
selected block's Inner bounds. The UI retains the input names `Element` and
`Use Element Resources`. Choose whether to use the model's resources or the
current object's resources. Individual side, bottom and top panels can be
omitted without changing the reusable model. A plinth is available when the
block's inner bottom is at local Z = 0. Construction preserves Outer bounds and
updates the available Inner space.

**Build Shelves** reuses block division and inserts a panel at each internal
boundary. Vertical division creates horizontal shelves; horizontal division
creates vertical separators. `Alignment` places the separator thickness in one
block or shares it between both. `Setback` defaults to the standard Shelf
Setback. Child Inner bounds exclude panel thickness; Outer bounds are retained.

**Build Door** selects a door model, block index, **Left**, **Right** or **Double**
hinge arrangement, and handle level measured from the Assembly ground. Opening
angles are independent of the model preview; double doors have two opening
inputs.

**Build Drawers** uses `Count = 1` to fit a drawer in the existing block, or
subdivides it and fits one drawer per child. All drawers created by that modifier
share its linear `Opening` value. Door and drawer opening inputs have gizmos.

**Build Filler** uses a door model's placement and margins but creates a fixed
panel using the current object's selected Board. It aligns the front faces even
when the filler and door thicknesses differ, and adds no handle.

**Build Decoration** scales a supplied object, then aligns its bounding box inside
the selected block's Inner bounds. Each alignment component ranges from minimum
edge (0) through center (0.5) to maximum edge (1). Offset allows overhang. Stack
this modifier to add more objects.

**Build Panel** starts a separate panel object from an Assembly reference. Choose
Side, Top or Face orientation, board, position, dimensions and thickness
alignment. It records a block with zero Inner Size, which cannot be subdivided.

### Wood grain

Generated panels use real-world `UV Map` coordinates. The default grain runs
along Z for Side and Face panels, and along Y for Top panels. **Rotate Grain**
turns it by 90 degrees without changing panel geometry. Use `UV Map` in the
material to display this choice.

Grain rotation also determines the length and width order in the manufacturing
dimensions. It is not stored as a separate cut sheet attribute.

## Dimensions and presentation

The helper group `Cotes._add_cote_line` appends one dimension line to incoming
geometry. Its inputs include `Show`, `Position`, `Axis` (0: X, 1: Y, 2: Z),
`Value`, `Invert`, `Font Size`, `Section`, `Material`, and `Cote Offset A/B`.
Two pinned linear gizmos move the line perpendicular to the measured axis,
following Assembly placement. Labels show the absolute value in centimeters;
negative values extend toward the negative axis. Short dimensions use external
arrowheads. The group applies Assembly visibility and placement to the new line
and preserves incoming geometry and its bundle. It does not select a block or
create all its dimensions automatically.


**Cotes Block** (`Cotes.block`) measures a block in the current object's stack.
Place it after **Block** and the construction modifiers that determine the
bounds to measure. `Index` selects the block, including enclosing block zero.
Enable `Inner` to measure the remaining free space; otherwise it uses Outer
bounds. Invalid block indices report an error and create no dimension lines.

The Depth, Width and Height panels independently control each dimension's
visibility and label inversion. Each line has two pinned offset gizmos to move
it perpendicular to its measured axis. The Aspect panel sets font size, line
section and material. Labels display centimeters. Existing geometry and block
data are preserved.

Assembly's **Show Cotes**, **Show Cotes X**, **Show Cotes Y** and **Show Cotes Z**
control the generated dimensions. Both the geometry and gizmos follow Assembly
placement. This modifier measures sizes; it does not create position dimensions
from an origin.

**Cotes Line** (`Cotes.line`) measures between two block sides. `Direction`
defaults to **Width** (Y), with Depth (X) and Height (Z) also available. Each
endpoint has its own Source (This Object or Object), block Index, Inner option
and Side. Minimum means Back, Left or Bottom depending on direction; Maximum
means Front, Right or Top. Center selects the midpoint. The defaults measure
from the first block's Maximum side to the second block's Minimum side.

For a gap between adjacent cabinets, choose Width, select the first cabinet
object under From with Side = Maximum (right), and the next cabinet under To
with Side = Minimum (left). Use Source = Object for both when measuring from a
separate object's modifier stack. References read each object's stored Assembly
placement; object transforms applied outside this system are not included.
The result is a distance projected along the current Assembly's selected axis,
not a diagonal distance. Two pinned gizmos position the line perpendicular to
that axis. Aspect and Invert work as for Cotes Block.

**Cotes Block Position** (`Cotes.block_position`) measures from an entered
coordinate (`Value`, default 0) to a selected block side. Direction defaults to
Width (Y). The coordinate belongs to the current Assembly local frame, and the
line keeps the selected endpoint's coordinates on the other two axes.
Choose the block's Source, Index, Inner bounds and Side as for Cotes Line.
For example, Direction = Width, Value = 0 and Side = Minimum measures from local
Y = 0 to the block's left edge. Direction = Height measures from an entered
level to its bottom, center or top. Two offset gizmos, Aspect and Invert provide
the same presentation controls as the other dimension modifiers.

Use **Blocks Show Indices** for construction guides. It displays only undivided
blocks, with labels at the centers of their Outer bounds. Assembly's **Show
Blocks** controls the construction visualization.

## Generating the cut sheet

**Cut Sheet** (`Build.cut_sheet`) takes a **Collection**, gathering mesh geometry
across the separate furniture objects and realizing its instances. Keep reusable
model previews outside this collection so they are not counted as furniture.

1. Define boards with positive, consistent Board IDs.
2. Build the furniture objects in the assembly collection.
3. Create a separate object outside that collection and add **Cut Sheet**.
4. Select the assembly collection in `Collection`. Keeping the output object
   outside the source collection avoids a dependency cycle.
5. Read the resulting point cloud from Blender's Python console:

```python
from geonodes.demos import furniture

furniture.print_cut_sheet("Furniture Cuts")
```

The argument is the name of the object carrying **Cut Sheet**. Example output:

```text
Board 1
    600 x 300 x 18 mm : 2
Board 2
    720 x 450 x 18 mm : 1
```

Dimensions are **length along grain × width across grain × thickness**.
Identical pieces are grouped by Board ID and ordered dimensions; quantities are
summed. Scene unit scale is used to convert dimensions to integer millimeters.

To obtain the text without printing, or retrieve JSON:

```python
text = furniture.get_cut_sheet("Furniture Cuts")
cuts_json = furniture.get_cut_sheet("Furniture Cuts", json=True)
```

Each JSON entry contains `board_id`, `count` and `size`. The three components of
`size` follow the same length, width, thickness order, in integer millimeters.

### Manufacturing records and limits

Panel construction stores **Board ID** and **Cut Size** on mesh faces. Cut Size
contains grain-oriented manufacturing dimensions, before placement transforms.
The collection collector reads the first face of each connected mesh island and
outputs one point with **Board ID**, **Count** (1) and **Size**. Each island must
represent one panel with uniform manufacturing attributes. Positive Board IDs
with missing or invalid Cut Size produce a warning and are excluded.

Board ID zero is excluded, including the simplified drawer boxes. Custom door
geometry is not automatically given manufacturing records: it must carry valid
attributes to contribute to the cut sheet.

The cut sheet reflects collected geometry. Hidden or removed panels do not
contribute. Keep all required production panels visible when evaluating the
collection for the cut sheet. Placement translation and rotation do not change
manufacturing dimensions, and neither do later object scaling or geometry edits:
change the construction inputs to update the recorded dimensions.
