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
