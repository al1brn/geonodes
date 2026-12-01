"""Check Node Help against the published cross references of each environment."""
from pathlib import Path
import sys
import unittest

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from geonodes.generation.node_explore import NodeInfo


class NodeHelpTest(unittest.TestCase):
    def test_selected_node_help_uses_environment_cross_references(self):
        target = 'Node Help regression test'
        try:
            for tree_type, node_type, constructor, accessor in (
                ('GeometryNodeTree', 'GeometryNodeMeshCube', 'Mesh.Cube(', 'nd.cube('),
                ('ShaderNodeTree', 'ShaderNodeBsdfDiffuse', 'Shader.Diffuse(', 'nd.diffuse_bsdf('),
            ):
                with self.subTest(tree_type=tree_type):
                    tree = bpy.data.node_groups.new(target, tree_type)
                    try:
                        node = tree.nodes.new(node_type)
                        NodeInfo.dump_nodes(tree, [node], target=target)
                        text = bpy.data.texts[target].as_string()
                        self.assertIn(node_type, text)
                        self.assertIn(constructor, text)
                        self.assertIn(accessor, text)
                        self.assertNotIn('Mesh.Cube(' if tree_type == 'ShaderNodeTree' else 'Shader.Diffuse(', text)
                    finally:
                        bpy.data.node_groups.remove(tree)
        finally:
            if target in bpy.data.texts:
                bpy.data.texts.remove(bpy.data.texts[target])


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0]])
