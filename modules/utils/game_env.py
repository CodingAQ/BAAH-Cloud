"""Environment boundary for local and cloud games."""
import time
from modules.utils import config, sleep, logging
from modules.utils.adb_utils import check_app_running, open_app, get_now_running_app, get_now_running_app_entrance_activity
from modules.cloud.settings import is_cloud_platform

def is_cloud_mode(use_config=None):
    cfg = use_config or config
    return str(cfg.userconfigdict.get("RUN_PLATFORM", "LOCAL")).startswith("CLOUD_") or is_cloud_platform(cfg.userconfigdict.get("RUN_PLATFORM", "LOCAL"))

def is_cloud_streaming(use_config=None):
    if use_config is not None and use_config is not config:
        from modules.cloud.settings import cloud2stream_activity
        marker = cloud2stream_activity.get(use_config.userconfigdict.get("RUN_PLATFORM"), "")
        from modules.utils.adb_utils import get_now_running_app
        return bool(marker and marker in (get_now_running_app(use_config) or ""))
    from modules.cloud.platform import is_stream_ready
    return is_stream_ready()

def is_game_ready(*, strict_activity=False):
    if is_cloud_mode():
        return is_cloud_streaming()
    path = config.userconfigdict["ACTIVITY_PATH"]
    if not check_app_running(path):
        return False
    return not strict_activity or (get_now_running_app_entrance_activity() == path
                                   and "webview" not in get_now_running_app().lower())

def ensure_game_ready(*, strict_activity=False):
    if is_game_ready(strict_activity=strict_activity):
        return 0.0
    if is_cloud_mode():
        from modules.cloud.runtime import recover_game
        return recover_game()
    start = time.monotonic()
    open_app(config.userconfigdict["ACTIVITY_PATH"])
    sleep(1.5 if strict_activity else 2)
    if strict_activity and not is_game_ready(strict_activity=True):
        raise RuntimeError("重新进入游戏失败")
    return time.monotonic() - start

def launch_game():
    from modules.cloud.runtime import launch_game as launch
    return launch()

def reset_cloud_runtime():
    from modules.cloud.runtime import reset
    reset()

def notify_cloud_interrupt(cfg):
    from modules.cloud.runtime import notify_interrupt
    notify_interrupt(cfg)

def supports_package_update():
    return not is_cloud_mode()
