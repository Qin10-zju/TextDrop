"""Synthetic prompt UI checks. No network, real library or desktop input."""
import tempfile
import time
from pathlib import Path

from _verify_prompt_panel import Panel, browser


def verify_panel(c, folder):
    js, tap = c.eval, c.tap
    rows = c.load(folder, "zh")
    assert js("!promptData && !promptsButton.hidden"), "Bodies fetched before panel open"
    js("input.value='稿  '; input.dispatchEvent(new Event('input'))")
    tap("#promptsButton")
    js("promptItems.scrollTop=600")
    tap("#promptSheetClose")
    tap("#promptsButton")
    assert js("Math.abs(promptItems.scrollTop-600)<2")
    tap("#promptSheetClose")
    js("input.dispatchEvent(new Event('input'))")
    tap("#promptsButton")
    assert js("promptItems.scrollTop===0")
    print("PASS metadata only on first load, cancel/resume scoped to a draft")

    tap("#promptBatchQuick")
    tap(".prompt-pin")
    tap("#promptFilter")
    tap('.prompt-cat[data-cat="分类1"]')
    tap('.prompt-item[data-id="1"]')
    assert js("input.value==='稿  ' && batch.length===2 && app.inert")
    tap("#promptBatchReview")
    assert js("promptSelection.children.length===2 && promptScroll.inert")
    tap("#promptSelection button")
    assert js("promptSelection.children.length===1 && batch[0].id==='1'")
    tap("#promptBatchBack")
    tap("#promptReset")
    tap('.prompt-pin[data-id="0"]')
    tap("#promptBatchAdd")
    assert js("!app.inert && !batch && !writes.length")
    assert js("input.value") == "稿  \n" + rows[1].body + "\n" + rows[0].body
    tap("#promptUndo")
    assert js("input.value==='稿  ' && !writes.length")
    tap("#promptsButton")
    tap("#promptFilter")
    tap("#promptBatch")
    tap(".prompt-pin")
    tap("#promptBatchCancel")
    assert js("batch===null && app.inert && input.value==='稿  '")
    tap("#promptSheetClose")
    print("PASS ordered multi-select across categories, review, remove, add, undo and cancel")

    js(r"""insertPrompt({title:"Template", body:"{{first}}\n"+"text ".repeat(400)+"{{second}}"})""")
    tap("#promptLocate")
    assert js("input.value.slice(input.selectionStart,input.selectionEnd)==='{{first}}' && input.scrollTop<80")
    tap("#promptLocate")
    assert js("input.value.slice(input.selectionStart,input.selectionEnd)==='{{second}}' && input.scrollTop>200")
    assert js("document.activeElement!==input && !writes.length")
    tap("#promptUndo")
    assert js("input.value==='稿  ' && promptConfirm.hidden")
    print("PASS optional template field navigation, no focus change or unexpected writes")


def verify_freshness(c, folder):
    js, tap = c.eval, c.tap
    c.load(folder, "en", pins=0)
    tap("#promptsButton")
    tap("#promptFilter")
    tap("#promptBatch")
    tap(".prompt-item")
    js("""const originalFetch=window.fetch;
        const next = structuredClone(promptData);
        next.items.find(row=>row.id===batch[0].id).body="new";
        window.fetch=async(url,opts)=>url.includes('/prompts')?Response.json(next):originalFetch(url,opts);
        refreshPrompts()""")
    c.wait("batch.length===0 && promptBatchAdd.disabled")
    tap("#promptBatchCancel")
    js("""window.fetch=async(url,opts)=>url.includes('/prompts')?
          new Response(new ReadableStream({start(controller){window.stream=controller}})):originalFetch(url,opts);
        refreshPrompts()""")
    time.sleep(3.25)
    c.wait("!promptRequest && !promptCache.hidden && promptWarning")
    js("stream.close(); window.fetch=originalFetch; refreshPrompts()")
    c.wait("!promptRequest && promptCache.hidden && !promptWarning")
    print("PASS changed multi-selection invalidated, response deadline, persistent stale notice and recovery")

    js("""window.fetch=async(url,opts)=>{
          if(url.includes('/prompts')) await new Promise(done=>window.finish=done);
          return originalFetch(url,opts)
        }; refreshPrompts();
        acceptPromptCheck(beginPromptCheck(),{prompt_mode:'off',prompt_available:false});
        finish();""")
    time.sleep(.2)
    assert js("!promptData && promptsButton.hidden && !promptSheet.querySelector('[data-id]')")
    js("""window.fetch=originalFetch;
        acceptPromptCheck(beginPromptCheck(),{prompt_mode:'quicker',prompt_available:true,
          prompt_scope:'fixture',prompt_version:'v1'});""")
    c.wait("promptData && !promptsButton.hidden")
    js("""window.fetch=async(url,opts)=>{
          if(url.includes('/health')) return Response.json({error:'token_invalid'},{status:403});
          await new Promise(done=>window.finish=done);
          return originalFetch(url,opts)
        }; refreshPrompts(); checkConnection(true)""")
    c.wait("promptsButton.hidden && !promptData")
    js("finish()")
    time.sleep(.2)
    assert js("!promptData && promptsButton.hidden && !promptSheet.querySelector('[data-id]') && !writes.length")
    print("PASS disabled sharing and invalidated token both reject late replies")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, browser(Panel) as client:
        client.send("Emulation.setTouchEmulationEnabled", enabled=True)
        client.send("Emulation.setDeviceMetricsOverride", width=390, height=844, mobile=True, deviceScaleFactor=1)
        verify_panel(client, Path(tmp))
        client.send("Emulation.setDeviceMetricsOverride", width=320, height=568, mobile=True, deviceScaleFactor=1)
        verify_freshness(client, Path(tmp))
