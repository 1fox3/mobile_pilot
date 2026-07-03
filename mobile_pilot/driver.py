"""Driver 工厂: 根据平台构建对应的 Appium Options 并启动 Session。"""

from __future__ import annotations

from typing import Any

from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.options.ios import XCUITestOptions

from .config import SessionConfig


def build_options(cfg: SessionConfig) -> Any:
    """根据 platformName 返回对应的 *Options 实例。"""
    name = (cfg.platform_name or "").lower()
    if name == "android":
        options = UiAutomator2Options()
    elif name == "ios":
        options = XCUITestOptions()
    else:
        # 回退: 使用通用 UiAutomator2Options (Android 风格)
        options = UiAutomator2Options()
    options.load_capabilities(cfg.to_capabilities())
    return options


def start_session(cfg: SessionConfig) -> Any:
    """通过 Appium 服务器启动一个 Session 并返回 driver。"""
    options = build_options(cfg)
    return webdriver.Remote(cfg.appium_server_url, options=options)
