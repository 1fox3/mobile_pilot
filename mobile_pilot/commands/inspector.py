"""页面结构/源码导出: page source / window size / orientation。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import click
from rich.console import Console

from .. import session as sess_mod

console = Console()


def _require_driver() -> Any:
    driver = sess_mod.get_cached_driver()
    if driver is None:
        raise click.ClickException("no active session — 请先 `mp session start`")
    return driver


@click.group(name="inspector", help="导出页面 source、窗口尺寸、当前方向。")
def inspector_group() -> None:
    pass


@inspector_group.command("source", help="导出当前页面 XML (Appium page source)。")
@click.option("-o", "--output", default="page.xml", show_default=True, help="保存路径。")
def inspector_source(output: str) -> None:
    driver = _require_driver()
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(driver.page_source, encoding="utf-8")
    console.print(f"[green]saved[/green] {target} ({target.stat().st_size} bytes)")


@inspector_group.command("window", help="打印窗口尺寸与方向。")
def inspector_window() -> None:
    driver = _require_driver()
    info = {
        "size": driver.get_window_size(),
        "orientation": driver.orientation,
    }
    console.print_json(data=info)


@inspector_group.command("activity", help="Android: dump 当前 activity 的组件结构 (轻量)。")
def inspector_activity() -> None:
    driver = _require_driver()
    if not hasattr(driver, "current_activity"):
        raise click.ClickException("此 driver 平台未提供 current_activity")
    console.print_json(
        data={
            "package": driver.current_package,
            "activity": driver.current_activity,
        }
    )
