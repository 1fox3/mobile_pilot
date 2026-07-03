"""App 启动 / 状态 / 列表 (Android 优先, iOS 给出友好提示)。"""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from typing import Any

import click
from rich.console import Console

console = Console()


def _adb(*args: str, timeout: int = 15) -> tuple[int, str, str]:
    if shutil.which("adb") is None:
        return 127, "", "adb not installed"
    try:
        proc = subprocess.run(
            ["adb", *args], capture_output=True, text=True, timeout=timeout
        )
        return proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "", f"adb timeout after {timeout}s"


def _driver_or_adb() -> Any:
    """优先用当前 driver 提供的 mobile: * 命令; 否则回退 adb shell。"""
    from .. import session as sess_mod

    return sess_mod.get_cached_driver()


@click.group(name="app", help="管理应用: 启动/停止/当前/列表 (Android)。")
def app_group() -> None:
    pass


@app_group.command("start", help="启动指定 package / activity (默认主 Activity)。")
@click.option("-p", "--package", required=True, help="appPackage。")
@click.option("-a", "--activity", default=None, help="appActivity, 默认由 package 推断 main。")
def app_start(package: str, activity: str | None) -> None:
    driver = _driver_or_adb()
    if driver is not None and hasattr(driver, "activate_app"):
        driver.activate_app(package)
        console.print(f"[green]activated[/green] {package}")
        return
    # adb 兜底
    if not activity:
        code, activity, err = _adb("shell", "cmd", "package", "resolve-activity", "--brief", package)
        if code != 0:
            raise click.ClickException(err or "无法解析 main activity")
        activity = activity.strip().splitlines()[-1].split("/", 1)[-1]
    code, out, err = _adb(
        "shell", "am", "start", "-n", f"{package}/{activity}"
    )
    if code != 0:
        raise click.ClickException(err or out or "am start failed")
    console.print(f"[green]started[/green] {package}/{activity}")


@app_group.command("stop", help="强制停止指定 app。")
@click.option("-p", "--package", required=True)
def app_stop(package: str) -> None:
    driver = _driver_or_adb()
    if driver is not None and hasattr(driver, "terminate_app"):
        driver.terminate_app(package)
        console.print(f"[green]terminated[/green] {package}")
        return
    code, out, err = _adb("shell", "am", "force-stop", package)
    if code != 0:
        raise click.ClickException(err or "am force-stop failed")
    console.print(f"[green]force-stopped[/green] {package}")


@app_group.command("current", help="打印当前焦点 app/activity。")
def app_current() -> None:
    driver = _driver_or_adb()
    if driver is not None and hasattr(driver, "current_package"):
        info = {
            "package": driver.current_package,
            "activity": driver.current_activity,
        }
        console.print_json(data=info)
        return
    code, out, err = _adb("shell", "dumpsys", "window", "windows")
    if code != 0:
        raise click.ClickException(err or "dumpsys failed")
    focus_line = next(
        (l.strip() for l in out.splitlines() if "mCurrentFocus" in l), ""
    )
    console.print(focus_line or "(no current focus)")


@app_group.command("list", help="列出已安装的第三方 app package。")
@click.option("--system/--user", "include_system", default=False, show_default=True)
def app_list(include_system: bool) -> None:
    code, out, err = _adb("shell", "pm", "list", "packages", "-3" if not include_system else "")
    if code != 0:
        raise click.ClickException(err or "pm list failed")
    pkgs = [line.replace("package:", "").strip() for line in out.splitlines() if line.startswith("package:")]
    for p in pkgs:
        console.print(p)
    console.print(f"-- {len(pkgs)} packages")
