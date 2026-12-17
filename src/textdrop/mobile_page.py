# Copyright (C) 2026  alone-tree
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

from __future__ import annotations

import json

from . import __version__
from .constants import PRIMARY_KEYS, SPECIAL_KEYS
from .i18n import mobile_labels, normalize_language, tr
from .prompt_panel import PROMPT_CSS, PROMPT_HTML, PROMPT_SCRIPT


def render_mobile_page(language: str) -> str:
    lang = normalize_language(language)
    labels = mobile_labels(lang)
    label_json = json.dumps(labels, ensure_ascii=False)
    primary_keys = json.dumps(PRIMARY_KEYS, ensure_ascii=False)
    extra_keys = json.dumps(SPECIAL_KEYS, ensure_ascii=False)
    title = tr(lang, "product_name")
    source_url = f"https://github.com/Qin10-zju/TextDrop/tree/v{__version__}"
    source_label = tr(lang, "source_code")
    return f"""<!doctype html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="theme-color" content="#e7eaf8" media="(prefers-color-scheme: light)">
  <meta name="theme-color" content="#262b43" media="(prefers-color-scheme: dark)">
  <title>{title}</title>
  <style>
    * {{ box-sizing: border-box; }}
    :root {{
      --keyboard-inset: 0px;
      --page-pad: clamp(12px, 4vw, 22px);
      --rail-inset: 7px;
      --right-action: 100px;
      --visible-height: calc(100dvh - var(--keyboard-inset));
      --bottom: max(10px, calc(env(safe-area-inset-bottom) - var(--keyboard-inset)));
      color-scheme: light;
      --ink: #202438;
      --muted: #535c73;
      --blue: #344bc8;
      --edge: #dce1ed;
      --disclosure-edge: #bec7db;
      --focus-edge: #a6b5ed;
      --paper: #fff;
      --paper-underlay: #fcfcfe;
      --control: #edf0f7;
      --control-pressed: #e0e5f2;
      --accent-wash: #e6ebff;
      --accent-text: #3446ad;
      --accent-top: #405aeb;
      --accent-bottom: #303ab8;
      --glass-opaque: #f5f6fb;
      --glass-tint: rgba(237, 240, 251, .59);
      --glass-rim: rgba(255, 255, 255, .92);
      --glass-seam: rgba(97, 114, 166, .17);
      --panel-shadow: 0 18px 46px -23px rgba(50, 66, 119, .4), 0 3px 10px rgba(53, 65, 108, .09);
      --paper-shadow: 0 16px 38px -26px rgba(48, 56, 106, .31), 0 2px 5px rgba(48, 56, 106, .045);
      --canvas: radial-gradient(ellipse 95% 42% at 4% 0%, #e0e6fb, transparent 95%),
        radial-gradient(ellipse 68% 37% at 100% 96%, #dce5fc, transparent 95%),
        linear-gradient(165deg, #f6f4f9, #eceff7);
      --connected: #23734f;
      --offline: #ae654f;
      --remove: #a03345;
    }}
    html, body {{ height: 100%; margin: 0; overflow: hidden; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, system-ui, "Segoe UI", sans-serif;
      color: var(--ink);
      background: var(--canvas);
    }}
    .app {{
      max-width: 560px; height: var(--visible-height); margin: 0 auto;
      display: flex; flex-direction: column; gap: 12px;
      padding: max(12px, env(safe-area-inset-top)) max(var(--page-pad), env(safe-area-inset-right))
        var(--bottom) max(var(--page-pad), env(safe-area-inset-left));
    }}
    .topbar {{
      display: flex; align-items: center; justify-content: space-between; gap: 8px;
      min-height: 55px; flex-shrink: 0; padding-inline: 2px;
    }}
    .brand {{ display: flex; align-items: center; gap: 10px; min-width: 0; }}
    .brand-mark {{
      display: grid; place-items: center; flex: 0 0 42px; height: 42px; border-radius: 14px;
      background: linear-gradient(145deg, var(--accent-top), var(--accent-bottom));
      box-shadow: inset 0 1px 1px rgba(255,255,255,.32), 0 6px 13px -4px rgba(49, 63, 173, .55);
      color: white;
    }}
    .brand-mark::before {{
      content: "↗"; font-size: 25px; font-weight: 650; line-height: 1;
    }}
    .title {{ margin: 0; font-size: clamp(16px, 5.8vw, 24px); font-weight: 740; line-height: 1.05; letter-spacing: -.045em; }}
    .status {{ display: flex; flex-wrap: wrap; align-items: center; gap: 2px 6px; margin-top: 4px; font-size: 12px; color: var(--muted); white-space: nowrap; }}
    .source-link {{ color: inherit; text-decoration: underline; text-underline-offset: 2px; }}
    .dot {{ width: 7px; height: 7px; border-radius: 50%; background: var(--offline); flex-shrink: 0; }}
    .status.connected .dot {{ background: var(--connected); }}
    button {{
      font-family: inherit; touch-action: manipulation; cursor: pointer; -webkit-tap-highlight-color: transparent;
      transition: background-color 140ms ease, box-shadow 140ms ease, transform 120ms ease;
    }}
    button:focus-visible {{ outline: 2px solid var(--blue); outline-offset: 2px; }}
    button:active:not(:disabled) {{ transform: scale(.97); }}
    .wake-lock, .draft-button {{
      border: 0; background: transparent; color: var(--muted); font-size: 14px;
      min-height: 44px; min-width: 44px; padding-inline: 10px; white-space: nowrap;
    }}
    .wake-lock {{
      display: inline-flex; align-items: center; gap: 6px; border: 1px solid var(--glass-rim);
      border-radius: 999px; padding-inline: 12px; background: var(--glass-opaque); font-weight: 620;
      box-shadow: inset 0 1px var(--glass-rim), 0 0 0 1px var(--glass-seam);
    }}
    .wake-lock::before {{ content: "☀︎"; font-size: 16px; line-height: 1; }}
    .wake-lock.active {{ color: var(--accent-text); background: var(--accent-wash); border-color: var(--focus-edge); }}
    .draft {{
      position: relative; display: flex; flex-direction: column; flex: 1 1 auto; min-height: 0;
      border: 1px solid var(--edge); border-radius: 23px;
      background: linear-gradient(var(--paper), var(--paper) 70%, var(--paper-underlay));
      box-shadow: var(--paper-shadow);
    }}
    .draft:focus-within {{ border-color: var(--focus-edge); }}
    .draft-heading {{
      padding: 14px 16px 9px; color: var(--muted); font-size: 13px; line-height: 1.1; font-weight: 670;
    }}
    .draft-bar {{
      display: flex; align-items: center; justify-content: space-between; gap: 4px;
      min-height: 52px; padding: 3px var(--rail-inset); border-top: 1px solid var(--edge);
    }}
    .clear-draft {{
      margin-inline-start: auto; width: var(--right-action); min-width: 0; padding: 0; border-radius: 15px;
      background: var(--control); color: var(--ink); font-weight: 650;
    }}
    .clear-draft.undo-clear {{
      position: relative; overflow: hidden; color: var(--accent-text);
      background: var(--accent-wash); box-shadow: inset 0 0 0 1px var(--focus-edge);
    }}
    .clear-draft.undo-clear::after {{
      content: ""; position: absolute; bottom: 3px; left: 14px; right: 14px; height: 2px;
      border-radius: 2px; background: currentColor; opacity: .55; transform-origin: left;
      animation: undo-remaining var(--undo-time) linear forwards;
    }}
    @keyframes undo-remaining {{ to {{ transform: scaleX(0); }} }}
    @media (prefers-reduced-motion: reduce) {{
      .clear-draft.undo-clear::after {{ display: none; }}
    }}
    .clear-draft:active {{ background: var(--control-pressed); }}
    textarea {{
      flex: 1 1 auto; min-height: 0; width: 100%; resize: none; -webkit-user-select: text; user-select: text;
      border: 0; padding: 0 16px 10px; outline: none;
      font: inherit; font-size: 18px; line-height: 1.58; background: transparent; color: var(--ink); caret-color: var(--blue);
    }}
    textarea::placeholder {{ color: var(--muted); opacity: 1; }}
    .toolbar {{
      flex-shrink: 0; display: flex; flex-direction: column; gap: 6px; padding: var(--rail-inset);
      border: 1px solid var(--glass-rim); border-radius: 23px;
      background: var(--glass-opaque);
      box-shadow: inset 0 1px var(--glass-rim), inset 0 -1px var(--glass-seam),
        0 0 0 1px var(--glass-seam), var(--panel-shadow);
    }}
    @supports ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {{
      .toolbar, .wake-lock:not(.active) {{
        background: linear-gradient(155deg, var(--glass-rim) 0%, var(--glass-tint) 62%);
        -webkit-backdrop-filter: blur(24px) saturate(139%);
        backdrop-filter: blur(24px) saturate(139%);
      }}
    }}
    .remote-row {{
      position: relative; display: flex; align-items: center; justify-content: flex-end; gap: 4px;
    }}
    .quick-keys {{ display: flex; margin-left: 4px; }}
    .keypad {{
      position: absolute; inset-inline: 0; bottom: calc(100% + 6px); z-index: 3;
      display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 6px;
      max-height: clamp(54px, calc(var(--visible-height) - 146px), 180px); overflow-y: auto;
      padding: 8px; background: var(--paper); border: 1px solid var(--edge); border-radius: 18px;
      box-shadow: var(--panel-shadow);
    }}
    [hidden] {{ display: none !important; }}
    .key-button {{
      min-height: 44px; min-width: 44px; padding-inline: 9px; border: 0; border-radius: 13px;
      background: var(--control); color: var(--ink); font-size: 14px; font-weight: 650;
    }}
    .key-button:active {{ background: var(--control-pressed); }}
    .key-button[data-key="space"] {{ grid-column: span 2; }}
    .disclosure-button {{
      flex: 1; display: flex; align-items: center; justify-content: space-between; gap: 8px;
      padding-inline: 11px; min-width: 0; border: 1px solid var(--disclosure-edge); border-radius: 13px;
      background: transparent; color: var(--muted); font-size: 14px; font-weight: 650; text-align: start;
    }}
    .disclosure-button::after {{
      content: ""; width: 6px; height: 6px; margin-inline-end: 2px; flex-shrink: 0;
      border: solid currentColor; border-width: 0 1.5px 1.5px 0; transform: translateY(-1px) rotate(45deg);
    }}
    .disclosure-button[aria-expanded="true"] {{ background: var(--control); color: var(--ink); }}
    .disclosure-button[aria-expanded="true"]::after {{ transform: translateY(2px) rotate(225deg); }}

    /* 「提示词」是高频率草稿操作，与「清空草稿」同处右侧拇指自然位。
       必须写在 .disclosure-button 之后：同特异性下后出现的规则生效，
       否则会被 .disclosure-button 的 flex: 1 拉满整行。 */
    .prompt-open {{
      margin-inline-start: auto; flex: 0 0 auto; min-width: 96px;
      border-color: transparent; background: var(--control); color: var(--ink);
    }}
    .prompt-open + .clear-draft {{ margin-inline-start: 4px; }}
    .prompt-open[hidden] {{ display: none; }}
    .prompt-open[hidden] + .clear-draft {{ margin-inline-start: auto; }}
    .quick-keys [data-key="enter"] {{ width: var(--right-action); }}
    .quick-keys [data-key="enter"]::after {{ content: "↵"; margin-left: 6px; font-weight: 500; }}
    @media (max-width: 370px) {{
      :root {{ --right-action: 88px; }}
      .quick-keys [data-key="enter"] {{ padding-inline: 4px; font-size: 13px; }}
    }}
    .history-list {{
      position: absolute; bottom: 54px; inset-inline: 7px; z-index: 2;
      max-height: clamp(48px, calc(100% - 56px), 200px); overflow-y: auto;
      border: 1px solid var(--edge); border-radius: 16px; background: var(--paper); padding: 4px;
      box-shadow: var(--panel-shadow);
    }}
    .history-item {{
      display: flex; align-items: center; gap: 6px;
    }}
    .history-item .htext {{ overflow: hidden; text-overflow: ellipsis; flex: 1; min-width: 0; text-align: start; }}
    .history-item .hdel {{ color: var(--remove); font-size: 20px; }}
    .actions {{ display: grid; grid-template-columns: minmax(96px, 1fr) minmax(48px, .68fr) minmax(0, 1.55fr); gap: 5px; }}
    .action {{
      min-height: 52px; border-radius: 16px; font-size: 15px; font-weight: 690;
      padding: 4px; white-space: normal; overflow-wrap: anywhere; line-height: 1.2; border: 1px solid transparent;
    }}
    .drop-send {{
      background: linear-gradient(155deg, var(--accent-top), var(--accent-bottom)); color: #fff;
      box-shadow: inset 0 1px rgba(255,255,255,.24), inset 0 -1px rgba(15, 20, 79, .18),
        0 5px 12px -5px rgba(49, 63, 173, .58);
    }}
    .drop-only {{ background: var(--accent-wash); color: var(--accent-text); }}
{PROMPT_CSS}
    .drop-replace {{ background: var(--control); color: var(--ink); }}
    .replace-group {{ position: relative; display: grid; grid-template-columns: minmax(0, 1fr) 44px; }}
    .replace-main {{ padding-inline: 2px; border-start-end-radius: 0; border-end-end-radius: 0; }}
    .replace-toggle {{ border-start-start-radius: 0; border-end-start-radius: 0; border-inline-start-color: var(--edge); }}
    .replace-toggle[aria-expanded="true"] {{ background: var(--control-pressed); }}
    .replace-options {{
      position: absolute; inset-inline-start: 0; bottom: calc(100% + 6px); z-index: 4;
      min-width: 168px; padding-inline: 12px; border-color: var(--edge); background: var(--paper); box-shadow: var(--panel-shadow);
    }}
    @media (max-width: 410px) {{
      html:lang(en) .actions {{ grid-template-columns: minmax(108px,1fr) minmax(48px,.68fr) minmax(0,1.55fr); }}
      html:lang(en) .replace-main {{ font-size: 13px; }}
    }}
    .action:disabled {{ opacity: 0.6; cursor: wait; }}
    .toast-backdrop {{
      position: fixed; inset: 0; z-index: 30; display: none; align-items: center; justify-content: center;
      padding: 24px; background: rgba(19, 21, 38, .18);
    }}
    .toast-backdrop.show {{ display: flex; }}
    .toast {{
      max-width: 320px; border: 1px solid rgba(174, 187, 231, .24); border-radius: 16px; padding: 14px 16px;
      background: #202438; color: #fff; font-size: 15px; line-height: 1.45; text-align: center;
      box-shadow: 0 12px 32px rgba(18, 23, 43, .34);
    }}
    .app.compact {{ gap: 6px; padding-top: max(4px, env(safe-area-inset-top)); }}
    .compact .topbar {{ min-height: 44px; }}
    .compact .brand-mark {{ flex-basis: 32px; height: 32px; border-radius: 10px; }}
    .compact .brand-mark::before {{ font-size: 20px; }}
    .compact .title {{ font-size: clamp(16px, 5vw, 21px); }}
    .compact .status {{ margin-top: 2px; }}
    .compact .draft-heading {{ padding-block: 4px 2px; }}
    .compact textarea {{ padding-bottom: 4px; }}
    .compact .draft-bar {{ min-height: 47px; padding-block: 1px; }}
    .compact .toolbar {{ padding: 3px var(--rail-inset) 4px; gap: 2px; }}
    .compact .action {{ min-height: 48px; }}
    @media (prefers-color-scheme: dark) {{
      :root {{
        color-scheme: dark;
        --ink: #f1f2fb;
        --muted: #b2bad0;
        --blue: #aab7ff;
        --edge: #33394f;
        --disclosure-edge: #535d7a;
        --focus-edge: #626fa2;
        --paper: #1c2030;
        --paper-underlay: #1b1e2d;
        --control: #2f344a;
        --control-pressed: #3b4360;
        --accent-wash: #303c67;
        --accent-text: #d2daff;
        --accent-top: #4861ed;
        --accent-bottom: #3540bd;
        --glass-opaque: #292e45;
        --glass-tint: rgba(35, 40, 62, .74);
        --glass-rim: rgba(173, 188, 237, .2);
        --glass-seam: rgba(4, 7, 18, .48);
        --panel-shadow: 0 18px 46px -23px rgba(0, 0, 0, .8), 0 3px 10px rgba(0, 0, 0, .22);
        --paper-shadow: 0 16px 38px -26px rgba(0, 0, 0, .65), 0 2px 5px rgba(0, 0, 0, .15);
        --canvas: radial-gradient(ellipse 95% 42% at 4% 0%, #303858, transparent 95%),
          radial-gradient(ellipse 68% 37% at 100% 96%, #262f55, transparent 95%),
          linear-gradient(165deg, #191a2a, #141724);
        --connected: #65c99f;
        --offline: #e3a48e;
        --remove: #ffa9b7;
      }}
    }}
    @media (prefers-reduced-transparency: reduce) {{
      .toolbar, .wake-lock:not(.active) {{
        background: var(--glass-opaque); -webkit-backdrop-filter: none; backdrop-filter: none;
      }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      button {{ transition: none; }}
      button:active:not(:disabled) {{ transform: none; }}
    }}
  </style>
</head>
<body>
  <main class="app" id="app">
    <header class="topbar">
      <div class="brand">
        <span class="brand-mark" aria-hidden="true"></span>
        <div>
          <h1 class="title">{title}</h1>
          <div class="status" id="status" role="status"><span class="dot" aria-hidden="true"></span><span id="statusText"></span><a class="source-link" href="{source_url}" target="_blank" rel="noopener noreferrer">{source_label}</a></div>
        </div>
      </div>
      <button class="wake-lock" id="wakeLockButton" type="button" aria-pressed="false"></button>
    </header>
    <section class="draft">
      <label class="draft-heading" id="draftLabel" for="textInput"></label>
      <div class="prompt-confirm" id="promptConfirm" hidden>
        <span role="status"></span>
        <button class="draft-button" type="button" id="promptUndo"></button>
      </div>
      <textarea id="textInput" aria-labelledby="draftLabel" name="text" rows="1"></textarea>
      <div class="draft-bar">
        <button class="draft-button disclosure-button" id="historyToggle" type="button" aria-expanded="false" aria-controls="historyList" hidden></button>
        <button class="draft-button disclosure-button prompt-open" id="promptsButton" type="button" aria-expanded="false" aria-controls="promptSheet" hidden></button>
        <button class="draft-button clear-draft" id="clearButton" type="button" aria-live="polite"></button>
      </div>
      <div class="history-list" id="historyList" hidden></div>
    </section>
    <footer class="toolbar">
      <div class="remote-row">
        <button class="key-button disclosure-button" id="keypadToggle" type="button" aria-expanded="false" aria-controls="keypad"></button>
        <div class="quick-keys" id="quickKeys"></div>
        <div class="keypad" id="keypad" hidden></div>
      </div>
      <div class="actions">
        <div class="replace-group">
          <button class="action drop-replace replace-main" id="replaceButton" type="button"></button>
          <button class="action drop-replace replace-toggle" id="replaceToggle" type="button" aria-expanded="false" aria-controls="replaceSendButton"></button>
          <button class="action drop-replace replace-options" id="replaceSendButton" type="button" hidden></button>
        </div>
        <button class="action drop-only" id="dropButton" type="button"></button>
        <button class="action drop-send" id="dropSendButton" type="button"></button>
      </div>
    </footer>
  </main>
{PROMPT_HTML}
  <div class="toast-backdrop" id="toastBackdrop"><div class="toast" id="toast" role="alert"></div></div>
  <script>
    const labels = {label_json};
    const primaryKeys = {primary_keys};
    const extraKeys = {extra_keys};
    const timeoutMs = 3000;
    const token = new URLSearchParams(window.location.search).get("token") || "";
    const app = document.getElementById("app");
    const input = document.getElementById("textInput");
    const wakeLockButton = document.getElementById("wakeLockButton");
    const clearButton = document.getElementById("clearButton");
    const dropSendButton = document.getElementById("dropSendButton");
    const replaceButton = document.getElementById("replaceButton");
    const replaceToggle = document.getElementById("replaceToggle");
    const replaceSendButton = document.getElementById("replaceSendButton");
    const dropButton = document.getElementById("dropButton");
    const promptsButton = document.getElementById("promptsButton");
    const promptSheet = document.getElementById("promptSheet");
    const promptSheetClose = document.getElementById("promptSheetClose");
    const promptFilter = document.getElementById("promptFilter");
    const promptCatsWrap = document.getElementById("promptCatsWrap");
    const promptScroll = document.getElementById("promptScroll");
    const promptCats = document.getElementById("promptCats");
    const promptItems = document.getElementById("promptItems");
    const sendButtons = [dropSendButton, replaceButton, dropButton, replaceSendButton];
    const historyList = document.getElementById("historyList");
    const historyToggle = document.getElementById("historyToggle");
    const status = document.getElementById("status");
    const statusText = document.getElementById("statusText");
    const keypad = document.getElementById("keypad");
    const keypadToggle = document.getElementById("keypadToggle");
    const quickKeys = document.getElementById("quickKeys");
    let isComposing = false;
    let wakeLock = null;
    let wakeLockWanted = false;
    let connFailedToast = false;

    document.getElementById("draftLabel").textContent = labels.draft;
    historyToggle.textContent = labels.history_title;
    keypadToggle.textContent = labels.computer_keys;
    wakeLockButton.textContent = labels.wake_lock;
    clearButton.textContent = labels.clear_draft;
    dropSendButton.textContent = labels.drop_and_send;
    replaceButton.textContent = labels.replace;
    replaceSendButton.textContent = labels.replace_and_send;
    replaceToggle.setAttribute("aria-label", labels.replace_options);
    dropButton.textContent = labels.drop;
    promptsButton.textContent = labels.prompts;
    promptSheet.setAttribute("aria-label", labels.prompts_title);
    promptSheetClose.setAttribute("aria-label", labels.prompts_close);
    promptFilter.setAttribute("aria-label", labels.prompts_all);
    input.placeholder = labels.placeholder;

    function setConnected(isConnected) {{
      status.classList.toggle("connected", isConnected);
      const text = isConnected ? labels.connected : labels.disconnected;
      if (statusText.textContent !== text) statusText.textContent = text;
    }}

    let toastTimer = 0;
    const toastBackdrop = document.getElementById("toastBackdrop");
    const toast = document.getElementById("toast");

    function showToast(text) {{
      toast.textContent = text;
      toastBackdrop.classList.add("show");
      clearTimeout(toastTimer);
      toastTimer = setTimeout(hideToast, 3000);
    }}

    function hideToast() {{
      toastBackdrop.classList.remove("show");
      clearTimeout(toastTimer);
      toastTimer = 0;
    }}

    toastBackdrop.addEventListener("click", hideToast);
    toast.addEventListener("click", (event) => event.stopPropagation());

    function updateWakeLockButton() {{
      wakeLockButton.classList.toggle("active", Boolean(wakeLock));
      wakeLockButton.setAttribute("aria-pressed", String(Boolean(wakeLock)));
    }}

    // ── Input history (localStorage) ──
    const HISTORY_KEY = "textdrop_history";
    const MAX_HISTORY = 30;

    function loadHistory() {{
      try {{ return JSON.parse(localStorage.getItem(HISTORY_KEY)) || []; }} catch (_) {{ return []; }}
    }}

    function saveHistory(entries) {{
      try {{ localStorage.setItem(HISTORY_KEY, JSON.stringify(entries.slice(0, MAX_HISTORY))); }} catch (_) {{}}
    }}

    function addHistory(text) {{
      if (!text.trim()) return;
      let entries = loadHistory();
      entries = entries.filter(e => e !== text);
      entries.unshift(text);
      saveHistory(entries);
      renderHistory();
    }}

    function removeHistory(index) {{
      let entries = loadHistory();
      entries.splice(index, 1);
      saveHistory(entries);
      renderHistory();
    }}

    function setPanel(toggle, panel, open) {{
      panel.hidden = !open;
      toggle.setAttribute("aria-expanded", String(open));
    }}

    function showReplaceOption(open) {{
      setPanel(replaceToggle, replaceSendButton, open);
      replaceToggle.textContent = open ? "▴" : "▾";
    }}

    function renderHistory() {{
      const entries = loadHistory();
      historyList.innerHTML = "";
      historyToggle.hidden = !entries.length;
      if (!entries.length) {{
        setPanel(historyToggle, historyList, false);
        return;
      }}
      entries.forEach((text, i) => {{
        const item = document.createElement("div");
        item.className = "history-item";
        const restore = document.createElement("button");
        restore.type = "button";
        restore.className = "draft-button htext";
        restore.textContent = text.replace(/\\n/g, " ");
        bindButton(restore, () => {{
          forgetClearedDraft();
          clearPromptUndo();
          input.value = text;
          setPanel(historyToggle, historyList, false);
        }});
        const del = document.createElement("button");
        del.type = "button";
        del.className = "draft-button hdel";
        del.textContent = "×";
        del.setAttribute("aria-label", labels.delete_history);
        bindButton(del, () => removeHistory(i));
        item.append(restore, del);
        historyList.appendChild(item);
      }});
    }}

    bindButton(historyToggle, () => {{
      setPanel(historyToggle, historyList, historyList.hidden);
    }});
    renderHistory();

    // ── Wake lock ──
    async function requestScreenWakeLock() {{
      if (!wakeLockWanted || wakeLock || document.visibilityState !== "visible") return false;
      if (!("wakeLock" in navigator)) {{
        wakeLockWanted = false; showToast(labels.wake_lock_failed); updateWakeLockButton(); return false;
      }}
      try {{
        wakeLock = await navigator.wakeLock.request("screen");
        wakeLock.addEventListener("release", () => {{ wakeLock = null; updateWakeLockButton(); }});
        updateWakeLockButton(); return true;
      }} catch (_) {{
        wakeLock = null; wakeLockWanted = false; showToast(labels.wake_lock_failed); updateWakeLockButton(); return false;
      }}
    }}

    async function toggleWakeLock() {{
      if (wakeLock) {{
        wakeLockWanted = false; const currentWakeLock = wakeLock; wakeLock = null;
        await currentWakeLock.release().catch(() => {{}}); updateWakeLockButton(); return;
      }}
      wakeLockWanted = true; await requestScreenWakeLock();
    }}

    // ── Network ──
    async function fetchWithTimeout(url, options = {{}}) {{
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), timeoutMs);
      try {{ return await fetch(url, {{ ...options, signal: controller.signal }}); }}
      finally {{ clearTimeout(timer); }}
    }}

    function wait(ms) {{ return new Promise(resolve => setTimeout(resolve, ms)); }}

    // ── 键盘可见性与「悬空焦点」──
    // Android 上「草稿框仍持有焦点、键盘却已收起」是危险状态：输入会话没有结束，
    // 此后任何触摸都会被系统重新拉起键盘。用户看到的就是：收起键盘后点按钮，键盘又弹出来。
    //
    // 但直接 blur() 会连光标一起丢掉，用户就看不到插入点了。所以改用 readOnly：
    // 只读会结束 IME 的「编辑」会话（触摸不再拉起键盘），焦点与光标保留。
    // 用户点草稿框时恢复可编辑——那正是他想打字的意图。
    // 判据只用 visualViewport：inset 覆盖「压缩可视视口」，
    // 基线落差覆盖「压缩布局视口」（此时 innerHeight 一起变小，inset 约为 0）。
    const KEYBOARD_HIDE_THRESHOLD = 120;
    // 挂在 window 上便于测试读取，也便于真机排查。
    window.__keyboardState = {{ shown: false, baseline: 0 }};

    function keyboardDrop() {{
      const viewport = window.visualViewport;
      const viewHeight = viewport ? viewport.height : window.innerHeight;
      const inset = viewport && viewport.scale === 1
        ? Math.max(0, window.innerHeight - viewport.height - viewport.offsetTop)
        : 0;
      return Math.max(inset, window.__keyboardState.baseline - viewHeight);
    }}

    // 键盘收起但焦点还悬在草稿框上：设只读结束编辑会话，保住光标。
    function suspendDraftInput() {{
      if (document.activeElement === input && !input.readOnly) input.readOnly = true;
    }}

    // 恢复可编辑。脚本赋值（插入提示词、发送后清空）不受 readOnly 影响，无需先恢复。
    function resumeDraftInput() {{
      if (input.readOnly) input.readOnly = false;
    }}

    function updateKeyboardInset() {{
      const viewport = window.visualViewport;
      const inset = viewport && viewport.scale === 1
        ? Math.max(0, window.innerHeight - viewport.height - viewport.offsetTop)
        : 0;
      document.documentElement.style.setProperty("--keyboard-inset", Math.round(inset) + "px");
      app.classList.toggle("compact", window.innerHeight - inset < 410);

      const state = window.__keyboardState;
      const viewHeight = viewport ? viewport.height : window.innerHeight;
      // 基线只在键盘未显示时抬高，否则会把缩小后的高度当成「完整高度」。
      if (!state.shown) state.baseline = Math.max(state.baseline, viewHeight);

      const wasShown = state.shown;
      state.shown = keyboardDrop() > KEYBOARD_HIDE_THRESHOLD;
      if (wasShown && !state.shown) suspendDraftInput();
    }}

    async function readCommittedInput() {{
      if (isComposing) await wait(180);
      await wait(80);
      return input.value;
    }}

    async function checkConnection(checkPrompts = false) {{
      try {{
        const url = "/api/health?token=" + encodeURIComponent(token) + (checkPrompts ? "&prompts=true" : "");
        const response = await fetchWithTimeout(url, {{ cache: "no-store" }});
        const data = await response.json().catch(() => ({{ error: "" }}));
        setConnected(response.ok);
        if (response.ok) {{
          connFailedToast = false;
          if (checkPrompts && (promptWarning || data.prompt_version !== promptData?.version)) refreshPrompts();
        }} else if (data.error === "token_invalid" && promptData) {{
          replacePrompts(null, true);
          warnPrompts(labels.token_invalid);
        }}
        return {{ ok: response.ok, error: data.error || "" }};
      }} catch (_) {{
        setConnected(false);
        if (checkPrompts && promptSheet.classList.contains("open")) {{
          warnPrompts(promptData?.items.length ? labels.prompts_stale : labels.prompts_unavailable);
        }} else if (!connFailedToast) {{
          connFailedToast = true;
          showToast(labels.send_failed);
        }}
        return {{ ok: false, error: "" }};
      }}
    }}

    function setActionsDisabled(isDisabled) {{
      sendButtons.forEach(button => button.disabled = isDisabled);
      replaceToggle.disabled = isDisabled;
    }}

    async function sendText(applyAutoEnter, replace) {{
      setActionsDisabled(true);
      const origLabels = sendButtons.map(b => b.textContent);
      sendButtons.forEach(b => b.textContent = labels.sending);
      try {{
        // 等输入法提交时，避免把刚恢复的旧稿当成本次待发文本。
        clearButton.disabled = true;
        const text = await readCommittedInput();
        clearButton.disabled = false;
        const revision = clearRevision;
        const connection = await checkConnection();
        if (!connection.ok) {{
          showToast(connection.error === "token_invalid" ? labels.token_invalid : labels.send_failed);
          return;
        }}
        const response = await fetchWithTimeout(`/api/send?token=${{encodeURIComponent(token)}}`, {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ text, apply_auto_enter: applyAutoEnter, replace }}),
        }});
        const data = await response.json().catch(() => ({{ error: "" }}));
        if (response.ok) {{
          // 请求期间用户可能继续口述、恢复历史或追加提示词。
          if (input.value === text && revision === clearRevision) {{
            input.value = "";
            clearPromptUndo();
          }}
          if (text.trim()) addHistory(text);
          setConnected(true);
          if (data.warning === "clipboard_restore_failed") showToast(labels.clipboard_restore_failed);
          return;
        }}
        if (data.error === "clipboard_unavailable") {{
          setConnected(true);
          showToast(labels.clipboard_unavailable);
          return;
        }}
        setConnected(false);
        if (data.error === "token_invalid") showToast(labels.token_invalid);
        else if (data.error === "too_large") showToast(labels.too_large);
        else showToast(labels.send_failed);
      }} catch (_) {{
        setConnected(false);
        showToast(labels.send_failed);
      }} finally {{
        clearButton.disabled = false;
        setActionsDisabled(false);
        sendButtons.forEach((b, i) => b.textContent = origLabels[i]);
        requestScreenWakeLock();
      }}
    }}

    // 只保留一次手动清空的内容。临时快照不进入输入记录或本地存储。
    const CLEAR_UNDO_MS = 8000;
    clearButton.style.setProperty("--undo-time", CLEAR_UNDO_MS + "ms");
    let clearedDraft = null;
    let clearTimer = 0;
    let clearRevision = 0;
    let pressedRevision = 0;

    function forgetClearedDraft() {{
      if (!clearedDraft) return;
      clearedDraft = null;
      clearRevision++;
      clearTimeout(clearTimer);
      clearButton.classList.remove("undo-clear");
      clearButton.textContent = labels.clear_draft;
    }}

    function clearInput(event) {{
      // 手指按下「撤销」后若收到新口述或超时，抬手不能变成清空新稿。
      if (event.detail && pressedRevision !== clearRevision) return;
      if (clearedDraft) {{
        const saved = clearedDraft;
        forgetClearedDraft();
        if (input.value || isComposing || Date.now() >= saved.until) return;
        input.value = saved.text;
        input.setSelectionRange(saved.start, saved.end, saved.direction);
        input.scrollTop = saved.scroll;
      }} else {{
        if (!input.value) return;
        clearedDraft = {{
          text: input.value, start: input.selectionStart, end: input.selectionEnd,
          direction: input.selectionDirection, scroll: input.scrollTop,
          until: Date.now() + CLEAR_UNDO_MS
        }};
        clearRevision++;
        clearPromptUndo();
        input.value = "";
        clearButton.textContent = labels.undo_clear;
        clearButton.classList.add("undo-clear");
        clearTimer = setTimeout(forgetClearedDraft, CLEAR_UNDO_MS);
      }}
      requestScreenWakeLock();
    }}
    clearButton.addEventListener("pointerdown", () => {{ pressedRevision = clearRevision; }});
    input.addEventListener("input", forgetClearedDraft);
    input.addEventListener("compositionstart", forgetClearedDraft);
    window.addEventListener("pagehide", forgetClearedDraft);

    // 用指针事件保护输入焦点。只在 click 执行动作，避免 pointerup 先移除面板后，
    // 同一次触摸生成的 click 命中下面的投递键。键盘及读屏激活也走同一路径。
    function bindButton(button, action) {{
      button.addEventListener("pointerdown", event => event.preventDefault());
      button.addEventListener("pointerup", event => event.preventDefault());
      button.addEventListener("click", event => {{
        event.preventDefault();
        action(event);
      }});
    }}

    // Bind action buttons
    function handleAction(applyAutoEnter, replace) {{
      showReplaceOption(false);
      requestScreenWakeLock();
      sendText(applyAutoEnter, replace);
    }}

    bindButton(dropSendButton, () => handleAction(true, false));
    bindButton(replaceButton, () => handleAction(false, true));
    bindButton(replaceSendButton, () => handleAction(true, true));
    bindButton(dropButton, () => handleAction(false, false));
    bindButton(wakeLockButton, toggleWakeLock);
    bindButton(clearButton, clearInput);
    showReplaceOption(false);
    bindButton(replaceToggle, () => {{
      showReplaceOption(replaceSendButton.hidden);
    }});

    async function sendKey(keyName) {{
      try {{
        const response = await fetchWithTimeout(`/api/key?token=${{encodeURIComponent(token)}}`, {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ key: keyName }}),
        }});
        setConnected(response.ok);
        if (!response.ok) {{
          const data = await response.json().catch(() => ({{ error: "" }}));
          showToast(data.error === "token_invalid" ? labels.token_invalid : labels.key_failed);
        }}
      }} catch (_) {{
        setConnected(false);
        showToast(labels.key_failed);
      }}
    }}

    function addKeyButtons(container, keys) {{
      keys.forEach(([keyName, label]) => {{
        const button = document.createElement("button");
        button.type = "button";
        button.className = "key-button";
        button.dataset.key = keyName;
        button.textContent = label;
        button.setAttribute("aria-label", `${{labels.computer_keys}} ${{label}}`);
        bindButton(button, () => sendKey(keyName));
        container.appendChild(button);
      }});
    }}

    bindButton(keypadToggle, () => {{
      setPanel(keypadToggle, keypad, keypad.hidden);
    }});
    addKeyButtons(quickKeys, primaryKeys);
    addKeyButtons(keypad, extraKeys);

    document.addEventListener("click", (event) => {{
      const path = event.composedPath();
      if (!historyList.hidden && !path.includes(historyToggle) && !path.includes(historyList)) {{
        setPanel(historyToggle, historyList, false);
      }}
      if (!keypad.hidden && !path.includes(keypadToggle.parentElement)) {{
        setPanel(keypadToggle, keypad, false);
      }}
      if (!replaceSendButton.hidden && !path.includes(replaceToggle.parentElement)) {{
        showReplaceOption(false);
      }}
    }});

{PROMPT_SCRIPT}

    // ── Init ──
    input.addEventListener("focus", requestScreenWakeLock);
    // 只读态下点草稿框＝用户想打字：恢复可编辑并重建输入会话。
    // 这里调用 focus() 是合法的——用户点的正是输入区，弹键盘就是他的意图。
    // （按钮动作里绝不可这样写，那会把键盘从「收起」状态硬拉起来。）
    input.addEventListener("pointerdown", () => {{
      if (!input.readOnly) return;
      resumeDraftInput();
      input.blur();
      requestAnimationFrame(() => input.focus({{ preventScroll: true }}));
    }});
    input.addEventListener("compositionstart", () => {{ isComposing = true; }});
    input.addEventListener("compositionend", () => {{ isComposing = false; }});
    document.addEventListener("visibilitychange", () => {{
      if (document.visibilityState === "visible") {{
        if (clearedDraft && Date.now() >= clearedDraft.until) forgetClearedDraft();
        requestScreenWakeLock();
        refreshPrompts();
      }}
    }});
    window.addEventListener("pageshow", event => {{
      if (event.persisted) refreshPrompts();
    }});

    statusText.textContent = labels.connecting;
    updateWakeLockButton();
    checkConnection();
    refreshPrompts();
    setInterval(() => {{
      // 面板打开时检查变动。空库或读取失败时也检查，便于首次安装和自动恢复。
      const watch = promptSheet.classList.contains("open") || !promptData?.items.length || promptWarning;
      checkConnection(document.visibilityState === "visible" && Boolean(watch));
    }}, 5000);

    updateKeyboardInset();
    window.addEventListener("resize", updateKeyboardInset);
    if (window.visualViewport) {{
      window.visualViewport.addEventListener("resize", updateKeyboardInset);
      window.visualViewport.addEventListener("scroll", updateKeyboardInset);
    }}
  </script>
</body>
</html>"""
