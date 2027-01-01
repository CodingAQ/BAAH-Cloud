import ast
import unittest
from pathlib import Path


class BoundaryTests(unittest.TestCase):
    def test_cloud_does_not_import_task_or_environment(self):
        forbidden = ("BAAH", "gui", "modules.AllTask", "modules.utils.game_env")
        for path in Path("modules/cloud").glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                names = ([node.module or ""] if isinstance(node, ast.ImportFrom)
                         else [a.name for a in node.names] if isinstance(node, ast.Import) else [])
                for name in names:
                    self.assertFalse(any(name == f or name.startswith(f + ".") for f in forbidden),
                                     f"{path}: {name}")
