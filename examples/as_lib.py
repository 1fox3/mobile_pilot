"""以库方式调用 mobile_pilot 的最小示例 (Python REPL/脚本中)。

使用: ``uv run python examples/as_lib.py``
"""

from __future__ import annotations

import time
from pathlib import Path

from mobile_pilot import config as cfg_mod
from mobile_pilot import driver as drv_mod
from mobile_pilot import session as sess_mod


def main() -> None:
    cfg = cfg_mod.load_session_config(
        "configs/android-sample.yaml",
        overrides={"app_package": "com.android.settings"},
    )
    driver = drv_mod.start_session(cfg)
    sess_mod.set_cached_driver(driver)
    try:
        print("session:", driver.session_id)
        print("window size:", driver.get_window_size())
        driver.save_screenshot("examples/hello.png")
        # 简单点击: 打开 "Apps" 列表 (依赖 emulator 实际 UI, 这里只是演示 API)
        try:
            el = driver.find_element("xpath", "//*[@text='Apps']")
            el.click()
        except Exception as exc:  # noqa: BLE001
            print("[warn] find 'Apps' failed:", exc)
        time.sleep(1.0)
        driver.save_screenshot("examples/after_click.png")
    finally:
        driver.quit()
        sess_mod.clear_cached_driver()


if __name__ == "__main__":
    Path("examples").mkdir(exist_ok=True)
    main()
