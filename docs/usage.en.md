# From a spoken sentence to a reusable prompt

[简体中文](usage.md) · [Overview](../README.en.md)

## First connection

1. Use a trusted local network shared by your PC and phone. Quit older versions. Extract the entire Windows ZIP to a new folder. Run `TextDrop\TextDrop.exe` and keep `_internal`, notices and instructions alongside it.
2. Scan the code displayed by your own PC with your phone browser. Click inside a blank Notepad document on Windows.
3. Tap the phone draft. Use the dictation key on your existing keyboard and say “Check the sign-in flow tomorrow.” Tap **Drop**. The text should appear in Notepad.
4. Try **Drop & Send** in that test document. It presses Enter after pasting. Check whether your chat app interprets Enter as submit or a line break.

<img src="images/desktop-en.png" width="706" alt="Desktop connection settings and sample prompts">

The screenshot uses a sample address. Its QR code points to the project homepage. Scan your own app window to connect.

## Choose what the phone can read

- **Share Quicker library** is the default. It reads saved, active prompts, categories and pins from the current local Quicker profile for the 提示词快捷输入 action. Make changes and sync in Quicker. TextDrop reads that library on this PC. Connected phones can request all active prompts.
- **Share samples only** supplies three examples for reviews, troubleshooting and handoffs. It works without Quicker and does not load the private library.
- **Sharing off** keeps delivery and PC keys available. The PC rejects prompt reads. Connected pages clear their list on the next check. This cannot remotely erase drafts, history or copies on offline devices.

The phone checks availability and version on entry. It fetches prompt bodies the first time you open Prompts. A visible page checks roughly every five seconds and again on return. A failed refresh can leave a labeled older copy for the same profile. An unverified profile clears the old list. Reload the phone page after changing desktop language, saving your draft first.

## Combine prompts

Dictate “I changed sign-in. Focus on expired codes.” Tap a prompt to append it and return to your draft. You can keep dictating. Only a delivery action sends the draft to Windows.

For a longer checklist, tap **Select** near the pinned list or in the category menu. Pick items in order across categories. Use **Review** to read the full text or remove an item. **Add** appends the group. Undo removes the latest insertion and keeps text you added afterwards. Editing the inserted passage can disable Undo to protect your work.

<img src="images/prompts-en.png" width="218" alt="Pinned prompts"> <img src="images/categories-en.png" width="218" alt="Category menu"> <img src="images/review-en.png" width="218" alt="Review two selected prompts">

- Switch categories directly. Tap **All** at the lower right to return to the top. Reopening after cancelling tries to restore your position for the same draft, category and source.
- Tap **Find field** for placeholders such as `{{project}}`. Replace them or keep the original. TextDrop does not fill them automatically.
- Your keyboard handles dictation and determines whether it uses a network service. Screen wake lock depends on browser and secure context support.

## Drafts and delivery

- Undo a manual clear or a history recall over an existing draft within eight seconds. New input or an appended prompt discards that temporary snapshot.
- History defaults to the last 30 distinct, nonblank successful drafts on this browser origin. Delete one entry, turn off saving, or confirm a full clear. Turning saving off keeps older entries. Changing protocol, host or port can open a different history.
- PC keys act on the active Windows window. Standalone Enter leaves the phone draft alone. Replace presses Ctrl+A before a nonempty paste and can select a whole document. Check focus first. An empty draft still triggers paste and a send action still presses Enter.
- Each request accepts up to 100 KiB of UTF-8 text. During delivery you can edit, but PC keys pause. A receipt means the PC issued keystrokes. The target app decides what happens next. If the result is uncertain, check the PC before retrying.
- TextDrop backs up supported clipboard formats, uses a temporary paste marked for exclusion from Windows history and cloud clipboard, then attempts restoration. New copies take precedence. Third-party clipboard tools may record content independently. Check the target first if restoration fails.

## Connection checklist

| Symptom | Check |
| --- | --- |
| No QR code | Wait for a LAN address and the local service. Check the selected network. |
| Page won't open | Select the correct Wi-Fi or Ethernet address. Guest networks may isolate devices. Check the private network firewall settings. |
| Scan again | Resetting a link or changing temporary session mode invalidates old links. Temporary sessions require a fresh scan after launch. |
| No prompts | Check the sharing mode and item count. Try samples, then check the selected Quicker profile and saved entries. |
| No visible text | Check focus, try a normal Notepad window and see whether the clipboard is busy. Check the destination before trying again. |

Use a trusted network only. HTTP is unencrypted by default. Optional HTTPS uses a self-signed certificate. Stop if you cannot verify the source. Choosing an address changes the QR code while the service listens on all IPv4 interfaces. Keep the code and copied link private. They authorize PC input.
