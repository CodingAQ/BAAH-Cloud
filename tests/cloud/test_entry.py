import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock


class EntryTests(unittest.TestCase):
    def test_retry_preserves_cloud_restart_budget(self):
        from BAAH import reload_retry_config
        cfg = SimpleNamespace(sessiondict={"RESTART_EMULATOR_TIMES": 2}, nowuserconfigname="test.json")
        cfg.parse_user_config = Mock(side_effect=lambda name: setattr(cfg, "sessiondict", {"RESTART_EMULATOR_TIMES": 0}))
        reload_retry_config(cfg, preserve_restart_count=True)
        self.assertEqual(cfg.sessiondict["RESTART_EMULATOR_TIMES"], 2)
        reload_retry_config(cfg)
        self.assertEqual(cfg.sessiondict["RESTART_EMULATOR_TIMES"], 0)

    def test_cloud_exception_handler_preserves_device(self):
        tree = ast.parse(Path("BAAH.py").read_text(encoding="utf-8-sig"))
        handlers = [n for n in ast.walk(tree) if isinstance(n, ast.ExceptHandler)
                    and isinstance(n.type, ast.Name) and n.type.id == "CloudStreamInterruptError"]
        self.assertEqual(len(handlers), 1)
        calls = {n.func.id for n in ast.walk(handlers[0])
                 if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        self.assertIn("notify_cloud_interrupt", calls)
        self.assertIn("continue_redo_tasks", calls)
        self.assertNotIn("BAAH_close_target_app", calls)
        self.assertNotIn("BAAH_kill_emulator", calls)
