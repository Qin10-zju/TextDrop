# Published as part of the TextDrop community fork under AGPLv3.
# Changes documented in CHANGELOG.md.

"""Draft editing, local history and delivery for the self-contained mobile page."""

ACTION_LABELS = {
    "zh": {
        "history_save": "保存记录",
        "history_clear": "清空记录",
        "history_confirm": "确认清空",
        "history_note": "仅存于本浏览器当前站点，最多 30 条。关闭保存会保留已有记录。",
        "history_empty": "还没有输入记录",
        "history_failed": "浏览器无法保存更改，请检查站点存储设置。",
        "undo_restore": "撤销取回",
        "confirm_input": "请先确认输入法候选文字，再投递。",
        "delivery_unknown": "没有收到完整回执，请先查看电脑，避免重复发送。",
        "key_unknown": "按键结果不确定，请先查看电脑。",
        "draft_kept": "上一稿已投递，当前草稿已保留",
        "busy": "电脑正忙，本次没有执行，请稍后重试。",
        "target_changed": "电脑窗口已切换，本次没有执行。请重新选择输入框。",
        "bytes_left": "还可输入 {n} 字节",
        "bytes_over": "超出 {n} 字节，请分段",
        "compact_left": "剩余 {n} B",
        "compact_over": "超出 {n} B",
    },
    "en": {
        "history_save": "Save history",
        "history_clear": "Clear history",
        "history_confirm": "Confirm clear",
        "history_note": "Up to 30 entries on this browser and site. Turning saving off keeps existing entries.",
        "history_empty": "No entries yet",
        "history_failed": "Couldn't save changes. Check the browser's site storage settings.",
        "undo_restore": "Undo recall",
        "confirm_input": "Finish composing the text on your keyboard before sending.",
        "delivery_unknown": "Delivery unconfirmed. Check your PC before sending again.",
        "key_unknown": "Key press unconfirmed. Check your PC before trying again.",
        "draft_kept": "Previous draft sent. Current draft kept.",
        "busy": "PC busy. Nothing was sent. Try again in a moment.",
        "target_changed": "The active window changed. Nothing was sent. Select your text field again.",
        "bytes_left": "{n} bytes left",
        "bytes_over": "{n} bytes over the limit",
        "compact_left": "{n} B left",
        "compact_over": "{n} B over",
    },
}


DRAFT_SCRIPT = r"""
    // Each edit gets its own revision. A later draft can legitimately have
    // exactly the same text as the one whose receipt is still in flight.
    let draftRevision = 0;
    const byteMeter = document.getElementById("byteMeter");
    const encoder = new TextEncoder();
    function updateByteMeter() {
      // A UTF-16 code unit needs at most three UTF-8 bytes.
      const text = input.value;
      const remaining = text.length * 3 < maxTextBytes * .9
        ? maxTextBytes : maxTextBytes - encoder.encode(text).length;
      byteMeter.hidden = remaining > maxTextBytes * .1;
      const compact = app.classList.contains("tight");
      const over = compact ? labels.compact_over : labels.bytes_over;
      const left = compact ? labels.compact_left : labels.bytes_left;
      byteMeter.textContent = byteMeter.hidden ? "" : (remaining < 0 ? over : left).replace("{n}", Math.abs(remaining));
    }

    const CLEAR_UNDO_MS = 8000;
    clearButton.style.setProperty("--undo-time", CLEAR_UNDO_MS + "ms");
    let clearedDraft = null;
    let clearTimer = 0;
    let pressedRevision = 0;
    let snapshotRevision = 0;
    let pressedSnapshot = 0;

    function forgetClearedDraft() {
      if (!clearedDraft) return;
      clearedDraft = null;
      snapshotRevision++;
      clearTimeout(clearTimer);
      clearButton.classList.remove("undo-clear");
      clearButton.textContent = labels.clear_draft;
    }

    function draftChanged() {
      draftRevision++;
      forgetClearedDraft();
      updateByteMeter();
    }

    function replaceDraft(text, undoLabel) {
      const saved = input.value && {
        text: input.value, start: input.selectionStart, end: input.selectionEnd,
        direction: input.selectionDirection, scroll: input.scrollTop,
        until: Date.now() + CLEAR_UNDO_MS
      };
      clearPromptUndo();
      input.value = text;
      draftChanged();
      if (saved) {
        clearedDraft = saved;
        clearButton.textContent = undoLabel;
        clearButton.classList.add("undo-clear");
        clearTimer = setTimeout(forgetClearedDraft, CLEAR_UNDO_MS);
      }
    }

    function clearInput(event) {
      // Don't reinterpret a press on Undo as Clear if a new dictation arrived
      // or the snapshot expired while the user was holding the button.
      if (event.detail && (pressedRevision !== draftRevision || pressedSnapshot !== snapshotRevision)) return;
      if (clearedDraft) {
        const saved = clearedDraft;
        forgetClearedDraft();
        if (isComposing || Date.now() >= saved.until) return;
        input.value = saved.text;
        draftChanged();
        input.setSelectionRange(saved.start, saved.end, saved.direction);
        input.scrollTop = saved.scroll;
      } else if (input.value) {
        replaceDraft("", labels.undo_clear);
      }
      requestScreenWakeLock();
    }
    clearButton.addEventListener("pointerdown", () => {
      pressedRevision = draftRevision;
      pressedSnapshot = snapshotRevision;
    });
    input.addEventListener("input", draftChanged);
    input.addEventListener("compositionstart", () => {
      isComposing = true;
      draftChanged();
    });
    input.addEventListener("compositionend", () => {
      isComposing = false;
      draftChanged();
    });
    window.addEventListener("pagehide", forgetClearedDraft);

    // The history format stays compatible with previously stored arrays.
    const HISTORY_KEY = "textdrop_history";
    const HISTORY_SAVE_KEY = "textdrop_save_history";
    const MAX_HISTORY = 30;
    const historyEntries = document.getElementById("historyEntries");
    const historySave = document.getElementById("historySave");
    const historyClear = document.getElementById("historyClear");
    let confirmHistoryClear = 0;
    historySave.textContent = labels.history_save;
    document.getElementById("historyNote").textContent = labels.history_note;

    function historyEnabled() {
      try { return localStorage.getItem(HISTORY_SAVE_KEY) !== "off"; }
      catch { return false; }
    }

    function loadHistory() {
      try {
        const entries = JSON.parse(localStorage.getItem(HISTORY_KEY));
        return Array.isArray(entries) ? entries.filter(e => typeof e === "string").slice(0, MAX_HISTORY) : [];
      } catch { return []; }
    }

    function saveHistory(entries) {
      try {
        if (entries.length) localStorage.setItem(HISTORY_KEY, JSON.stringify(entries.slice(0, MAX_HISTORY)));
        else localStorage.removeItem(HISTORY_KEY);
      } catch { showToast(labels.history_failed); }
    }

    function addHistory(text) {
      if (!text.trim() || !historyEnabled()) return;
      saveHistory([text, ...loadHistory().filter(e => e !== text)]);
      renderHistory();
    }

    function cancelHistoryClear() {
      clearTimeout(confirmHistoryClear);
      confirmHistoryClear = 0;
      historyClear.textContent = labels.history_clear;
    }

    function renderHistory() {
      cancelHistoryClear();
      historySave.setAttribute("aria-pressed", String(historyEnabled()));
      const entries = loadHistory();
      historyEntries.replaceChildren();
      historyClear.disabled = !entries.length;
      if (!entries.length) {
        const empty = document.createElement("div");
        empty.className = "history-empty";
        empty.textContent = labels.history_empty;
        historyEntries.append(empty);
      }
      for (const text of entries) {
        const item = document.createElement("div");
        item.className = "history-item";
        const restore = document.createElement("button");
        restore.type = "button";
        restore.className = "draft-button htext";
        restore.textContent = text.replace(/\n/g, " ");
        bindButton(restore, () => {
          replaceDraft(text, labels.undo_restore);
          setPanel(historyToggle, historyList, false);
        });
        const del = document.createElement("button");
        del.type = "button";
        del.className = "draft-button hdel";
        del.textContent = "×";
        del.setAttribute("aria-label", labels.delete_history);
        bindButton(del, () => {
          // Another tab can have prepended a new row since this list was drawn.
          saveHistory(loadHistory().filter(e => e !== text));
          renderHistory();
        });
        item.append(restore, del);
        historyEntries.append(item);
      }
    }

    bindButton(historySave, () => {
      try { localStorage.setItem(HISTORY_SAVE_KEY, historyEnabled() ? "off" : "on"); }
      catch { showToast(labels.history_failed); }
      renderHistory();
    });
    bindButton(historyClear, () => {
      if (!confirmHistoryClear) {
        historyClear.textContent = labels.history_confirm;
        confirmHistoryClear = setTimeout(cancelHistoryClear, 4000);
        return;
      }
      saveHistory([]);
      renderHistory();
    });
    bindButton(historyToggle, () => {
      if (historyList.hidden) {
        renderHistory();
      }
      setPanel(historyToggle, historyList, historyList.hidden);
      if (!historyList.hidden) historyList.scrollTop = 0;
    });
    window.addEventListener("storage", event => {
      if (!event.key || event.key === HISTORY_KEY || event.key === HISTORY_SAVE_KEY) renderHistory();
    });
    renderHistory();
"""

DELIVERY_SCRIPT = r"""
    // fetch() resolves as soon as headers arrive. Keep the same deadline
    // through JSON parsing, including interrupted/stalled response streams.
    async function fetchWithTimeout(url, options = {}) {
      const controller = new AbortController();
      const cancel = () => controller.abort();
      const cancelled = new Promise((_, reject) => {
        controller.signal.addEventListener("abort", () => reject(new DOMException("Aborted", "AbortError")), {once:true});
      });
      const timer = setTimeout(cancel, timeoutMs);
      options.signal?.addEventListener("abort", cancel, {once:true});
      if (options.signal?.aborted) cancel();
      try {
        const response = await Promise.race([fetch(url, { ...options, signal: controller.signal }), cancelled]);
        const data = response.status === 304 ? null : await Promise.race([response.json(), cancelled]);
        return {response, data};
      } finally {
        clearTimeout(timer);
        options.signal?.removeEventListener("abort", cancel);
      }
    }

    function wait(ms) { return new Promise(resolve => setTimeout(resolve, ms)); }

    async function readCommittedInput() {
      if (isComposing) {
        const committed = await new Promise(resolve => {
          function finish() {
            clearTimeout(timer);
            input.removeEventListener("compositionend", finish);
            resolve(!isComposing);
          }
          const timer = setTimeout(finish, 1200);
          input.addEventListener("compositionend", finish);
        });
        if (!committed) return null;
      }
      // Let the keyboard deliver its final input/autocorrection event.
      await wait(80);
      return isComposing ? null : input.value;
    }

    let connectionEpoch = 0;
    let tokenRejected = false;
    function rejectToken() {
      connectionEpoch++;
      setConnected(false);
      invalidatePrompts();
      if (!tokenRejected) showToast(labels.token_invalid);
      tokenRejected = true;
    }

    async function checkConnection(checkPrompts = false) {
      const epoch = connectionEpoch;
      const poll = checkPrompts ? beginPromptCheck() : null;
      try {
        const url = "/api/health?token=" + encodeURIComponent(token) + (checkPrompts ? "&prompts=true" : "");
        const {response, data} = await fetchWithTimeout(url, {cache:"no-store"});
        if (epoch !== connectionEpoch) return {ok:false, error:"token_invalid"};
        if (checkPrompts && (data?.error === "prompts_disabled" || data?.error === "profile_invalid")) {
          setConnected(true);
          invalidatePrompts();
          return {ok:true};
        }
        if (response.status === 403 || data?.error === "token_invalid") {
          rejectToken();
          return {ok:false, error:"token_invalid"};
        }
        if (response.ok && data?.ok === true) {
          tokenRejected = false;
          setConnected(true);
          if (checkPrompts) acceptPromptCheck(poll, data);
          return {ok:true};
        }
      } catch {
        // Idle network failures only update connection/prompt status.
      }
      if (epoch === connectionEpoch) {
        setConnected(false);
        if (checkPrompts) failPromptCheck(poll);
      }
      return {ok:false, error:""};
    }

    let writingToPC = false;
    function setActionsDisabled(disabled) {
      writingToPC = disabled;
      for (const button of [...sendButtons, replaceToggle, ...app.querySelectorAll("[data-key]")]) {
        button.disabled = disabled;
      }
    }

    function requestId() {
      // randomUUID isn't available on HTTP LAN pages. This is an operation
      // identifier, independent of the message text and the access token.
      return [...crypto.getRandomValues(new Uint8Array(16))].map(n => n.toString(16).padStart(2, "0")).join("");
    }

    async function postAction(path, payload) {
      const unknown = path === "send" ? labels.delivery_unknown : labels.key_unknown;
      const epoch = connectionEpoch;
      try {
        const {response, data} = await fetchWithTimeout("/api/" + path + "?token=" + encodeURIComponent(token), {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({...payload, request_id:requestId()}),
        });
        if (response.status === 403 || data?.error === "token_invalid") {
          rejectToken();
          showToast(labels.token_invalid);
          return null;
        }
        if (epoch === connectionEpoch) setConnected(true);
        if (response.ok && data?.ok === true && !data.error) return data;
        const errors = {
          clipboard_unavailable: labels.clipboard_unavailable,
          too_large: labels.too_large,
          busy: labels.busy,
          target_changed: labels.target_changed,
        };
        showToast(Object.hasOwn(errors, data?.error) ? errors[data.error] : unknown);
      } catch {
        // Never retry a POST automatically. The desktop may already have sent keys.
        if (epoch === connectionEpoch) setConnected(false);
        showToast(unknown);
      }
      return null;
    }

    const draftNotice = document.getElementById("draftNotice");
    let noticeTimeout;
    function notifyDraftKept() {
      draftNotice.textContent = labels.draft_kept;
      clearTimeout(noticeTimeout);
      noticeTimeout = setTimeout(() => { draftNotice.textContent = ""; }, 2500);
    }

    async function sendText(applyAutoEnter, replace, activeButton) {
      if (writingToPC) return;
      const visibleButton = replace ? replaceButton : applyAutoEnter ? dropSendButton : dropButton;
      if (!activeButton || activeButton.hidden) activeButton = visibleButton;
      setActionsDisabled(true);
      const original = activeButton.textContent;
      activeButton.setAttribute("aria-busy", "true");
      activeButton.textContent = labels.sending;
      const saveThis = historyEnabled();
      try {
        // Only guard draft replacement during IME sampling. The user can
        // immediately edit while waiting for the network and desktop.
        clearButton.disabled = historyToggle.disabled = promptsButton.disabled = true;
        const text = await readCommittedInput();
        clearButton.disabled = historyToggle.disabled = promptsButton.disabled = false;
        if (text === null) {
          showToast(labels.confirm_input);
          return;
        }
        if (encoder.encode(text).length > maxTextBytes) {
          updateByteMeter();
          showToast(labels.too_large);
          return;
        }
        const revision = draftRevision;
        const connection = await checkConnection();
        if (!connection.ok) {
          showToast(connection.error === "token_invalid" ? labels.token_invalid : labels.send_failed);
          return;
        }
        const data = await postAction("send", {text, apply_auto_enter:applyAutoEnter, replace});
        if (!data) return;
        if (input.value === text && revision === draftRevision && !isComposing) {
          input.value = "";
          clearPromptUndo();
          draftChanged();
        } else if (input.value) {
          notifyDraftKept();
        }
        if (saveThis) addHistory(text);
        if (data.warning === "clipboard_restore_failed") showToast(labels.clipboard_restore_failed);
      } finally {
        clearButton.disabled = historyToggle.disabled = promptsButton.disabled = false;
        setActionsDisabled(false);
        activeButton.textContent = original;
        activeButton.removeAttribute("aria-busy");
        requestScreenWakeLock();
      }
    }

    async function sendKey(keyName) {
      if (writingToPC) return;
      setActionsDisabled(true);
      try { await postAction("key", { key:keyName }); }
      finally { setActionsDisabled(false); }
    }
"""
