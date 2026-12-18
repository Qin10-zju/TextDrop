# TextDrop Compose

[简体中文](README.md) · **English** · [Product site](https://qin10-zju.github.io/TextDrop/en/)

**Use your phone to dictate into Windows.** Pick reusable prompts, add what's specific to this task, and review the draft on your phone. Send it over your local network to the current cursor in an AI chat, editor, or document.

<p align="center">
  <img src="docs/images/draft-en.png" width="228" alt="Phone draft combining dictated context with a review prompt">
  <img src="docs/images/prompts-en.png" width="228" alt="Full-screen prompt picker with frequently used prompts near the bottom">
  <img src="docs/images/categories-en.png" width="228" alt="Prompt categories and the All shortcut at the lower right">
</p>

*Screenshots use sample text and a synthetic prompt library.*

## Why TextDrop Compose

A code review often starts with the same checklist and different context. Leave the AI conversation open on your PC. On your phone, choose a review prompt and dictate which files changed, what might break, and where the reviewer should focus. Review the combined draft, then send it straight to the conversation. The same workflow works for troubleshooting, handoffs, and longer messages.

- **Voice typing and reusable prompts.** Dictate with the phone keyboard you already use. The optional Quicker integration reads your PC's local prompt library. Pick one or more prompts and append them to the draft. Pinned items and the **All** shortcut sit within easy thumb reach.
- **Edit before sending.** Undo the latest prompt insertion or undo a manual clear within eight seconds. A failed send leaves the draft on the phone. Text added while a response is pending stays in the editor.
- **Choose what happens on the PC.** Paste and continue editing, paste and press Enter, replace the current input, or send a standalone Enter. The active Windows app determines what Enter does. Check the target before using Replace because it sends **Ctrl+A**.
- **Protect the Windows clipboard.** After pasting, TextDrop attempts to restore the previous clipboard contents. If you copy something new in the meantime, the newer copy takes precedence. When the clipboard is busy or its formats cannot be safely saved, the draft stays on the phone.

## Quick start

You need a Windows PC, Python 3.11 or later, and a phone on the same local network. Use a phone browser and its keyboard's dictation feature. Voice recognition runs through that keyboard, whose settings determine whether it uses a network service.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m textdrop
```

1. Put the cursor in Notepad on your PC and scan the QR code from the TextDrop window.
2. Dictate or type a short test message and tap **Drop**. The PC receives the text at the cursor.
3. If you already use the Quicker **提示词快捷输入** action, open **Prompts** on the phone. TextDrop shows this button when it finds a usable local library.

The phone browser keeps up to 30 non-empty successful deliveries in its local history. You can restore or delete entries individually. Quicker changes are read from the PC after they are saved. Windows clipboard history and cloud clipboard receive an exclusion marker for temporary delivery content. Third-party clipboard managers may handle it differently.

See the [illustrated walkthrough](https://qin10-zju.github.io/TextDrop/en/) and [build and test guide](docs/development.md) (Chinese).

## Credits and license

TextDrop Compose is maintained by [Qin10-zju](https://github.com/Qin10-zju). It is based on [alone-tree/TextDrop v0.2.0](https://github.com/alone-tree/TextDrop/tree/v0.2.0), starting from commit [849818b](https://github.com/alone-tree/TextDrop/commit/849818ba4cc5d57ea8d8d9be8f6d9d15891f3e70). The desktop icon comes from upstream. The interface draws on the [Apple Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/buttons) and [Apple Design Skill](https://github.com/emilkowalski/skills/blob/main/skills/apple-design/SKILL.md).

Distributed under [GNU AGPLv3](LICENSE), with upstream notices preserved. See the [changelog](CHANGELOG.md) for dated changes. The software is provided without warranty.
