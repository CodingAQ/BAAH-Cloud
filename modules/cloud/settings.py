"""Cloud platform configuration. This module has no device or GUI dependencies."""

cloud2entry = {"CLOUD_JYS": "com.jys/.ui.SplashActivity"}
cloud2stream_activity = {"CLOUD_JYS": "com.haima.cloud.mobile.sdk.ui.activity.CloudPlayActivity"}
cloud2detail_activity = {"CLOUD_JYS": "GameDetailActivity"}
cloud2start_texts = {"CLOUD_JYS": ["开始游戏"]}
cloud2claim_texts = {"CLOUD_JYS": ["签到并领取时长", "签到领时长", "领取时长"]}
cloud2server_limit = {"CLOUD_JYS": ["CN"]}


def get_cloud_platform_config(table, platform, default):
    return table.get(platform, default)


def is_cloud_platform(platform):
    return platform in cloud2entry


def effective_entry(config):
    platform = config.get("RUN_PLATFORM", "LOCAL")
    if platform == "LOCAL":
        return config.get("ACTIVITY_PATH", "")
    if platform not in cloud2entry:
        raise ValueError(f"Unknown cloud platform: {platform}")
    return (config.get("CLOUD_PLATFORM_ENTRY") or "").strip() or cloud2entry[platform]


def validate_server(config):
    platform = config.get("RUN_PLATFORM", "LOCAL")
    if not is_cloud_platform(platform):
        raise ValueError(f"Unknown cloud platform: {platform}")
    allowed = cloud2server_limit.get(platform, [])
    if allowed and config.get("SERVER_TYPE") not in allowed:
        raise ValueError(f"{platform} only supports {'/'.join(allowed)}")
