import unittest
from types import SimpleNamespace
from unittest.mock import patch
from modules.utils import game_env


class GameEnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.cfg = SimpleNamespace(userconfigdict={"RUN_PLATFORM": "LOCAL", "ACTIVITY_PATH": "game"})

    def test_local_ready_has_no_cloud_actions(self):
        with patch.object(game_env, "config", self.cfg), patch.object(game_env, "check_app_running", return_value=True), \
                patch.object(game_env, "open_app") as opening:
            self.assertEqual(game_env.ensure_game_ready(), 0)
            opening.assert_not_called()

    def test_strict_local_rechecks_after_open(self):
        with patch.object(game_env, "config", self.cfg), patch.object(game_env, "check_app_running", return_value=True), \
                patch.object(game_env, "get_now_running_app_entrance_activity", return_value="other"), \
                patch.object(game_env, "open_app") as opening, patch.object(game_env, "sleep"):
            with self.assertRaises(RuntimeError):
                game_env.ensure_game_ready(strict_activity=True)
            opening.assert_called_once_with("game")
