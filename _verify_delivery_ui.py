"""Isolated Edge touch checks. All requests, drafts and key events use fixtures."""

import tempfile
import time
from pathlib import Path

from _verify_prompt_panel import Panel, browser


def resize(client, width, height):
    client.send("Emulation.setDeviceMetricsOverride", width=width, height=height,
                deviceScaleFactor=1, mobile=True)
    client.wait(f"innerWidth==={width} && innerHeight==={height}")
    time.sleep(.08)


def setup(client, folder, language="zh"):
    client.send("Emulation.setDeviceMetricsOverride", width=390, height=844,
                deviceScaleFactor=1, mobile=True)
    client.load(folder, language, count=5)
    client.eval("""
        localStorage.clear();
        renderHistory();
        window.typed = text => {
          input.value = text;
          input.dispatchEvent(new InputEvent("input"));
        };
        window.commands = [];
        const fixture = fetch;
        window.fetch = async (url, options) => {
          if (url.includes('/health')) {
            if (window.offline) throw new TypeError("offline");
            if (window.holdHealth) await new Promise(done => window.resumeHealth = done);
            return fixture(url, options);
          }
          if (url.includes('/prompts')) return fixture(url, options);
          commands.push(JSON.parse(options.body));
          if (window.reply) return window.reply(options);
          return fixture(url, options);
        };
        true
    """)


def verify_order(c):
    js, tap, wait = c.eval, c.tap, c.wait
    js("typed('A'); window.holdHealth = true")
    tap("#dropButton")
    wait("typeof window.resumeHealth==='function'")
    assert js("""dropButton.textContent===labels.sending && dropSendButton.textContent===labels.drop_and_send &&
        Array.from(document.querySelectorAll('[data-key]')).every(b=>b.disabled)""")
    tap('[data-key="enter"]')
    assert js("!commands.length")
    js("window.holdHealth=false;resumeHealth()")
    wait("!writingToPC")
    assert js("commands.length===1 && commands[0].text==='A' && !commands[0].apply_auto_enter && !input.value")
    assert js("""Array.from(document.querySelectorAll('[data-key]')).every(b=>!b.disabled) &&
        sendButtons.every(b=>!b.disabled && !b.hasAttribute('aria-busy'))""")
    tap('[data-key="enter"]')
    wait("!writingToPC")
    assert js("commands.length===2 && commands[1].key==='enter'")
    js("typed('A')")
    tap("#replaceToggle")
    tap("#replaceSendButton")
    wait("!writingToPC")
    assert js("""commands.length===3 && commands[2].apply_auto_enter && commands[2].replace &&
      commands.every(c=>/^[0-9a-f]{32}$/.test(c.request_id)) &&
      new Set(commands.map(c=>c.request_id)).size===3""")
    print("PASS pending sends block PC keys, real actions get distinct IDs")


def verify_receipts(c):
    js, tap, wait = c.eval, c.tap, c.wait
    js("typed('unconfirmed'); saveHistory([]); commands.length=0")
    for reply, expected in [
        ("new Response('{')", "delivery_unknown"),
        ("Response.json({ok:false})", "delivery_unknown"),
        ("Response.json({error:'delivery_uncertain'},{status:409})", "delivery_unknown"),
        ("Response.json({error:'busy'},{status:409})", "busy"),
        ("Response.json({error:'target_changed'},{status:409})", "target_changed"),
        ("Response.json({error:'too_large'},{status:413})", "too_large"),
    ]:
        js(f"window.reply=()=>{reply}")
        tap("#dropSendButton")
        wait("!writingToPC")
        assert js(f"toast.textContent===labels.{expected} && input.value==='unconfirmed' && !loadHistory().length")
        js("hideToast()")
    assert js("commands.length===6 && statusText.textContent===labels.connected")
    js("""window.reply=opts=>{
        window.sig=opts.signal;
        return new Response(new ReadableStream({start(controller){window.endBody=()=>controller.close()}}));
    }""")
    tap("#dropButton")
    wait("!!window.sig")
    time.sleep(.5)
    wait("!writingToPC")
    assert js("""sig.aborted && commands.length===7 && input.value==='unconfirmed' &&
        !loadHistory().length && toast.textContent===labels.delivery_unknown""")
    js("endBody();hideToast(); window.reply=()=>Response.json({ok:true,warning:'clipboard_restore_failed'})")
    tap("#dropButton")
    wait("!writingToPC")
    assert js("!input.value && loadHistory()[0]==='unconfirmed' && toast.textContent===labels.clipboard_restore_failed")
    js("hideToast(); window.reply=null; window.offline=true; checkConnection(true)")
    wait("statusText.textContent===labels.disconnected")
    assert js("!toastBackdrop.classList.contains('show')")
    js("window.offline=false")
    print("PASS incomplete, stalled, uncertain and refused responses, warning and quiet offline check")


def verify_draft(c):
    js, tap, wait = c.eval, c.tap, c.wait
    js("""commands.length=0; typed('interim');
       input.dispatchEvent(new CompositionEvent('compositionstart'));""")
    tap("#dropButton")
    wait("!writingToPC")
    assert js("!commands.length && input.value==='interim' && toast.textContent===labels.confirm_input")
    js("hideToast()")
    tap("#dropButton")
    assert js("writingToPC && !commands.length")
    js("typed('final');input.dispatchEvent(new CompositionEvent('compositionend'))")
    wait("!writingToPC")
    assert js("!input.value && commands.length===1 && commands[0].text==='final'")
    js("typed('final');window.holdSend=true;window.releaseSend=null")
    tap("#dropButton")
    wait("!!window.releaseSend")
    js("typed('new')")
    tap("#historyToggle")
    tap(".htext")
    js("window.holdSend=false;releaseSend()")
    wait("!writingToPC")
    assert js("input.value==='final' && clearButton.textContent===labels.undo_restore")
    tap("#clearButton")
    assert js("input.value==='new' && !clearedDraft")
    js("typed('文'.repeat(34000))")
    assert js("!byteMeter.hidden && byteMeter.textContent.includes('400')")
    js("typed('文'.repeat(34200))")
    tap("#dropButton")
    wait("!writingToPC")
    assert js("commands.length===2 && toast.textContent===labels.too_large && input.value.length===34200")
    js("hideToast();typed('')")
    assert js("byteMeter.hidden")
    print("PASS unfinished and committed IME, late receipt after same-text recall, UTF-8 limit")


def verify_history(c):
    js, tap, wait = c.eval, c.tap, c.wait
    js("saveHistory(['A','B']);renderHistory();typed('keep me')")
    tap("#historyToggle")
    # Another tab writes a newer entry before this page receives its storage event.
    js("saveHistory(['C','A','B'])")
    tap(".hdel")
    assert js("JSON.stringify(loadHistory())===JSON.stringify(['C','B'])")
    js("""saveHistory(['D','C','B']);window.dispatchEvent(new StorageEvent('storage',{key:HISTORY_KEY}))""")
    assert js("historyEntries.firstElementChild.firstElementChild.textContent==='D'")
    tap("#historySave")
    assert js("!historyEnabled() && loadHistory().length===3")
    tap("#historyClear")
    assert js("loadHistory().length===3")
    tap("#historyClear")
    assert js("!loadHistory().length && input.value==='keep me'")
    tap("#historyToggle")
    tap("#dropButton")
    wait("!writingToPC")
    assert js("!input.value && !loadHistory().length")
    tap("#historyToggle")
    tap("#historySave")
    assert js("historyEnabled()")
    tap("#historyToggle")
    print("PASS history opt-out, clear confirmation, cross-tab deletion and storage sync")


def verify_layout(c, folder):
    for language, width, height in [("zh", 390, 290), ("en", 320, 290)]:
        setup(c, folder, language)
        c.eval("insertPrompt({title:'Example',body:'Example {{field}}'})")
        resize(c, width, height)
        assert c.eval("""app.classList.contains('tight') && input.clientHeight>=60 &&
            rect('#dropSendButton').bottom<=innerHeight &&
            [promptUndo,wakeLockButton,historyToggle,clearButton].every(el=>{
                const r=el.getBoundingClientRect();return r.width>=44 && r.height>=44 &&
                    el.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))
            })""")
        if c.eval("!!document.querySelector('#promptLocate:not([hidden])')"):
            assert c.eval("rect('#promptLocate').width>=44 && rect('#promptLocate').height>=44")
        c.tap("#promptUndo")
        assert c.eval("!input.value")
        c.eval("""insertPrompt({title:'Title'.repeat(50),body:'{{field}}'+'A'.repeat(102400)});""")
        assert c.eval("""!byteMeter.hidden && input.clientHeight>=60 && rect('#byteMeter').right<=innerWidth &&
            document.body.scrollWidth===innerWidth""")
        c.tap("#promptUndo")
        c.tap("#historyToggle")
        assert c.eval("!!historyEntries.querySelector('.history-empty') && historyClear.disabled")
        c.eval("addHistory('long text '.repeat(1000))")
        c.tap(".htext")
        assert c.eval("input.value.length===10000 && !clearedDraft")
    resize(c, 390, 844)
    resize(c, 844, 390)
    assert c.eval("!__keyboardState.shown && __keyboardState.baseline===390")
    resize(c, 844, 170)
    assert c.eval("__keyboardState.shown")
    resize(c, 844, 390)
    assert c.eval("!__keyboardState.shown")
    print("PASS short screens, undo, touch targets and baseline reset on rotation")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, browser(Panel) as client:
        client.send("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
        setup(client, Path(tmp))
        verify_order(client)
        verify_receipts(client)
        verify_draft(client)
        verify_history(client)
        verify_layout(client, Path(tmp))
