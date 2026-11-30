"""Publish the source kernel unchanged, without importing Blender or an API."""

from pathlib import Path
from shutil import copytree, ignore_patterns
from tempfile import TemporaryDirectory


def publish_kernel(source, destination):
    """Replace the runtime copy, excluding Python caches and obsolete files."""
    source, destination = Path(source), Path(destination)
    if source.resolve() == destination.resolve():
        raise ValueError('The published kernel must differ from its source directory.')
    if not (source / '__init__.py').is_file():
        raise FileNotFoundError(f'Kernel package not found: {source}')
    with TemporaryDirectory(prefix='.kernel-', dir=destination.parent) as temporary:
        stage = Path(temporary)
        ready = stage / 'ready'
        copytree(source, ready, ignore=ignore_patterns('__pycache__', '*.pyc', '*.pyo'))
        for path in ready.rglob('*.py'):
            compile(path.read_bytes(), str(destination / path.relative_to(ready)), 'exec')
        previous = stage / 'previous'
        if destination.exists():
            destination.rename(previous)
        try:
            ready.rename(destination)
        except BaseException:
            if previous.exists():
                previous.rename(destination)
            raise
