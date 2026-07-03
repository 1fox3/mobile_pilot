"""Session 生命周期: start / status / quit。

设计上 ``start`` 会建立一次 driver, ``status`` / ``screenshot`` / ``find`` 等
会复用本进程内的 driver; ``quit`` 显式关闭。 如需断开重连可使用 ``MP_NO_REUSE``。
"""

from __future__ import annotations

from typing import Any

import click
from rich.console import Console

from .. import config as cfg_mod
from .. import driver as drv_mod
from .. import session as sess_mod

console = Console()


@click.group(name="session", help="管理 Appium Session (start/status/quit)。")
def session_group() -> None:
    pass


@session_group.command("start", help="启动一个 Appium Session。")
@click.option("--server", default=None, help="Appium server URL。")
@click.option("-c", "--config", "config_file", default=None, help="YAML 配置文件。")
@click.option("--platform", default=None, help="platformName (默认 Android)。")
@click.option("--automation", default=None, help="automationName (默认 UiAutomator2)。")
@click.option("--device", "device_name", default=None, help="deviceName。")
@click.option("--udid", default=None, help="设备 serial/udid。")
@click.option("--app", default=None, help="app 路径 (apk/ipa/zip)。")
@click.option("--package", "app_package", default=None, help="appPackage。")
@click.option("--activity", "app_activity", default=None, help="appActivity。")
@click.option("--no-reset/--reset", "no_reset", default=None, help="是否保留 session 数据。")
def session_start(
    server: str | None,
    config_file: str | None,
    platform: str | None,
    automation: str | None,
    device_name: str | None,
    udid: str | None,
    app: str | None,
    app_package: str | None,
    app_activity: str | None,
    no_reset: bool | None,
) -> None:
    if sess_mod.get_cached_driver() is not None and not sess_mod.env_no_session_pickup():
        console.print("[yellow]已有可用 Session; 如需重启请先 quit 或设置 MP_NO_REUSE=1[/yellow]")
        return
    overrides: dict[str, Any] = {
        "appium_server_url": server,
        "platform_name": platform,
        "automation_name": automation,
        "device_name": device_name,
        "udid": udid,
        "app": app,
        "app_package": app_package,
        "app_activity": app_activity,
    }
    if no_reset is not None:
        overrides["no_reset"] = no_reset
    cfg = cfg_mod.load_session_config(config_file, overrides)
    driver = drv_mod.start_session(cfg)
    sess_mod.set_cached_driver(driver)
    console.print(
        f"[green]session started[/green] id={driver.session_id} "
        f"server={cfg.appium_server_url} platform={cfg.platform_name}"
    )


@session_group.command("status", help="查看当前 Session 信息。")
def session_status() -> None:
    driver = sess_mod.get_cached_driver()
    if driver is None:
        console.print("[yellow]当前进程内没有 active session; 调用 `mp session start` 启动。[/yellow]")
        return
    caps = {}
    try:
        caps = driver.capabilities
    except Exception as exc:  # noqa: BLE001
        caps = {"_error": str(exc)}
    console.print_json(
        data={"sessionId": driver.session_id, "platformName": caps.get("platformName")}
    )


@session_group.command("quit", help="关闭当前 Session。")
def session_quit() -> None:
    driver = sess_mod.get_cached_driver()
    if driver is None:
        console.print("[yellow]no active session[/yellow]")
        return
    try:
        driver.quit()
        console.print("[green]session closed[/green]")
    finally:
        sess_mod.clear_cached_driver()
