"""复用命令之间的 driver session。

``mobile-pilot`` 默认不维护一个"全局长连接",但当用户连续调用
``mp start`` 之后再 ``mp screenshot`` 时,后者需要复用前者的 driver。

策略: 通过状态文件 (``.mp-session.json``) 记录最近一次 session 的
``sessionId`` 与 ``appium_server_url``;新启动的 driver 实例会作为
``ThreadLocal`` 缓存在模块级变量里供同一进程使用。
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any

_STATE_PATH = Path.cwd() / ".mp-session.json"
_state_lock = threading.Lock()
_tls = threading.local()


def get_cached_driver() -> Any | None:
    """返回当前进程内缓存的 driver (如存在)。"""
    return getattr(_tls, "driver", None)


def set_cached_driver(driver: Any) -> None:
    _tls.driver = driver
    session_id = None
    try:
        session_id = driver.session_id
    except Exception:
        session_id = None
    with _state_lock:
        if session_id:
            _STATE_PATH.write_text(
                json.dumps(
                    {
                        "sessionId": session_id,
                        "server": getattr(driver, "_url", None),
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )


def clear_cached_driver() -> None:
    _tls.driver = None
    with _state_lock:
        if _STATE_PATH.exists():
            try:
                _STATE_PATH.unlink()
            except OSError:
                pass


def get_remote_command_executor_url(driver: Any) -> str | None:
    """尝试从 driver 中提取 remote command executor 的 URL。"""
    for attr in ("command_executor", "_url"):
        target = getattr(driver, attr, None)
        url = getattr(target, "url", None) if target is not None else None
        if url:
            return url
    return None


def env_no_session_pickup() -> bool:
    """环境变量: 强制每次都新建 Session, 不复用。"""
    return os.getenv("MP_NO_REUSE", "false").lower() in {"1", "true", "yes"}
