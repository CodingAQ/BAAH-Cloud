class CloudStreamInterruptError(Exception):
    """云游戏恢复失败，保留设备现场并交由任务续跑处理。"""
