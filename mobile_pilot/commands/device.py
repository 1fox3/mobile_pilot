"""设备/模拟器命令: 列出 adb 设备、获取设备信息。"""

from __future__ import annotations

import json
import shutil
import subprocess
from typing import Any

import click
from rich.console import Console
from rich.table import Table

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


@click.group(name="device", help="查看/管理已连接的真机与模拟器。")
def device_group() -> None:
    pass


@device_group.command("list", help="列出 adb 设备 (含状态)。")
def device_list() -> None:
    code, out, err = _adb("devices", "-l")
    if code != 0:
        raise click.ClickException(err or "adb devices failed")
    rows: list[tuple[str, str, str]] = []
    for line in out.splitlines()[1:]:
        if not line.strip():
            continue
        parts = line.split()
        serial = parts[0] if parts else ""
        state = parts[1] if len(parts) > 1 else ""
        extra = " ".join(parts[2:]) if len(parts) > 2 else ""
        rows.append((serial, state, extra))
    table = Table(title="adb devices", show_header=True, header_style="bold magenta")
    table.add_column("Serial")
    table.add_column("State")
    table.add_column("Detail")
    for r in rows:
        table.add_row(*r)
    console.print(table)


@device_group.command("info", help="获取指定设备的属性 (默认当前唯一设备)。")
@click.option("-s", "--serial", default=None, help="目标设备 serial。")
def device_info(serial: str | None) -> None:
    target = ["-s", serial] if serial else []
    code, out, err = _adb(*target, "shell", "getprop", "ro.product.model")
    if code != 0:
        raise click.ClickException(err or "adb shell failed")
    info: dict[str, str] = {"model": out.strip()}
    for prop in (
        "ro.build.version.release",
        "ro.build.version.sdk",
        "ro.product.cpu.abi",
        "ro.product.manufacturer",
    ):
        _, value, _ = _adb(*target, "shell", "getprop", prop)
        info[prop.split(".")[-1]] = value.strip()
    console.print_json(data=info)


@device_group.command("wait", help="等待至少一台 adb device 进入 device 状态。")
@click.option("--timeout", default=30, show_default=True, help="超时秒数。")
def device_wait(timeout: int) -> None:
    import time

    deadline = time.time() + timeout
    while time.time() < deadline:
        _, out, _ = _adb("get-state")
        if out.strip() == "device":
            console.print(f"[green]device ready[/green]: {out.strip()}")
            return
        time.sleep(1)
    raise click.ClickException(f"no device ready within {timeout}s")
