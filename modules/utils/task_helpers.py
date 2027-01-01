"""
[BAAH-CLOUD-MOD] 通用任务导航辅助（画面变化率检测）

背景：云游戏环境每天重置教程弹窗等本地"已读"记录，"固定坐标点击 +
整页模板判定"的入口导航会被"已进入页面但弹窗盖住画面"的状态卡死
（整页匹配必然失败、固定坐标点在弹窗上无效）。

本模块提供以"画面变化率"为信号的通用进入判定：
- 点击入口前先存基线帧
- 点击后画面发生"切换级别"的大变化（相似度低于阈值）即视为已进入，
  页面上是否有弹窗交由调用方用通用的"点空白关闭弹窗"循环收尾

阈值标定（2026-12-01 用户实测截图）：
- 业务区(基线) vs 悬赏页+帮助弹窗 = 0.547（切换级别）
- banner 轮播/云串流压缩噪声一般 > 0.9
- 取中间值 0.8

零上游耦合：独立新文件，不修改上游任何内容。
"""
import modules.utils as MU
from modules.utils.image_processing import get_similarity

# 画面切换判定阈值（相似度低于该值 = 画面发生切换级别的大变化）
SCREEN_CHANGE_THRESHOLD = 0.8

# 页面就绪判定阈值（相似度高于该值 = 相邻两帧基本没变化 = 画面稳定）
# 云串流压缩噪声实测 >0.9，取 0.95 起步，待实跑日志校准
PAGE_STABLE_THRESHOLD = 0.95


def settle_page_after_entry(times=9, sleeptime=2.0, threshold=PAGE_STABLE_THRESHOLD, *, is_target):
    """
    [BAAH-CLOUD-MOD] 进入页面后的"关弹窗 + 等加载完成"通用收尾。

    背景：弹窗带全屏半透明遮罩，弹出时 MAGICPOINT(300,2) 被压暗，
    白色即代表"无弹窗且非加载页"。问题出在时序：云游戏下该弹窗在
    页面加载过程中出现，往往晚于任务 pre_condition 里的一次性
    clear_popup()；而 open_popup 类 run_until 是"先判断后点击"，
    第一轮 has_popup 看到该弹窗就直接返回"面板已打开"（误判），
    后续点击全部落在遮罩/弹窗上，且失败返回值被无视。

    流程（用户 2026-12-18 设计）：点击任务等入口后调用本函数，
    每轮先点一次 MAGICPOINT（有弹窗则关闭，无弹窗落空无害），
    再判定"MAGICPOINT 为白色（无弹窗且已离开加载页）+ 相邻两帧
    相似度高（画面稳定）"，连续两轮同时满足才算就绪。

    返回 True=就绪；False=超时后 MAGICPOINT 仍非白色（页面未加载完）。
    超时但白色时视为就绪（弹窗已被反复点击关闭，稳定判定可能受
    页面常驻动画影响达不到阈值），由调用方决定是否继续。
    """
    from modules.AllPage.Page import Page
    prev = None
    prev_white = False
    ready_rounds = 0
    white = False
    for _ in range(times):
        MU.click(Page.MAGICPOINT)
        MU.sleep(sleeptime)
        MU.screenshot()
        cur = MU.get_screenshot_cv_data()
        if cur is None:
            continue
        white = MU.match_pixel(Page.MAGICPOINT, Page.COLOR_WHITE)
        if prev is not None:
            sim = get_similarity(prev, cur)
            stable = sim >= threshold
            MU.logging.info({
                "zh_CN": f"页面就绪检测: 白点={white} 相似度={sim:.3f}（稳定阈值 {threshold}）",
                "en_US": f"Page ready check: white={white} similarity={sim:.3f} (stable threshold {threshold})"
            })
        else:
            stable = False
        if white and prev_white and stable:
            ready_rounds += 1
            if ready_rounds >= 2 and is_target():
                return True
        else:
            ready_rounds = 0
        prev = cur
        prev_white = white
    if white and is_target():
        MU.logging.warn({
            "zh_CN": "页面就绪检测超时但 MAGICPOINT 已为白色，视为就绪继续",
            "en_US": "Page settle check timed out but MAGICPOINT is white, treat as ready"
        })
        return True
    return False


def enter_page(click_entry, is_target, *, run_until, click_pos=None, settle=False):
    """Use the upstream loop locally; cloud navigation verifies the destination."""
    from modules.utils.game_env import is_cloud_mode
    if not is_cloud_mode():
        return run_until(click_entry, is_target)
    from modules.AllPage.Page import Page
    changed = False
    if click_pos is not None:
        changed = click_until_screen_change(click_pos)
    elif not run_until(click_entry, is_target):
        return False
    if settle:
        # Preserve the configured wait budget before the final stability check.
        wait_action = (lambda: MU.click(Page.MAGICPOINT)) if changed else click_entry
        run_until(wait_action, is_target)
        return settle_page_after_entry(is_target=is_target)
    return run_until(lambda: MU.click(Page.MAGICPOINT), is_target)


def click_until_screen_change(click_pos, times=9, sleeptime=2.0, threshold=SCREEN_CHANGE_THRESHOLD):
    """
    持续点击 click_pos，直到画面相对首次点击前发生切换级别的大变化。

    每轮都会再点一次（点击未生效时重试；已生效时多余点击落在加载页上无害），
    检测到变化立即返回。加载黑屏页相对基线相似度极低，也会被判为"已切换"，
    页面加载完成由调用方的后续循环等待。

    返回 True=画面已切换（页面已进入，可能仍有弹窗盖着）
         False=尝试 times 次画面仍未变化
    """
    MU.screenshot()
    baseline = MU.get_screenshot_cv_data()
    if baseline is None:
        return False
    for _ in range(times):
        MU.click(click_pos)
        MU.sleep(sleeptime)
        MU.screenshot()
        cur = MU.get_screenshot_cv_data()
        if cur is None:
            continue
        sim = get_similarity(baseline, cur)
        MU.logging.info({
            "zh_CN": f"画面变化检测: 相似度 {sim:.3f}（阈值 {threshold}）",
            "en_US": f"Screen change check: similarity {sim:.3f} (threshold {threshold})"
        })
        if sim < threshold:
            return True
    return False
