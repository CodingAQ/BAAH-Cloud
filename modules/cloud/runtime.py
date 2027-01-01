"""Cloud launch and recovery policy. Device lifecycle remains in the caller."""
import subprocess
import time

from modules.cloud.errors import CloudStreamInterruptError
from modules.cloud.settings import validate_server
from modules.cloud import platform
from modules.utils.baah_exceptions import EmulatorBlockError

_restart_requested = False
_config_name = None


def reset():
    global _restart_requested, _config_name
    _restart_requested = False
    _config_name = None


def _context():
    from modules.configs.MyConfig import config
    global _config_name, _restart_requested
    name = config.nowuserconfigname
    if _config_name != name:
        _config_name = name
        _restart_requested = False
    return config


def _attempt(config):
    from modules.cloud.launcher import attempt_launch
    return attempt_launch(config.userconfigdict["CLOUD_GAME_NAME"])


def _can_restart(config):
    session = config.sessiondict
    return (not _restart_requested
            and session.get("EMULATOR_PROCESS_PID") is not None
            and session.get("RESTART_EMULATOR_TIMES", 0)
            < int(config.userconfigdict.get("MAX_RESTART_EMULATOR_TIMES", 0)))


def launch_game():
    config = _context()
    validate_server(config.userconfigdict)
    try:
        if platform.is_stream_ready():
            return True
        if _attempt(config):
            return True
    except PermissionError as exc:
        raise CloudStreamInterruptError("云游戏截图或设备访问权限不足，保留现场") from exc
    except (OSError, subprocess.SubprocessError) as exc:
        if _restart_requested:
            raise CloudStreamInterruptError("重启后云游戏仍无法建立") from exc
        raise
    if _restart_requested:
        raise CloudStreamInterruptError("重启后云游戏仍无法建立")
    raise RuntimeError("未能建立云游戏，请检查平台入口、游戏名称及网络")


def recover_game():
    global _restart_requested
    config = _context()
    validate_server(config.userconfigdict)
    start = time.monotonic()
    permission_error = None
    try:
        if platform.is_stream_ready():
            return 0.0
    except PermissionError as exc:
        permission_error = exc
    except (OSError, subprocess.SubprocessError):
        pass
    attempts = max(0, int(config.userconfigdict.get("CLOUD_RECOVERY_MAX_TIMES", 3)))
    for i in range(attempts):
        try:
            if platform.is_stream_ready():
                return time.monotonic() - start
            if _attempt(config):
                return time.monotonic() - start
            permission_error = None
        except PermissionError as exc:
            permission_error = exc
        except (OSError, subprocess.SubprocessError):
            permission_error = None
            if i == attempts - 1:
                break
        if i + 1 < attempts:
            time.sleep(3)
    if permission_error is not None:
        raise CloudStreamInterruptError("云游戏截图或设备访问权限不足，保留现场") from permission_error
    if _can_restart(config):
        _restart_requested = True
        raise EmulatorBlockError("云游戏恢复失败，请重启模拟器后重试")
    raise CloudStreamInterruptError("云游戏恢复失败，保留设备现场")


def notify_interrupt(config):
    from modules.utils import istr, CN, EN
    config.append_noti_sentence(key="CLOUD_STREAM_INTERRUPT", sentence=istr({
        CN: "云游戏恢复失败，任务中断",
        EN: "Cloud game recovery failed, tasks interrupted",
    }))
