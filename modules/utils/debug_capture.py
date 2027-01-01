"""
[BAAH-CLOUD-MOD] run_until 超时自动截图（诊断用）

背景：云游戏环境会每天重置教程弹窗等本地"已读"记录，导致部分任务在
未被识别的弹窗/遮罩处卡到 run_until 超时（如通缉、竞技场、登录阶段）。
本模块在 run_until 失败返回 False 时自动把当前画面截图存档，并在文件名
中记录调用点位置，用于离线定位卡点。

设计原则：零上游耦合——不修改任何上游文件的内容与行为，只在运行时
对 modules.utils.logic_run_until 做包装（monkey-patch），并把已导入的
Task 模块中的引用重新绑定。安装入口在 BAAH.py 的云改标记区。

存档位置：.workbuddy/Temp/run_until_fail/（临时诊断产物目录）
"""
import os
import shutil
import sys
import time as _time
import traceback

_DIR = os.path.join(".workbuddy", "Temp", "run_until_fail")
_installed = False
_orig = None


def _find_caller():
    """从调用栈中找到最内层的真实调用点（跳过 modules/utils 内部帧与
    Task.run_until 的委托帧，否则永远只会记录到 Task.py 的转发行）"""
    try:
        for frame in reversed(traceback.extract_stack()):
            fn = frame.filename.replace("\\", "/")
            if "/modules/utils/" in fn:
                continue
            if fn.endswith("/Task.py") and frame.name in ("run_until", "logic_run_until"):
                continue
            return "{}_L{}".format(os.path.basename(frame.filename), frame.lineno)
    except Exception:
        pass
    return "unknown"


def _capture():
    """把当前全局截图复制到诊断目录；任何异常只记日志，绝不影响主流程"""
    import modules.utils as MU
    try:
        os.makedirs(_DIR, exist_ok=True)
        ts = _time.strftime("%m%d_%H%M%S")
        dst = os.path.join(_DIR, "runfail_{}_{}.png".format(ts, _find_caller()))
        if MU.config.userconfigdict.get("SCREENSHOT_METHOD") == "pipe":
            import cv2
            frame = MU.get_screenshot_cv_data()
            if frame is None or not cv2.imwrite(dst, frame):
                return
        else:
            src = MU.get_config_screenshot_name()
            if not src or not os.path.exists(src):
                return
            shutil.copy(src, dst)
        MU.logging.warn("run_until 超时，已保存现场截图: {}".format(dst))
    except Exception as e:
        try:
            MU.logging.warn("run_until 超时截图失败: {}".format(e))
        except Exception:
            pass


def install(enabled=True):
    """
    包装 logic_run_until：失败返回 False 时自动截图。

    幂等：BAAH_main 递归重跑会多次经过安装点，只在首次生效。
    同时处理两种绑定情况：
    - Task.py 尚未导入：先替换 modules.utils.logic_run_until，之后 Task.py 的
      from-import 自然拿到包装版
    - Task.py 已导入：它在自己命名空间绑定了旧引用，需重新绑定
    """
    global _installed, _orig
    if not enabled:
        if _installed:
            import modules.utils as MU
            wrapped = MU.logic_run_until
            MU.logic_run_until = _orig
            task_mod = sys.modules.get("modules.AllTask.Task")
            if task_mod is not None and getattr(task_mod, "logic_run_until", None) is wrapped:
                task_mod.logic_run_until = _orig
            _installed = False
        return
    if _installed:
        return
    import modules.utils as MU
    _orig = MU.logic_run_until

    def wrapped(*args, **kwargs):
        res = _orig(*args, **kwargs)
        if not res:
            # logic_run_until 失败前刚做过 screenshot()，全局截图即失败现场
            _capture()
        return res

    MU.logic_run_until = wrapped
    task_mod = sys.modules.get("modules.AllTask.Task")
    if task_mod is not None and hasattr(task_mod, "logic_run_until"):
        task_mod.logic_run_until = wrapped
    _installed = True
