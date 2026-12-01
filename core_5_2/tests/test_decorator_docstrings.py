"""Blender 5.2 builders preserve docstrings without creating Comment nodes."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from geonodes.core_5_2.decorators import group, modifier, tool, shader_group, shader


class DecoratorDocstringsTest(unittest.TestCase):
    def tearDown(self):
        for collection in (bpy.data.node_groups, bpy.data.materials):
            for item in list(collection):
                if item.name.startswith('Docstring Test '):
                    collection.remove(item)

    def test_docstrings_are_preserved_without_comment_nodes(self):
        for decorator in (group, modifier, tool, shader_group, shader):
            for index, doc in enumerate((None, '', 'Description.\n\nSecond paragraph.',
                                         'Description.\n:color: notacolor\n:width: invalid')):
                with self.subTest(decorator=decorator.__name__, doc=doc):
                    calls = []

                    def function():
                        calls.append(True)
                        return 42

                    function.__doc__ = doc
                    name = f'Docstring Test {decorator.__name__} {index}'
                    builder = decorator(name)(function)
                    # Reject even an attempted Comment creation on newer Blender builds.
                    from geonodes.core_5_2.root.node import Node
                    original_init = Node.__init__

                    def checked_init(instance, node_name, *args, **kwargs):
                        self.assertNotEqual(node_name, 'Comment')
                        original_init(instance, node_name, *args, **kwargs)

                    with patch.object(Node, '__init__', checked_init):
                        self.assertEqual(builder.build(), 42)
                        self.assertIsNone(builder._build())
                        self.assertEqual(len(calls), 1)
                        self.assertEqual(builder.build(), 42)
                    self.assertEqual(len(calls), 2)
                    self.assertEqual(builder.__doc__, doc)
                    self.assertEqual(function.__doc__, doc)
                    tree = (bpy.data.materials[name].node_tree if decorator is shader
                            else bpy.data.node_groups[name])
                    self.assertFalse(any(n.bl_idname == 'NodeComment' for n in tree.nodes))


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0]])
