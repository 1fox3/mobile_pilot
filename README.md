# mobile_pilot

> 通用 Appium 手机调试 CLI (基于 `click` + `appium-python-client`)。

`mobile_pilot` 把日常的手机端调试动作打包成 shell 命令, 让你在不写代码的前提下完成:

- 环境/驱动/设备的健康检查 (`mp env doctor`, `mp driver list`, `mp device list`)
- Session 生命周期 (`mp session start/status/quit`)
- 截图、定位元素、物理交互 (`mp ui screenshot/find/tap/swipe/text/back/wait`)
- 应用启动/停止/当前焦点 (`mp app start/stop/current/list`)
- 设备 shell / logcat (`mp shell adb/exec/logs`)
- 页面结构 (`mp inspector source/window/activity`)

> 命令短名 `mp` 是 `mobile-pilot` 的别名 (`pyproject.toml` 注册)。

---

## 安装 (使用 uv)

```bash
cd mobile_pilot
uv sync                              # 安装所有依赖到 .venv
uv run mp --version
uv run mp env doctor                 # 看一下本机环境是否齐备
```

如果你打算全局调用 `mp`:

```bash
uv tool install mobile-pilot
# 或在开发模式下:
uv pip install -e .
```

## 快速开始

```bash
# 1. 启动 Appium Server (另开一个终端)
appium

# 2. 让设备就绪
uv run mp device wait
uv run mp device list

# 3. 启动 Session (使用示例配置)
uv run mp session start -c configs/android-sample.yaml

# 4. 抓一张屏幕
uv run mp ui screenshot -o .screenshots/01.png

# 5. 找元素 + 点击
uv run mp ui find --by id --value com.android.settings:id/search_bar
uv run mp ui tap --x 540 --y 1920

# 6. 启动一个 app
uv run mp app start -p com.android.settings

# 7. 关闭 Session
uv run mp session quit
```

## 配置

`configs/android-sample.yaml` 是一个最小可工作的例子。 你可以:

- 直接在命令行上覆盖 (`--platform / --udid / --package ...`)
- 写自己的 yaml 并通过 `-c path/to.yaml` 加载
- 设置环境变量 (`MP_PLATFORM_NAME`, `MP_UDID`, `MP_APP`, ...)

支持的字段定义见 `mobile_pilot/config.py::SessionConfig`。

## 复用 Session

- 默认: `mp` 进程内的 driver 会被缓存, 同一进程调用多个 `mp ui ...` 会复用它
- 想强制每次新建 session? `export MP_NO_REUSE=1`
- 跨进程复用: 当前不直接支持, 因为每个进程都是独立 driver 实例; 推荐在多步骤调试时放进一个 shell 脚本里。

## 项目结构

```
mobile_pilot/
├── mobile_pilot/
│   ├── __init__.py
│   ├── cli.py             # 顶层 click group
│   ├── config.py          # SessionConfig + 配置加载
│   ├── driver.py          # 构建 Appium Options / 启动 Session
│   ├── session.py         # 进程内 driver 缓存 (thread-local)
│   └── commands/
│       ├── doctor.py      # mp env doctor / mp driver ...
│       ├── device.py      # mp device ...
│       ├── session_cmds.py
│       ├── interact.py    # mp ui ...
│       ├── app.py         # mp app ...
│       ├── shell.py       # mp shell ...
│       └── inspector.py   # mp inspector ...
├── configs/
│   ├── android-sample.yaml
│   └── ios-sample.yaml
├── examples/
│   └── as_lib.py          # 直接 import mobile_pilot 的用法
├── pyproject.toml
└── README.md
```

## 常见问题

- **`adb: command not found`** — 装一下 Android Platform Tools, 或把 `adb` 加到 `PATH`。
- **iOS 调试需要 macOS + Xcode** — `mp env doctor` 会告诉你缺什么。
- **没有可用设备** — 真机: 打开 USB 调试; 模拟器: 启动 emulator 之后再跑 `mp device wait`。

## License

MIT (建议, 待补充 LICENSE 文件)。
