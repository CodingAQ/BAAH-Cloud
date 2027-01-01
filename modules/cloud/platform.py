"""Read-only cloud platform state detection."""
from modules.cloud.settings import cloud2stream_activity, cloud2detail_activity


def foreground():
    from modules.utils.adb_utils import get_now_running_app
    return get_now_running_app() or ""


def is_stream_activity():
    from modules.utils import config
    marker = cloud2stream_activity.get(config.userconfigdict.get("RUN_PLATFORM"), "")
    return bool(marker and marker in foreground())


def is_stream_ready():
    from modules.utils import screenshot, get_screenshot_cv_data
    if not is_stream_activity():
        return False
    screenshot()
    frame = get_screenshot_cv_data()
    return frame is not None and frame.shape[1] > frame.shape[0]


def is_detail_activity(activity):
    from modules.utils import config
    marker = cloud2detail_activity.get(config.userconfigdict.get("RUN_PLATFORM"), "")
    return bool(marker and marker in activity)
