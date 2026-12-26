# TextDrop Compose

**简体中文** · [English](README.en.md) · [项目官网](https://qin10-zju.github.io/TextDrop/)

**把手机变成 Windows 的口述输入端，投递到当前光标。**<br>
**Dictate on your phone and send the text to the active cursor in Windows.**

从 Quicker 提示词库快速选取一条或多条，和这次口述拼成一稿。电脑留在当前会话、文档或编辑器，手机上检查完再投递。<br>
Pick one or more prompts from your Quicker library and combine them with what you dictate. Review the draft on your phone while your PC stays in the same conversation, document, or editor.

同一局域网内，手机扫电脑上的二维码就能开始。<br>
Scan the QR code on your PC from a phone on the same local network.

**[下载 Windows 便携版 · Download for Windows](https://github.com/Qin10-zju/TextDrop/releases/latest)** · [中文场景演示](https://qin10-zju.github.io/TextDrop/) · [English walkthrough](https://qin10-zju.github.io/TextDrop/en/)

<p align="center">
  <img src="docs/images/draft.png" width="228" alt="审查提示词与本次口述合成的手机草稿，下方是投递并发送">
  <img src="docs/images/prompts.png" width="228" alt="全屏提示词列表、底部常用区和右下悬浮按钮">
  <img src="docs/images/categories.png" width="228" alt="两列分类和固定在菜单右下的全部入口">
</p>

*截图使用演示文案与合成提示词。 Screenshots use sample text and prompts.*

## 第一次使用

1. 从 [Releases](https://github.com/Qin10-zju/TextDrop/releases/latest) 下载以 `-windows.zip` 结尾的包，完整解压并运行 `TextDrop\TextDrop.exe`。无需安装 Python。升级请先退出旧版。
2. 让两台设备连到同一个可信局域网。用手机浏览器扫电脑窗口的二维码，再在电脑记事本里点一下。
3. 在手机上口述一句，点「投递」。没有 Quicker 时，把电脑端「手机提示词」切到「仅共享示例」，就能试用三条模板。

二维码和链接可控制电脑输入，请勿转发。默认 HTTP 未加密。默认允许已连接手机读取本机 Quicker 有效词库，电脑端可关闭共享或切换到示例。可开启临时会话，每次启动重新扫码。详见 [连接与隐私](docs/usage.md)。

<details><summary>查看 Windows 窗口和多选预览</summary>

<img src="docs/images/desktop.png" width="580" alt="桌面端连接设置与共享范围"> <img src="docs/images/review.png" width="184" alt="多选后检查两条提示词再追加">

图中的演示二维码指向本仓库。请扫描自己电脑上的程序窗口。

</details>

## 为什么做 TextDrop Compose

### 电脑上正在聊天，手机更适合说长句

在 Windows 上点进会话框，在手机上直接用系统输入法口述。检查完后，右手拇指够得到底部的「投递并发送」。如果想先在电脑上检查格式、加链接或补一段代码，选「投递」，看完后可以从手机单独按电脑 Enter。

手机键盘弹起时工具栏随之上移。电脑方向键、Tab 和 Del 收进一排可展开的面板，主页面留给草稿和最常用的操作。清空草稿只作用于手机正文。手滑时，原按钮会临时变成「撤销清空」，8 秒内可以恢复全文和选区。

### 反复写代码审查、排障或交接说明

如果你在 Windows 上使用 Quicker 的「提示词快捷输入」动作，可以在手机直接打开全屏提示词面板。比如先选「代码审查」，再口述改动范围和希望重点检查的地方，最后把完整草稿投递到电脑上的 AI 会话框。

- Quicker 里的置顶条目集中在面板下方，单手就能够到。可以折叠常用区，为长列表腾出空间。
- 分类随 Quicker 本机顺序排列。筛选后右下角出现「全部」，一点回到完整列表。分类菜单内也有固定的「全部」入口。
- 点中提示词只会把它追加到当前手机草稿末尾。选错时点「撤销追加」，最近一次追加可移除，随后补写的内容可以保留。
- Quicker 在电脑上保存修改后，手机面板会检查并刷新。打开分类、词库暂时读不到、按住条目时恰好刷新，都按各自情况处理，尽量保持浏览位置和已写的草稿。
- 在常用区或分类菜单点「多选」，跨分类挑选并查看全文，按选择顺序整组追加。撤销可以移除整组，遇到 `{{项目名}}` 等模板空位时可逐个定位。
- 手机首页只检查词库状态和版本，打开面板才取正文。取消重开时会尝试恢复刚才的位置。

Quicker 是可选项，内置示例可以独立使用。另参见 [提示词使用说明](docs/usage.md#提示词来自哪里)。

### 电脑剪贴板正在留着下一步要用的东西

你刚在电脑上复制了一张图、一段带格式的文字或文件列表，接着想从手机发一段话。TextDrop 会临时借用 Windows 剪贴板执行粘贴，并尝试在目标应用取到文字后恢复先前的内容。如果这段时间你又复制了别的东西，新复制的内容优先。剪贴板正忙或遇到无法备份的格式时，手机会提示并保留草稿。第三方剪贴板管理器的记录行为由其自身决定。

### 还没发送的电脑草稿需要重写

已在电脑输入框里打了半段，可以在手机改好，再用「替换」把当前输入框的内容整体换掉。展开箭头还有「替换并发送」。替换会模拟 **Ctrl+A**，使用前先确认电脑焦点在想修改的输入框内。

| 手机操作 | 电脑端动作 |
| --- | --- |
| 投递 | 粘贴到当前光标，留在电脑上继续编辑 |
| 投递并发送 | 粘贴后按 Enter |
| 替换 | 手机草稿有文字时，全选电脑当前输入后粘贴 |
| 替换并发送 | 有草稿时全选、粘贴，再按 Enter |
| Enter | 单独按一次电脑 Enter |

电脑应用决定 Enter 代表提交还是换行。电脑按键在投递中暂时停用。无法确认投递结果时手机保留草稿，请先检查电脑再决定是否重试。请求期间补写的新内容也会保留。常用的已投递文本可以从同一浏览器站点保存的最近 30 条「输入记录」中找回或删除。可关闭保存或清空记录，取回记录覆盖原稿后 8 秒内可撤销。

## 从源码开始

需要 Windows、Python 3.11 或更新版本，以及一台与电脑连接同一局域网的手机。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m textdrop
```

安装上述依赖后，也可双击 `run.bat` 启动。用手机扫桌面窗口的二维码，先在电脑记事本里做一次短句投递，确认焦点和 Enter 的行为。更多见 [使用说明](docs/usage.md) 和 [构建与验证](docs/development.md)。

## 来源与许可

TextDrop Compose 源自 [alone-tree/TextDrop v0.2.0](https://github.com/alone-tree/TextDrop/tree/v0.2.0)，基线为 [`849818b`](https://github.com/alone-tree/TextDrop/commit/849818ba4cc5d57ea8d8d9be8f6d9d15891f3e70)。感谢原作者与上游贡献者。本分支由 [Qin10-zju](https://github.com/Qin10-zju) 整理，修改与日期见 [更新记录](CHANGELOG.md)，沿用 [GNU AGPLv3](LICENSE) 并保留源文件中的许可声明。软件按许可证条款提供，无担保。

界面材质与控件设计参考了 [Apple Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/buttons) 和 [Apple Design Skill](https://github.com/emilkowalski/skills/blob/main/skills/apple-design/SKILL.md)。桌面应用图标沿用上游资源。Quicker 是可选的本机词库来源。
