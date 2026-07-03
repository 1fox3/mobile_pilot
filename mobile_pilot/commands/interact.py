"""元素查找 / 截图 / 物理交互 (tap/swipe/text)。"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import click
from appium.webdriver.common.appiumby import AppiumBy
from rich.console import Console
from rich.table import Table
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from .. import session as sess_mod

console = Console()


def _require_driver() -> Any:
    driver = sess_mod.get_cached_driver()
    if driver is None:
        raise click.ClickException(
            "no active session — 请先 `mp session start` 后再调用此命令"
        )
    return driver


def _resolve_by(by: str) -> Any:
    mapping = {
        "id": AppiumBy.ID,
        "xpath": AppiumBy.XPATH,
        "accessibility_id": AppiumBy.ACCESSIBILITY_ID,
        "name": AppiumBy.NAME,
        "class": AppiumBy.CLASS_NAME,
        "class_name": AppiumBy.CLASS_NAME,
        "css": AppiumBy.CSS_SELECTOR,
        "css_selector": AppiumBy.CSS_SELECTOR,
        "-android uiautomator": AppiumBy.ANDROID_UIAUTOMATOR,
        "-ios predicate string": AppiumBy.IOS_PREDICATE,
        "-ios class chain": AppiumBy.IOS_CLASS_CHAIN,
    }
    if by not in mapping:
        raise click.ClickException(
            f"unsupported --by {by}; 可选: {', '.join(sorted(mapping))}"
        )
    return mapping[by]


@click.group(name="ui", help="截图、元素查找与物理交互 (tap/swipe/text)。")
def ui_group() -> None:
    pass


# ---- 截图 --------------------------------------------------------------------


@ui_group.command("screenshot", help="截屏并保存到本地。")
@click.option("-o", "--output", default="screenshot.png", show_default=True, help="保存路径。")
def ui_screenshot(output: str) -> None:
    driver = _require_driver()
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    driver.save_screenshot(str(target))
    console.print(f"[green]saved[/green] {target} ({target.stat().st_size} bytes)")


# ---- 元素查找 ----------------------------------------------------------------


@ui_group.command("find", help="查找单个元素并打印其属性。")
@click.option("--by", default="id", show_default=True, help="定位策略。")
@click.option("--value", required=True, help="定位值。")
@click.option("--timeout", default=10, show_default=True, help="等待超时 (秒)。")
@click.option(
    "--attr",
    "attrs",
    multiple=True,
    help="要打印的属性, 可重复 (例如 --attr text --attr resource-id)。",
)
def ui_find(by: str, value: str, timeout: int, attrs: tuple[str, ...]) -> None:
    driver = _require_driver()
    locator = (_resolve_by(by), value)
    try:
        if timeout > 0:
            element = WebDriverWait(driver, timeout).until(
                EC.presence_of_element_located(locator)
            )
        else:
            element = driver.find_element(*locator)
    except (TimeoutException, NoSuchElementException) as exc:
        raise click.ClickException(f"element not found: {exc}") from exc
    wanted = list(attrs) or ["text", "tag_name", "rect"]
    payload: dict[str, Any] = {"found": True, "by": by, "value": value}
    for attr in wanted:
        try:
            if attr == "rect":
                payload["rect"] = element.rect
            elif attr == "size":
                payload["size"] = element.size
            elif attr == "location":
                payload["location"] = element.location
            else:
                payload[attr] = element.get_attribute(attr)
        except Exception as exc:  # noqa: BLE001
            payload[attr] = f"<error: {exc}>"
    console.print_json(data=payload)


@ui_group.command("find-all", help="查找所有匹配元素, 以表格展示。")
@click.option("--by", default="id", show_default=True)
@click.option("--value", required=True)
@click.option("--timeout", default=0, show_default=True, help=">0 时启用显式等待。")
@click.option(
    "--attr",
    "attrs",
    multiple=True,
    default=("text", "resource-id"),
    show_default=True,
    help="要展示的属性。",
)
def ui_find_all(by: str, value: str, timeout: int, attrs: tuple[str, ...]) -> None:
    driver = _require_driver()
    locator = (_resolve_by(by), value)
    if timeout > 0:
        WebDriverWait(driver, timeout).until(EC.presence_of_element_located(locator))
    elements = driver.find_elements(*locator)
    table = Table(title=f"matches: {len(elements)}")
    cols = list(attrs) if attrs else ["text"]
    for col in cols:
        table.add_column(col)
    for el in elements:
        row = []
        for col in cols:
            try:
                row.append(str(el.get_attribute(col) or ""))
            except Exception as exc:  # noqa: BLE001
                row.append(f"<err:{exc}>")
        table.add_row(*row)
    console.print(table)


# ---- 物理交互 ----------------------------------------------------------------


@ui_group.command("tap", help="点击坐标或元素。")
@click.option("--by", default=None, help="若指定则点击元素, 配合 --value。")
@click.option("--value", default=None, help="元素定位值。")
@click.option("--x", type=int, default=None, help="点击 X 坐标。")
@click.option("--y", type=int, default=None, help="点击 Y 坐标。")
def ui_tap(by: str | None, value: str | None, x: int | None, y: int | None) -> None:
    driver = _require_driver()
    if by and value:
        el = driver.find_element(_resolve_by(by), value)
        el.click()
        console.print(f"[green]tapped element[/green] {by}={value}")
        return
    if x is None or y is None:
        raise click.ClickException("需要提供 (--by/--value) 或 (--x/--y)")
    driver.tap([(x, y)])
    console.print(f"[green]tapped[/green] ({x},{y})")


@ui_group.command("swipe", help="从一个坐标滑动到另一个坐标。")
@click.option("--x1", required=True, type=int)
@click.option("--y1", required=True, type=int)
@click.option("--x2", required=True, type=int)
@click.option("--y2", required=True, type=int)
@click.option("--duration", default=400, show_default=True, help="毫秒。")
def ui_swipe(x1: int, y1: int, x2: int, y2: int, duration: int) -> None:
    driver = _require_driver()
    driver.swipe(x1, y1, x2, y2, duration)
    console.print(f"[green]swiped[/green] ({x1},{y1}) -> ({x2},{y2})")


@ui_group.command("text", help="向当前焦点元素输入文本。")
@click.argument("text")
def ui_text(text: str) -> None:
    driver = _require_driver()
    try:
        active = driver.switch_to.active_element
        active.send_keys(text)
    except Exception:
        # 回退方案: 直接调用 driver.keyboard (若可用)
        driver.keyboard.send_keys(text)
    console.print(f"[green]typed[/green] {text!r}")


@ui_group.command("back", help="按下返回键 (Android KEYCODE_BACK)。")
def ui_back() -> None:
    driver = _require_driver()
    driver.press_keycode(4) if hasattr(driver, "press_keycode") else driver.back()
    console.print("[green]back[/green]")


@ui_group.command("wait", help="等待 N 秒或等待某元素出现。")
@click.option("--seconds", type=float, default=None, help="睡眠秒数。")
@click.option("--by", default=None, help="等待该定位的元素出现。")
@click.option("--value", default=None)
@click.option("--timeout", default=10, show_default=True, help="显式等待超时 (秒)。")
def ui_wait(seconds: float | None, by: str | None, value: str | None, timeout: int) -> None:
    if seconds is not None and seconds >= 0:
        time.sleep(seconds)
        console.print(f"[green]slept[/green] {seconds}s")
        return
    if not (by and value):
        raise click.ClickException("必须指定 --seconds 或 --by/--value")
    driver = _require_driver()
    WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((_resolve_by(by), value))
    )
    console.print(f"[green]appeared[/green] {by}={value}")
