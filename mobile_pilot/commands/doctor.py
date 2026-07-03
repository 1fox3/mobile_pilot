"""环境检查 (doctor) 与 Appium 驱动管理。"""

from __future__ import annotations

import shutil
import subprocess
import sys
from typing import Any

import click
from rich.console import Console
from rich.table import Table

console = Console()


def _print_table(title: str, rows: list[tuple[str, str, str]]) -> None:
    table = Table(title=title, show_header=True, header_style="bold magenta")
    table.add_column("Name")
    table.add_column("Status")
    table.add_column("Detail")
    for name, status, detail in rows:
        table.add_row(name, status, detail)
    console.print(table)


@click.group(name="env", help="环境检查与依赖探测。")
def env_group() -> None:
    pass


@env_group.command(name="doctor", help="检查本机 Appium 调试所需的关键工具与版本。")
def doctor_cmd() -> None:
    rows: list[tuple[str, str, str]] = []
    rows.append(_check_command("python", [sys.executable, "--version"]))
    rows.append(_check_command("uv", ["uv", "--version"]))
    rows.append(_check_command("adb", ["adb", "--version"], optional=False))
    rows.append(_check_command("node", ["node", "--version"]))
    rows.append(_check_command("npm", ["npm", "--version"]))
    rows.append(_check_command("appium", ["appium", "--version"]))
    rows.append(_check_command("appium-driver", ["appium", "driver", "list", "--installed"]))
    rows.append(_check_command("ios-deploy", ["ios-deploy", "--version"]))
    rows.append(_check_command("xcrun", ["xcrun", "--version"]))
    _print_table("Environment doctor", rows)


def _check_command(
    name: str, cmd: list[str], optional: bool = True
) -> tuple[str, str, str]:
    if shutil.which(cmd[0]) is None:
        status = "[yellow]missing[/yellow]" if optional else "[red]required[/red]"
        return (name, status, f"{cmd[0]} not on PATH")
    try:
        out = subprocess.run(
            cmd, capture_output=True, text=True, timeout=10, check=False
        )
        first_line = (out.stdout or out.stderr or "").strip().splitlines()
        detail = first_line[0] if first_line else "(no output)"
        return (name, "[green]ok[/green]", detail[:80])
    except Exception as exc:  # noqa: BLE001
        return (name, "[red]error[/red]", str(exc))


# ---- 驱动管理 ---------------------------------------------------------------


@click.group(name="driver", help="管理 Appium 驱动 (install/list)。")
def driver_group() -> None:
    pass


@driver_group.command("list", help="列出已安装的 Appium 驱动。")
def driver_list() -> None:
    code, out, err = _run(["appium", "driver", "list"])
    console.print(out or err or "(no output)")


@driver_group.command("install", help="安装指定驱动, 默认 UiAutomator2。")
@click.argument("name", default="uiautomator2")
def driver_install(name: str) -> None:
    code, out, err = _run(["appium", "driver", "install", name])
    console.print(out or err)
    if code != 0:
        raise click.ClickException(f"driver install failed: {name}")


def _run(cmd: list[str], timeout: int = 300) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout, check=False
        )
        return proc.returncode, proc.stdout, proc.stderr
    except FileNotFoundError:
        return 127, "", f"command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, "", f"timeout after {timeout}s"
