import unittest
from unittest.mock import Mock, patch
from modules.utils import task_helpers as helpers
from modules.utils import game_env


class PageEntryTests(unittest.TestCase):
    def test_local_uses_original_loop(self):
        run = Mock(return_value=True)
        click, target = Mock(), Mock()
        with patch.object(game_env, "is_cloud_mode", return_value=False):
            self.assertTrue(helpers.enter_page(click, target, run_until=run, click_pos=(1, 2), settle=True))
        run.assert_called_once_with(click, target)

    def test_static_wrong_page_never_passes(self):
        import numpy as np
        frame = np.full((8, 8, 3), 100, dtype=np.uint8)
        with patch.object(helpers.MU, "click"), patch.object(helpers.MU, "sleep"), \
                patch.object(helpers.MU, "screenshot"), patch.object(helpers.MU, "get_screenshot_cv_data", return_value=frame), \
                patch.object(helpers.MU, "match_pixel", return_value=True), \
                patch.object(helpers.MU.logging, "info"):
            self.assertFalse(helpers.settle_page_after_entry(times=3, is_target=lambda: False))

    def test_missing_frames_never_pass(self):
        with patch.object(helpers.MU, "click"), patch.object(helpers.MU, "sleep"), \
                patch.object(helpers.MU, "screenshot"), patch.object(helpers.MU, "get_screenshot_cv_data", return_value=None):
            self.assertFalse(helpers.settle_page_after_entry(times=2, is_target=lambda: True))

    def test_cloud_waits_with_configured_loop_before_settling(self):
        target = Mock()
        events = []
        def configured_wait(click, predicate):
            self.assertIs(predicate, target)
            events.append("configured wait")
            return True
        def settle(*, is_target):
            self.assertIs(is_target, target)
            events.append("settle")
            return True
        with patch.object(game_env, "is_cloud_mode", return_value=True), \
                patch.object(helpers, "click_until_screen_change"), \
                patch.object(helpers, "settle_page_after_entry", side_effect=settle):
            self.assertTrue(helpers.enter_page(Mock(), target, run_until=configured_wait, click_pos=(1, 2), settle=True))
        self.assertEqual(events, ["configured wait", "settle"])
