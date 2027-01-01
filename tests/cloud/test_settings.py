import unittest
import contextlib
import io
from modules.cloud.settings import effective_entry, validate_server


class SettingsTests(unittest.TestCase):
    def test_local_and_default(self):
        self.assertEqual(effective_entry({"ACTIVITY_PATH": "game"}), "game")
        self.assertEqual(effective_entry({"RUN_PLATFORM": "CLOUD_JYS", "CLOUD_PLATFORM_ENTRY": ""}),
                         "com.jys/.ui.SplashActivity")

    def test_custom_and_invalid(self):
        self.assertEqual(effective_entry({"RUN_PLATFORM": "CLOUD_JYS", "CLOUD_PLATFORM_ENTRY": "pkg/.Main"}), "pkg/.Main")
        with self.assertRaises(ValueError):
            effective_entry({"RUN_PLATFORM": "CLOUD_UNKNOWN"})
        with self.assertRaises(ValueError):
            validate_server({"RUN_PLATFORM": "CLOUD_JYS", "SERVER_TYPE": "JP"})

    def test_config_post_parse_uses_custom_entry(self):
        from modules.configs.MyConfig import MyConfigger
        cfg = MyConfigger.__new__(MyConfigger)
        cfg.userconfigdict = {"RUN_PLATFORM": "CLOUD_JYS", "SERVER_TYPE": "CN",
                              "CLOUD_PLATFORM_ENTRY": "custom.pkg/.Main"}
        with contextlib.redirect_stdout(io.StringIO()):
            cfg._check_user_config()
        self.assertEqual(cfg.userconfigdict["ACTIVITY_PATH"], "custom.pkg/.Main")
