"""配置加载与默认值。

优先级: 命令行参数 > 配置文件 (configs/*.yaml) > 环境变量 > 内置默认值。
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
    _HAS_YAML = True
except Exception:  # pragma: no cover - PyYAML 可选
    _HAS_YAML = False


DEFAULT_APPIUM_SERVER = "http://127.0.0.1:4723"
DEFAULT_PLATFORM_NAME = "Android"
DEFAULT_AUTOMATION_NAME = "UiAutomator2"
DEFAULT_DEVICE_NAME = "Android Emulator"
DEFAULT_APP_WAIT_ACTIVITY = "*"
DEFAULT_NEW_COMMAND_TIMEOUT = 120


@dataclass
class SessionConfig:
    """单次 Appium Session 的连接/能力配置。"""

    appium_server_url: str = DEFAULT_APPIUM_SERVER
    platform_name: str = os.getenv("MP_PLATFORM_NAME", DEFAULT_PLATFORM_NAME)
    automation_name: str = os.getenv(
        "MP_AUTOMATION_NAME", DEFAULT_AUTOMATION_NAME
    )
    device_name: str = os.getenv("MP_DEVICE_NAME", DEFAULT_DEVICE_NAME)
    platform_version: str = os.getenv("MP_PLATFORM_VERSION", "")
    udid: str = os.getenv("MP_UDID", "")
    app: str = os.getenv("MP_APP", "")
    app_package: str = os.getenv("MP_APP_PACKAGE", "")
    app_activity: str = os.getenv("MP_APP_ACTIVITY", DEFAULT_APP_WAIT_ACTIVITY)
    app_wait_activity: str = os.getenv(
        "MP_APP_WAIT_ACTIVITY", DEFAULT_APP_WAIT_ACTIVITY
    )
    no_reset: bool = os.getenv("MP_NO_RESET", "false").lower() in {"1", "true", "yes"}
    full_reset: bool = os.getenv("MP_FULL_RESET", "false").lower() in {"1", "true", "yes"}
    new_command_timeout: int = int(os.getenv("MP_NEW_COMMAND_TIMEOUT", str(DEFAULT_NEW_COMMAND_TIMEOUT)))
    extras: dict[str, Any] = field(default_factory=dict)

    def to_capabilities(self) -> dict[str, Any]:
        """转成 appium.options 风格的 dict, 再交由 Options 解析。"""
        caps: dict[str, Any] = {
            "platformName": self.platform_name,
            "appium:automationName": self.automation_name,
            "appium:deviceName": self.device_name,
            "appium:newCommandTimeout": self.new_command_timeout,
        }
        if self.platform_version:
            caps["appium:platformVersion"] = self.platform_version
        if self.udid:
            caps["appium:udid"] = self.udid
        if self.app:
            caps["appium:app"] = self.app
        if self.app_package:
            caps["appium:appPackage"] = self.app_package
        if self.app_activity:
            caps["appium:appActivity"] = self.app_activity
        if self.app_wait_activity:
            caps["appium:appWaitActivity"] = self.app_wait_activity
        if self.no_reset:
            caps["appium:noReset"] = True
        if self.full_reset:
            caps["appium:fullReset"] = True
        caps.update(self.extras)
        return caps


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists() or not _HAS_YAML:
        return {}
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return data if isinstance(data, dict) else {}


def load_session_config(
    config_file: str | None = None,
    overrides: dict[str, Any] | None = None,
) -> SessionConfig:
    """从配置文件 + overrides 构造 SessionConfig。

    配置文件示例 (configs/dev.yaml):
        appium_server_url: http://127.0.0.1:4723
        platform_name: Android
        device_name: Pixel_7_API_34
        udid: emulator-5554
        app_package: com.android.settings
    """
    cfg = SessionConfig()
    if config_file:
        data = _load_yaml(Path(config_file))
        if "extras" in data and isinstance(data["extras"], dict):
            cfg.extras.update(data.pop("extras"))
        for key, value in data.items():
            if hasattr(cfg, key):
                setattr(cfg, key, value)
    if overrides:
        for key, value in overrides.items():
            if value is None:
                continue
            if hasattr(cfg, key):
                setattr(cfg, key, value)
            else:
                cfg.extras[key] = value
    return cfg
