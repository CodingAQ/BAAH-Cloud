import unittest
from types import SimpleNamespace
from unittest.mock import patch
from modules.cloud import runtime
from modules.cloud.errors import CloudStreamInterruptError
from modules.utils.baah_exceptions import EmulatorBlockError


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        runtime.reset()
        self.cfg = SimpleNamespace(
            userconfigdict={"RUN_PLATFORM": "CLOUD_JYS", "SERVER_TYPE": "CN",
                            "CLOUD_RECOVERY_MAX_TIMES": 2, "MAX_RESTART_EMULATOR_TIMES": 1},
            sessiondict={"EMULATOR_PROCESS_PID": 123, "RESTART_EMULATOR_TIMES": 0})
        self.ctx = patch.object(runtime, "_context", return_value=self.cfg)
        self.ctx.start()
        self.ready = patch.object(runtime.platform, "is_stream_ready", return_value=False)
        self.ready.start()
        self.sleep = patch.object(runtime.time, "sleep")
        self.sleep.start()
        self.addCleanup(patch.stopall)

    def test_restart_once_then_preserve_device(self):
        with patch.object(runtime, "_attempt", return_value=False) as attempt:
            with self.assertRaises(EmulatorBlockError):
                runtime.recover_game()
            self.assertEqual(attempt.call_count, 2)
            self.cfg.sessiondict["RESTART_EMULATOR_TIMES"] = 1
            with self.assertRaises(CloudStreamInterruptError):
                runtime.launch_game()
            with self.assertRaises(CloudStreamInterruptError):
                runtime.recover_game()

    def test_no_restart_without_budget_or_pid(self):
        with patch.object(runtime, "_attempt", return_value=False):
            self.cfg.sessiondict["EMULATOR_PROCESS_PID"] = None
            with self.assertRaises(CloudStreamInterruptError):
                runtime.recover_game()
            self.cfg.sessiondict["EMULATOR_PROCESS_PID"] = 123
            self.cfg.userconfigdict["MAX_RESTART_EMULATOR_TIMES"] = 0
            with self.assertRaises(CloudStreamInterruptError):
                runtime.recover_game()

    def test_programming_errors_propagate(self):
        with patch.object(runtime, "_attempt", side_effect=TypeError("bug")):
            with self.assertRaises(TypeError):
                runtime.recover_game()

    def test_device_failure_after_restart(self):
        with patch.object(runtime, "_attempt", return_value=False):
            with self.assertRaises(EmulatorBlockError):
                runtime.recover_game()
        with patch.object(runtime, "_attempt", side_effect=OSError("device")):
            with self.assertRaises(CloudStreamInterruptError):
                runtime.launch_game()

    def test_ready_does_not_launch(self):
        with patch.object(runtime.platform, "is_stream_ready", return_value=True), patch.object(runtime, "_attempt") as attempt:
            self.assertTrue(runtime.launch_game())
            self.assertEqual(runtime.recover_game(), 0)
            attempt.assert_not_called()

    def test_transient_permission_failure_can_recover(self):
        with patch.object(runtime.platform, "is_stream_ready", side_effect=[PermissionError("capture"), True]), \
                patch.object(runtime, "_attempt") as attempt:
            runtime.recover_game()
            attempt.assert_not_called()

    def test_persistent_permission_failure_does_not_request_restart(self):
        with patch.object(runtime.platform, "is_stream_ready", side_effect=PermissionError("capture")):
            with self.assertRaises(CloudStreamInterruptError):
                runtime.recover_game()
            self.assertFalse(runtime._restart_requested)
            with self.assertRaises(CloudStreamInterruptError):
                runtime.launch_game()
