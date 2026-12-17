# 构建与验证

使用 Python 3.11 或更高版本，在项目目录创建 `.venv`，安装项目与测试依赖。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e . websocket-client
.\.venv\Scripts\python.exe -m compileall -q src
.\.venv\Scripts\python.exe -B _verify_prompt_panel.py
.\.venv\Scripts\python.exe -B _verify_prompt_refresh.py
.\.venv\Scripts\python.exe -B _verify_draft_clear.py
.\.venv\Scripts\python.exe -B _verify_edge_cleanup.py
```

界面测试使用独立 Edge 配置、合成词库和隔离接口。Windows 作业对象会随测试进程关闭。通过 `_verify_fullscreen.browser()` 启动额外的界面测试，保证调试端口和临时目录相互独立。浏览器模拟触摸可验证布局和焦点，软键盘、中文候选和实际口述请用真机检查。

Windows 下可运行 `.\scripts\build.ps1` 生成一对同版本的 Windows ZIP 与源码 ZIP。对外分发时附上二进制对应的源码、构建脚本和许可声明，按实际打包的 Qt／PySide6 等组件核对各自义务。发布前逐个检查 ZIP 内容，演示使用合成草稿、合成词库，运行配置和手机连接凭证留在使用者的设备上。

手机端「源码与许可」指向此版本的源码标签。发布新版本时同步更新版本号及源码链接，并在公开的 Git 仓库标记该版本。
