"""Run directly with Python; publication does not import the generated API."""
import runpy
import tempfile
import unittest
from pathlib import Path

publish_kernel = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / 'publish.py')
)['publish_kernel']


class PublishKernelTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / 'generation/api_5_3/kernel'
        self.source.mkdir(parents=True)
        self.destination = self.root / 'core_5_3/kernel'
        self.destination.mkdir(parents=True)
        (self.source / '__init__.py').write_text('from .constants import VALUE\n')
        (self.source / 'constants.py').write_text('VALUE = 53\n')

    def test_exact_copy_without_caches_or_obsolete_files(self):
        (self.source / 'data.txt').write_text('copied verbatim')
        (self.source / '__pycache__').mkdir()
        (self.source / '__pycache__/constants.pyc').write_bytes(b'cached')
        (self.source / 'old.pyc').write_bytes(b'cached')
        (self.destination / 'obsolete.py').write_text('OLD = True\n')
        publish_kernel(self.source, self.destination)
        self.assertEqual(
            {str(p.relative_to(self.destination)) for p in self.destination.rglob('*')},
            {'__init__.py', 'constants.py', 'data.txt'},
        )
        for path in self.destination.iterdir():
            self.assertEqual(path.read_bytes(), (self.source / path.name).read_bytes())
        self.assertTrue((self.source / 'old.pyc').exists())

    def test_invalid_source_preserves_previous_published_kernel(self):
        original = self.destination / 'constants.py'
        original.write_text('VALUE = 52\n')
        (self.source / 'invalid.py').write_text('def invalid(\n')
        with self.assertRaises(SyntaxError):
            publish_kernel(self.source, self.destination)
        self.assertEqual(original.read_text(), 'VALUE = 52\n')
        self.assertEqual(list(self.destination.parent.iterdir()), [self.destination])

    def test_other_versions_remain_unchanged(self):
        other = self.root / 'core_5_2/kernel'
        other.mkdir(parents=True)
        (other / 'constants.py').write_text('VALUE = 52\n')
        publish_kernel(self.source, self.destination)
        self.assertEqual((other / 'constants.py').read_text(), 'VALUE = 52\n')

    def test_cannot_replace_source_itself(self):
        with self.assertRaises(ValueError):
            publish_kernel(self.source, self.source)


if __name__ == '__main__':
    unittest.main()
