"""Edge touch regression for temporary undo of a manual draft clear.

Run .venv/Scripts/python.exe -B _verify_draft_clear.py. All requests are stubbed.
"""
import tempfile
import time
from pathlib import Path

from _verify_prompt_panel import Panel, browser


def verify_layout(c, folder, width, height, lang, theme):
    c.send("Emulation.setDeviceMetricsOverride", width=width, height=height,
           deviceScaleFactor=1, mobile=True)
    c.send("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": theme}])
    c.load(folder, lang, count=width // 10)
    js, tap = c.eval, c.tap
    tap("#clearButton")
    assert js("!clearedDraft && clearButton.textContent===labels.clear_draft")
    js(r"""addHistory('记录');
        window.historyBefore = localStorage.getItem(HISTORY_KEY);
        input.value = '  口述 👋\n'.repeat(46) + '  ';
        input.setSelectionRange(8, 17, 'backward');
        input.scrollTop = 75;
        window.snapshot = () => [input.value,input.selectionStart,input.selectionEnd,
            input.selectionDirection,input.scrollTop];
        window.original = snapshot();
        window.box = () => [clearButton.offsetWidth,clearButton.offsetHeight,input.clientHeight];
        window.beforeClear = box()""")
    tap("#clearButton")
    assert js("""clearedDraft && !input.value && clearButton.textContent===labels.undo_clear &&
        document.activeElement!==input && localStorage.getItem(HISTORY_KEY)===historyBefore &&
        clearButton.scrollWidth<=clearButton.clientWidth && String(box())===String(beforeClear)""")
    tap("#clearButton")
    assert js("""!clearedDraft && document.activeElement!==input && !writes.length &&
        JSON.stringify(snapshot())===JSON.stringify(original)""")
    print("PASS undo text, selection, scroll, focus and layout", width, lang, theme)


def verify_interactions(c):
    js, tap = c.eval, c.tap
    tap("#textInput")
    js("input.value='原文';input.readOnly=true")
    tap("#clearButton")
    tap("#clearButton")
    assert js("document.activeElement===input && input.readOnly && input.value==='原文'")
    tap("#textInput")
    tap("#clearButton")
    assert js("document.activeElement===input && !input.readOnly")
    c.send("Input.insertText", text="重说")
    assert js("!clearedDraft && input.value==='重说'")
    tap("#clearButton")
    tap("#historyToggle")
    tap(".htext")
    assert js("!clearedDraft && input.value==='记录'")
    tap("#clearButton")
    tap("#promptsButton")
    tap(".prompt-pin")
    assert js("!clearedDraft && !!input.value && !promptConfirm.hidden")
    tap("#promptUndo")
    assert js("!input.value && !clearedDraft && !writes.length")
    js("input.value='旧口述'")
    tap("#clearButton")
    # A new IME result lands after pressing Undo, before the click is dispatched.
    x, y = js("""[clearButton.getBoundingClientRect().x+25,clearButton.getBoundingClientRect().y+20]""")
    c.send("Input.dispatchTouchEvent", type="touchStart", touchPoints=[dict(x=x,y=y,id=1)])
    js("""input.dispatchEvent(new CompositionEvent('compositionstart'));
        input.value='新口述';input.dispatchEvent(new InputEvent('input'));
        input.dispatchEvent(new CompositionEvent('compositionend'))""")
    c.send("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
    time.sleep(.25)
    assert js("!clearedDraft && input.value==='新口述' && !writes.length")
    print("PASS read-only input, new dictation, history, prompt and mid-touch composition")

    tap("#clearButton")
    js("window.dispatchEvent(new Event('pagehide'))")
    assert js("!clearedDraft && !input.value && !writes.length")
    js("input.value='已过期'")
    tap("#clearButton")
    time.sleep(8.15)
    assert js("!clearedDraft && !input.value && clearButton.textContent===labels.clear_draft && !writes.length")
    js("input.value='回执测试';holdSend=true")
    tap("#dropSendButton")
    c.wait("!!window.releaseSend")
    tap("#clearButton")
    tap("#clearButton")
    js("releaseSend()")
    c.wait("!dropSendButton.disabled")
    assert js("input.value==='回执测试' && writes.length===1 && !clearedDraft")
    js("holdSend=false")
    tap("#dropButton")
    c.wait("!dropButton.disabled")
    assert js("!input.value && !clearedDraft && writes.length===2")
    print("PASS expiry, page exit, late send receipt and successful automatic clear")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, browser(Panel) as client:
        client.send("Emulation.setTouchEmulationEnabled", enabled=True)
        for screen in [(320,400,"zh","dark"), (430,932,"en","light"), (390,844,"zh","light")]:
            verify_layout(client, Path(tmp), *screen)
        verify_interactions(client)
