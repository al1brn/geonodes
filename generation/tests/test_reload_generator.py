"""Run directly with Python; no Blender required."""
import importlib
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]


class ReloadGeneratorTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        folder = self.root / 'generation'
        folder.mkdir()
        shutil.copy2(ROOT / '_versions.py', self.root / '_versions.py')
        shutil.copy2(ROOT / 'generation/__init__.py', folder / '__init__.py')
        data = folder / 'api_5_3'
        data.mkdir()
        (data / '__init__.py').write_text('')
        kernel = data / 'kernel'
        kernel.mkdir()
        (kernel / 'constants.py').write_text('VALUE = "kernel"\n')
        (kernel / 'utils.py').write_text('from .constants import VALUE\n')
        (kernel / '__init__.py').write_text('from .utils import VALUE\n')
        self.config_path = data / 'config.py'
        self.config_path.write_text('VALUE = "before"\nMAPPING = {"old": 1}\n')
        (data / 'node_dims.py').write_text('NODE_DIMS = {}\n')
        sources = {
            'context': 'from .api_5_3.config import VALUE, MAPPING\n',
            'utils': 'from .context import VALUE\n',
            'node_info': 'from .utils import VALUE\nclass NodeInfo:\n    value = VALUE\n',
            'tree_class': 'from .node_info import NodeInfo\nfrom .context import MAPPING\n'
                          'class TreeClass:\n    value = NodeInfo.value\n    mapping = MAPPING\n',
            'generate': 'from .tree_class import TreeClass\n'
                        'def read():\n    return TreeClass.value, TreeClass.mapping\n',
        }
        for name in ('headers', 'sourcewriter', 'typealiases', 'node_param', 'node_socket', 'node_call',
                     'tree', 'node_argument', 'output', 'node_implementation', 'gen_config',
                     'compare_versions', 'publish'):
            sources[name] = ''
        for name, source in sources.items():
            (folder / (name + '.py')).write_text(source)
        package = ModuleType('_reload_fixture')
        package.__path__ = [str(self.root)]
        self.runtime = ModuleType('_reload_fixture.core_5_3')
        modules = patch.dict(sys.modules, {
            '_reload_fixture': package,
            '_reload_fixture.core_5_3': self.runtime,
            'bpy': SimpleNamespace(app=SimpleNamespace(version=(5, 3, 0))),
        })
        modules.start()
        self.addCleanup(modules.stop)
        self.generator = importlib.import_module('_reload_fixture.generation')

    def test_same_size_edit_refreshes_imported_values_and_classes(self):
        self.generator.reload_generator()
        generated = importlib.import_module('_reload_fixture.generation.generate')
        previous_class = generated.TreeClass
        self.assertEqual(generated.read(), ('before', {'old': 1}))
        stat = self.config_path.stat()
        self.config_path.write_text('VALUE = "after!"\nMAPPING = {"new": 2}\n')
        # Simulate an edit invisible to timestamp/size-based bytecode validation.
        os.utime(self.config_path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        self.generator.reload_generator()
        self.assertEqual(generated.read(), ('after!', {'new': 2}))
        self.assertIsNot(generated.TreeClass, previous_class)
        self.assertEqual(previous_class.value, 'before')
        self.assertEqual(previous_class.mapping, {'old': 1})
        self.assertIs(sys.modules['_reload_fixture.core_5_3'], self.runtime)

    def test_invalid_config_is_reported_without_using_old_values(self):
        self.generator.reload_generator()
        self.config_path.write_text('VALUE = (\n')
        with self.assertRaises(SyntaxError):
            self.generator.reload_generator()
        self.config_path.write_text('VALUE = "fixed!"\nMAPPING = {}\n')
        self.generator.reload_generator()
        generated = importlib.import_module('_reload_fixture.generation.generate')
        self.assertEqual(generated.read(), ('fixed!', {}))

    def test_source_kernel_is_refreshed_without_reloading_runtime_copy(self):
        self.generator.reload_generator()
        source = importlib.import_module('_reload_fixture.generation.api_5_3.kernel')
        self.assertEqual(source.VALUE, 'kernel')
        path = self.root / 'generation/api_5_3/kernel/constants.py'
        path.write_text('VALUE = "update"\n')
        self.generator.reload_generator()
        self.assertEqual(source.VALUE, 'update')
        self.assertIs(sys.modules['_reload_fixture.core_5_3'], self.runtime)


if __name__ == '__main__':
    unittest.main()
