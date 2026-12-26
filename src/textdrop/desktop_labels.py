# TextDrop Compose desktop interface · GNU AGPLv3 or later
"""Bilingual desktop-only copy. Keep this out of the mobile response."""

from .i18n import tr


_DESKTOP = {
    "scan": ("手机扫码连接", "Scan with your phone"),
    "setup": (
        "同一局域网内扫码，在电脑记事本中点好光标，再用手机口述一句，点「投递」试试。",
        "Scan on the same network. Click in Notepad, dictate on your phone and tap Drop.",
    ),
    "send_hint": (
        "「投递并发送」和「替换并发送」会在粘贴后按 Enter。",
        "Drop & Send and Replace & Send press Enter after pasting.",
    ),
    "connection": ("连接设置", "Connection"),
    "no_network": ("等待电脑接入局域网", "Waiting for a local network"),
    "starting": ("正在启动本地服务", "Starting the local service"),
    "start_failed": ("服务未就绪，正在重试", "Service unavailable. Retrying…"),
    "temporary": ("临时会话 · 每次启动重新扫码", "Temporary session · scan on each launch"),
    "temporary_hint": (
        "切换时旧链接失效。开启后，连接凭证仅保留到程序退出。",
        "Switching invalidates the old link. Temporary credentials expire when you quit.",
    ),
    "session_changed": ("链接已更新，请重新扫码。", "Link changed. Scan the new code."),
    "https": ("HTTPS 加密连接", "Use HTTPS"),
    "privacy": (
        "仅在可信网络使用。二维码和链接可控制电脑输入，请勿转发。HTTP 传输未加密。",
        "Use a trusted network. Keep the code and link private. They control PC input. HTTP is unencrypted.",
    ),
    "privacy_https": (
        "请勿转发二维码或链接，它们可控制电脑输入。HTTPS 使用本机自签名证书，来源不明时请停止连接。",
        "Keep the code and link private. They control PC input. HTTPS uses a self-signed certificate. Stop if unsure of the source.",
    ),
    "share": ("手机提示词", "Phone prompts"),
    "quicker": ("共享 Quicker 提示词库", "Share Quicker library"),
    "demo": ("仅共享示例", "Share samples only"),
    "off": ("关闭共享", "Sharing off"),
    "count": ("手机可读取全部 {n} 条有效提示词", "Phone can read all {n} active prompts"),
    "checking": ("正在检查本机词库…", "Checking local library…"),
    "empty": ("未找到有效提示词，可切换到示例。", "No active prompts found. Try the samples."),
    "unavailable": ("词库暂时无法读取，稍后重试。", "Library unavailable. Retrying soon."),
    "profile_invalid": ("无法核对 Quicker 账号，已暂停共享。", "Cannot verify Quicker profile. Sharing paused."),
    "demo_hint": ("只提供 3 条示例，不读取私人词库。", "Three examples. Private library stays closed."),
    "off_hint": ("仅允许投递和电脑按键。", "Only text and PC keys are available."),
    "refresh_link": ("重置链接", "Reset link"),
    "reset_title": ("重置连接链接？", "Reset the link?"),
    "recovered": (
        "已备份损坏的配置并重建设置。请检查网络选项并重新扫码，提示词共享已暂停。",
        "Damaged settings backed up. Sharing is off. Review connection settings and scan again.",
    ),
    "save_failed": (
        "设置无法保存。请检查配置目录权限，重启后可能恢复旧设置和旧链接。",
        "Could not save settings. Check folder permissions. Old settings and links may return after restart.",
    ),
    "copy_done": ("地址已复制，请勿转发给他人。", "Link copied. Keep it private."),
    "restarted": ("服务已重新启动，请核对连接。", "Service restarted. Check the connection."),
    "instance_failed": (
        "无法确认 TextDrop 是否已运行。请先关闭其他 TextDrop 窗口，再重试。",
        "Could not verify the running instance. Close any other TextDrop windows and try again.",
    ),
}


def desktop_text(language: str, key: str) -> str:
    if key in _DESKTOP:
        return _DESKTOP[key][1 if language == "en" else 0]
    return tr(language, key)
