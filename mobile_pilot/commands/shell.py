"""通过 driver / adb 在设备上执行 shell 命令 (调试用)。"""

from __future__ import annotations

import json
import shutil
import subprocess
from typing import Any

import click
from rich.console import Console

console = Console()


def _adb(*args: str, timeout: int = 30) -> tuple[int, str, str]:
    if shutil.which("adb") is None:
        return 127, "", "adb not installed"
    try:
        proc = subprocess.run(
            ["adb", *args], capture_output=True, text=True, timeout=timeout
        )
        return proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "", f"adb timeout after {timeout}s"


@click.group(name="shell", help="在设备上执行命令 (adb shell / driver.execute_script)。")
def shell_group() -> None:
    pass


@shell_group.command("adb", help="原样执行 adb 命令 (例如: mp shell adb shell ls /sdcard)。")
@click.argument("args", nargs=-1)
def shell_adb(args: tuple[str, ...]) -> None:
    if not args:
        raise click.ClickException("请提供 adb 参数, 例如: shell adb shell ls /sdcard")
    code, out, err = _adb(*args)
    click.echo(out, nl=False)
    if err:
        click.echo(err, nl=False, err=True)
    if code != 0:
        raise click.ClickException(f"adb exited with {code}")


@shell_group.command("exec", help="在当前 session 中执行 mobile: shell (需 Appium Server 支持)。")
@click.argument("command")
def shell_exec(command: str) -> None:
    from .. import session as sess_mod

    driver = sess_mod.get_cached_driver()
    if driver is None:
        raise click.ClickException("no active session — 请先 mp session start")
    result = driver.execute_script("mobile: shell", {"command": command})
    if isinstance(result, (dict, list)):
        console.print_json(data=result)
    else:
        console.print(str(result))


@shell_group.command("logs", help="通过 adb logcat 抓取最近的日志 (默认过滤 :E)。")
@click.option("-t", "--tag", default=None, help="只显示包含此 tag 的行。")
@click.option("-n", "--lines", default=200, show_default=True, help="最多 N 行。")
def shell_logs(tag: str | None, lines: int) -> None:
    cmd = ["logcat", "-d", "-t", str(lines)]
    if tag:
        cmd += [f"-s", f"{tag}:*"]
    code, out, err = _adb(*cmd)
    click.echo(out)
    if code != 0 and err:
        click.echo(err, err=True)
