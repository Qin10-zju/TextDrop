# 构建与验证

Windows 下使用 Python 3.11 或更新版本。安装后使用 Edge 独立测试配置。完整回归用合成输入，不向日常桌面发键。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e . websocket-client
.\.venv\Scripts\python.exe -m compileall -q src
.\.venv\Scripts\python.exe -B _verify_all.py
.\scripts\build.ps1
```

- 投递、配置、桌面、剪贴板和 Edge 进程组检查与移动端回归都在 `_verify_all.py` 中。Win32 剪贴板回归单独创建不可交互的窗口站，隔离失败时中止。界面测试通过 `_verify_fullscreen.browser()` 启动独立 Edge 进程组，关闭时清理所属测试进程与配置。全屏和按钮测试由总入口提供回环模拟服务。
- 原生输入法、安卓 Edge 键盘、口述最后一个字与手势需要真机复核。用空白记事本单独测试光标和 Enter。对照接收、恢复、连续操作、横竖屏和断网恢复，勿对生产窗口发测试文字。
- 版本号在 pyproject.toml 与 src/textdrop/__init__.py 同步。发布前检查同版本标签和产物是否已存在。脚本从临时快照冻结应用，产出 Windows ZIP、对应源码 ZIP、SHA256SUMS.txt。版本号、标签、手机「源码与许可」须指向同一发布代码。
- 在全新目录解压整包启动，复核页面、示例词库和退出。重新解压源码包并核对验证脚本和资源，检查压缩包没有连接凭证、个人词库、缓存、构建目录或本地配置。
- 对外分发时附上对应源码、许可与第三方说明。Qt、PySide6 和 Shiboken 的上游源代码位置及替换方式见 [依赖说明](THIRD_PARTY.md)。

## Rebuild and test on Windows

Run the PowerShell commands above with Python 3.11+ and Edge installed. The test runner uses isolated Edge profiles, a loopback service, a private clipboard station and synthetic data. Check dictation, focus and hardware keyboard behavior on real devices separately. The build script stages the source once, then produces the Windows and matching source ZIPs plus SHA-256 checksums. Keep all three together. See [dependency sources](THIRD_PARTY.md).
