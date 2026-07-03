"""Click CLI 入口: 聚合所有子命令, 并提供 ``mp`` / ``mobile-pilot`` 两个命令名。"""

from __future__ import annotations

import sys
from typing import NoReturn

import click

from . import __version__
from .commands import (
    app as app_cmds,
    device as device_cmds,
    doctor as doctor_cmds,
    inspector as inspector_cmds,
    interact as interact_cmds,
    session_cmds,
    shell as shell_cmds,
)


# ---- 顶层 group -------------------------------------------------------------


@click.group(
    name="mobile-pilot",
    help="mobile_pilot: 通用 Appium 手机调试 CLI (基于 click + Appium Python Client)。",
    context_settings={"help_option_names": ["-h", "--help"]},
)
@click.version_option(__version__, prog_name="mobile-pilot")
def cli_root() -> None:
    pass


# 显式注册子 group, 让 ``mp --help`` 时能立刻看到完整命令树
cli_root.add_command(doctor_cmds.env_group)
cli_root.add_command(doctor_cmds.driver_group)
cli_root.add_command(device_cmds.device_group)
cli_root.add_command(session_cmds.session_group)
cli_root.add_command(interact_cmds.ui_group)
cli_root.add_command(app_cmds.app_group)
cli_root.add_command(shell_cmds.shell_group)
cli_root.add_command(inspector_cmds.inspector_group)


def main() -> NoReturn:
    """Console-script entrypoint (在 pyproject.toml 中注册为 mobile-pilot / mp)。"""
    try:
        cli_root(standalone_mode=True)
    except click.ClickException as exc:
        click.echo(f"[error] {exc.message}", err=True)
        sys.exit(exc.exit_code)
    except click.exceptions.Abort:
        click.echo("aborted", err=True)
        sys.exit(1)
    except KeyboardInterrupt:
        click.echo("interrupted", err=True)
        sys.exit(130)
    sys.exit(0)


if __name__ == "__main__":  # pragma: no cover
    main()
