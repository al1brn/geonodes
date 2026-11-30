"""Generation utilities and Blender-version destination selection."""

from pathlib import Path
from importlib import import_module, invalidate_caches, reload
from importlib.util import cache_from_source
import sys
import bpy

from .._versions import core_configuration, core_name


def target_core(folder=None):
    """Write only to the existing core_<major>_<minor> for running Blender."""
    root = Path(__file__).resolve().parent.parent if folder is None else Path(folder)
    name = core_name(bpy.app.version)
    if root.name.startswith('core_'):
        if root.name != name:
            raise RuntimeError(f'Blender {tuple(bpy.app.version)} must generate into {name}, not {root.name}.')
        root = root.parent
    destination = root / name
    if not destination.is_dir():
        raise FileNotFoundError(
            f'Destination does not exist: {destination}. '
            'Copy an existing versioned core here before generating a new version.'
        )
    return destination


def reload_generator():
    """Refresh editable descriptions and their consumers before a new generation.

    Loaded core APIs and their kernels are left alone. Restart Blender to test
    regenerated runtime classes. The source kernel is refreshed with the generator.
    """
    invalidate_caches()
    data = f'api_{bpy.app.version[0]}_{bpy.app.version[1]}'
    # Dependencies first: consumers import classes and configuration values by name.
    modules = (
        f'{data}.kernel.constants', f'{data}.kernel.utils', f'{data}.kernel',
        f'{data}.config', f'{data}.node_dims', 'context',
        'headers', 'sourcewriter', 'typealiases', 'node_param', 'node_socket', 'node_call',
        'utils', 'tree', 'node_argument', 'node_info', 'output',
        'node_implementation', 'gen_config', 'tree_class', 'publish', 'generate',
        'compare_versions',
    )
    folder = Path(__file__).resolve().parent
    for suffix in modules:
        name = __name__ + '.' + suffix
        source = folder.joinpath(*suffix.split('.'))
        source = source / '__init__.py' if source.is_dir() else source.with_suffix('.py')
        # Same-size edits within one second must not reuse timestamp-based bytecode.
        Path(cache_from_source(str(source))).unlink(missing_ok=True)
        if name in sys.modules:
            reload(sys.modules[name])
        else:
            import_module(name)


def __getattr__(name):
    # Keep simple public imports while storing their data in api_<major>_<minor>.
    if name in ('config', 'node_dims', 'kernel'):
        from . import context
        return getattr(context, name)
    raise AttributeError(f'{__name__!r} has no attribute {name!r}')
