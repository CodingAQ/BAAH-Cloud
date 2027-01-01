from nicegui import ui
from modules.cloud.settings import cloud2entry, cloud2server_limit

def set_cloud_settings(config):
    # ============ 游戏运行平台（本地 / 云游戏平台） ============
    def set_run_platform(platform_name):
        config.userconfigdict['RUN_PLATFORM'] = platform_name
        # 切换云平台时自动预填入口activity（不覆盖用户对其他平台入口的手动修改）
        if platform_name in cloud2entry and config.userconfigdict.get('CLOUD_PLATFORM_ENTRY') != cloud2entry[platform_name]:
            config.userconfigdict['CLOUD_PLATFORM_ENTRY'] = cloud2entry[platform_name]

    with ui.card():
        ui.label(config.get_text("config_run_platform")).style('font-size: large')
        # 平台选项动态生成：LOCAL + 所有已注册的云平台（i18n key 约定 config_run_platform_{平台小写}）
        platform_options = {"LOCAL": config.get_text("config_run_platform_local")}
        for _p in cloud2entry.keys():
            platform_options[_p] = config.get_text(f"config_run_platform_{_p.lower()}")
        ui.radio(platform_options,
            value=config.userconfigdict['RUN_PLATFORM'], on_change=lambda a:set_run_platform(a.value)).props('inline')
        # 云游戏模式子选项
        with ui.column().bind_visibility_from(config.userconfigdict, "RUN_PLATFORM", lambda v: str(v).startswith("CLOUD_")):
            ui.input(config.get_text("config_cloud_entry")).bind_value(config.userconfigdict, 'CLOUD_PLATFORM_ENTRY').style('width: 420px')
            ui.input(config.get_text("config_cloud_game_name")).bind_value(config.userconfigdict, 'CLOUD_GAME_NAME').style('width: 420px')
            ui.number(config.get_text("config_cloud_stream_timeout"), min=60, precision=0, step=10).bind_value(config.userconfigdict, "CLOUD_STREAM_TIMEOUT", forward=lambda x: int(x)).style("width: 240px")
            ui.number(config.get_text("config_cloud_recovery_times"), min=1, max=10, precision=0, step=1).bind_value(config.userconfigdict, "CLOUD_RECOVERY_MAX_TIMES", forward=lambda x: int(x)).style("width: 240px")
            for platform, servers in cloud2server_limit.items():
                if servers == ["CN"]:
                    ui.label(config.get_text("cloud_notice_cn_only")).style('color: red; font-size: medium')                        .bind_visibility_from(config.userconfigdict, "RUN_PLATFORM", lambda v, p=platform: v == p and config.userconfigdict.get("SERVER_TYPE") != "CN")
            ui.label(config.get_text("cloud_notice_update_invalid")).style('color: orange; font-size: medium')
