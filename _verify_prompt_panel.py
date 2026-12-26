"""Run python -B _verify_prompt_panel.py with Edge and websocket-client.

Exercise the rendered mobile page in an isolated Edge profile. No TextDrop
server, real library, clipboard or credentials are used. CDP cannot test an IME.
"""
import json
import sys
import tempfile
import time
from pathlib import Path

from _verify_fullscreen import CDP, browser

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from textdrop.library import Prompt, to_payload
from textdrop.mobile_page import render_mobile_page


class Panel(CDP):
    def wait(self, expression):
        for _ in range(100):
            if self.eval(expression):
                return
            time.sleep(.03)
        raise AssertionError(expression)

    def tap(self, selector):
        point = self.eval(f"""(() => {{
            const el = document.querySelector({json.dumps(selector)});
            if (!el) return null;
            const r = el.getBoundingClientRect();
            const x = r.left + r.width / 2, y = r.top + r.height / 2;
            return el.contains(document.elementFromPoint(x, y)) ? [x, y] : null;
        }})()""")
        assert point, f"Missing, clipped or covered: {selector}"
        self.touch(*point)
        time.sleep(.12)

    def swipe_list(self):
        r = self.eval("rect('#promptItems').toJSON()")
        for step in range(7):
            point = {"x": r["x"] + r["width"] / 2, "y": r["y"] + r["height"] * (.8 - step * .08)}
            self.send("Input.dispatchTouchEvent", type="touchMove" if step else "touchStart", touchPoints=[point])
            time.sleep(.03)
        time.sleep(.12)
        self.send("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
        self.wait("app.inert && promptItems.scrollTop > 0")

    def load(self, folder, language, count=42, pins=5):
        rows = [Prompt(str(i), "", f"条目 {i}", f"内容 {i}\n第二行",
                       f"分类{i % 11}", i < pins) for i in range(count)]
        page = folder / f"{language}-{count}-{pins}.html"
        mock = """
        <meta http-equiv="Content-Security-Policy" content="connect-src 'none'">
        <script>
          window.writes = [];
          window.fetch = async url => {
            const path = String(url).split('?')[0];
            if (path === '/api/prompts') return Response.json(FIXTURE);
            if (path === '/api/health') return Response.json({ok:true,prompt_available:AVAILABLE,
              prompt_mode:'quicker',prompt_scope:'fixture',prompt_version:'v1',prompt_error:''});
            writes.push(path);
            if (path === '/api/send' && window.holdSend) await new Promise(done => window.releaseSend = done);
            return Response.json({ok: true});
          };
          window.rect = selector => document.querySelector(selector).getBoundingClientRect();
          window.ids = selector => [...document.querySelectorAll(selector)].map(el => el.dataset.id);
        </script>
        """.replace("FIXTURE", json.dumps(dict(to_payload(rows),scope="fixture",version="v1"))).replace("AVAILABLE",json.dumps(bool(rows)))
        page.write_text(render_mobile_page(language).replace("<head>", "<head>" + mock), encoding="utf-8")
        url = page.as_uri() + "?token=test"
        self.send("Page.navigate", url=url)
        self.wait(f"location.href === {json.dumps(url)} && document.readyState === 'complete'")
        if count:
            self.wait("!promptsButton.hidden")
        return rows


def verify(cdp, folder, width, height, language, theme):
    cdp.send("Emulation.setDeviceMetricsOverride", width=width, height=height,
             deviceScaleFactor=2, mobile=True)
    cdp.send("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": theme}])
    rows = cdp.load(folder, language)
    js, tap = cdp.eval, cdp.tap
    js("textInput.value = '草稿  '")
    tap("#promptsButton")
    assert js("app.inert && rect('#promptSheet').width === innerWidth && rect('#promptSheet').height === innerHeight")
    assert js("""(() => {
        const a = rect('#promptFilter'), b = rect('#promptSheetClose');
        return Math.min(a.width,a.height,b.width,b.height) >= 44 && a.bottom < b.top &&
               a.left > innerWidth * .7 && a.top > innerHeight / 2 && Math.abs(a.x - b.x) < 1;
    })()""")
    tap("#promptSheetClose")
    # A compatibility click used to hit the send button underneath the close icon.
    time.sleep(.35)
    assert js("!app.inert && writes.length === 0 && textInput.value === '草稿  '"), "Close leaked a click"
    tap("#promptsButton")
    pins = js("ids('#promptPins .prompt-pin')")
    assert sorted(pins) == [row.id for row in rows if row.pinned]
    assert js("rect('#promptPins').top > innerHeight * .45 && promptItems.scrollHeight > promptItems.clientHeight")
    assert js("promptPinList.scrollHeight <= promptPinList.clientHeight"), "Fifth pin clipped"
    cdp.swipe_list()
    js("promptItems.scrollTop = promptItems.scrollHeight")
    cdp.wait("""(() => {
        const last = [...promptItems.querySelectorAll('.prompt-item')].at(-1).getBoundingClientRect();
        const box = rect('#promptItems');
        return last.top >= box.top && last.bottom <= box.bottom + 1 && last.bottom <= rect('#promptPins').top + 1;
    })()""")
    tap("#promptPinsToggle")
    assert sorted(js("ids('#promptItems .prompt-item')")) == sorted(row.id for row in rows)
    tap("#promptPinsToggle")
    assert sorted(js("ids('#promptItems .prompt-item')")) == sorted(row.id for row in rows if not row.pinned)
    tap("#promptFilter")
    tap('.prompt-cat[data-cat="分类0"]')
    assert js("promptCatsWrap.hidden && promptFilter.getAttribute('aria-label').includes('分类0')")
    assert sorted(js("ids('#promptItems .prompt-item')")) == sorted(row.id for row in rows if row.category == "分类0")
    assert js("!promptReset.hidden && rect('#promptReset').height >= 44")
    tap("#promptFilter")
    assert js("promptReset.hidden && rect('#promptFooter .prompt-cat').right > innerWidth * .8")
    tap('.prompt-cat[data-cat="分类1"]')
    assert js("promptCategory === '分类1'")
    tap("#promptReset")
    assert js("!promptCategory && promptReset.hidden && !promptPins.hidden && !promptItems.scrollTop")
    tap("#promptFilter")
    tap('.prompt-cat[data-cat="分类0"]')
    tap("#promptAll")
    assert js("ids('#promptItems .prompt-item').length + ids('#promptPins .prompt-pin').length") == len(rows)
    for selector in ("#promptItems .prompt-item", "#promptPins .prompt-pin"):
        index = int(js(f"ids('{selector}')[0]"))
        draft = js("textInput.value")
        tap(selector)
        assert js("!app.inert")
        if not rows[index].pinned:
            assert js("document.activeElement !== textInput"), "Selecting a prompt summoned focus"
        assert js("textInput.value") == draft + "\n" + rows[index].body
        tap("#textInput")
        js("textInput.setSelectionRange(textInput.value.length, textInput.value.length)")
        cdp.send("Input.insertText", text="补充")
        tap("#promptUndo")
        assert js("textInput.value") == draft + "补充"
        assert js("document.activeElement === textInput && writes.length === 0")
        if not rows[index].pinned:
            tap("#promptsButton")
    # Positive control for the no-send assertions above, still using the stub.
    tap("#dropSendButton")
    cdp.wait("writes.length === 1 && writes[0] === '/api/send' && textInput.value === ''")
    print(f"PASS {width}x{height} {language} {theme}")


def verify_touch_changes(cdp, folder):
    js, tap = cdp.eval, cdp.tap
    cdp.load(folder, "zh", count=43)
    js("input.value='草稿'")
    def at(selector, fraction=.5):
        return js(f"""(() => {{
            const r = rect('{selector}');
            return [r.x + r.width * {fraction}, r.y + r.height / 2];
        }})()""")

    for selector, fraction in [("#promptSheetClose", .5), (".prompt-pin:nth-child(5)", .86)]:
        tap("#promptsButton")
        point = at(selector, fraction)
        cdp.touch(*point)
        time.sleep(.07)
        cdp.touch(*point)
        time.sleep(.2)
        assert js("!app.inert && writes.length === 0 && input.value.startsWith('草稿')")
    tap("#promptUndo")
    tap("#promptsButton")
    tap("#promptFilter")
    tap('.prompt-cat[data-cat="分类1"]')
    point = at("#promptReset")
    cdp.touch(*point)
    time.sleep(.07)
    cdp.touch(*point)
    time.sleep(.15)
    assert js("app.inert && !promptCategory && input.value==='草稿'")
    js("""window.reloadMock = () => {
        const original = fetch;
        window.nextData = structuredClone(promptData);
        window.fetch = (url, opts) => url.startsWith('/api/prompts')
          ? Promise.resolve(Response.json(nextData)) : original(url,opts);
    }; reloadMock()""")
    for mutation in ["nextData.items.reverse()", "nextData.items.find(i=>i.pinned).body='新版'"]:
        x,y = at(".prompt-pin")
        cdp.send("Input.dispatchTouchEvent", type="touchStart", touchPoints=[dict(x=x,y=y,id=1)])
        time.sleep(.06)
        js(mutation + ";refreshPrompts();true")
        cdp.wait("pendingRedraw")
        cdp.send("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
        cdp.wait("!pendingRedraw && !!promptNotice.textContent")
        assert js("app.inert && input.value==='草稿' && writes.length===0")
    tap(".prompt-pin")
    assert js(r"input.value==='草稿\n新版'")
    tap("#dropSendButton")
    cdp.wait("writes.length===1 && writes[0]==='/api/send'")
    print("PASS layer changes, same-position taps, refresh during touch and deliberate send")


def main():
    with tempfile.TemporaryDirectory() as tmp, browser(Panel) as cdp:
        folder = Path(tmp)
        cdp.send("Emulation.setTouchEmulationEnabled", enabled=True)
        verify(cdp, folder, 320, 568, "zh", "light")
        verify(cdp, folder, 390, 844, "zh", "dark")
        verify(cdp, folder, 430, 932, "en", "light")
        verify_touch_changes(cdp, folder)
        rows = cdp.load(folder, "zh", count=3, pins=0)
        cdp.eval("window.holdSend = true; textInput.value = '上一条\\n'")
        cdp.tap("#dropSendButton")
        cdp.wait("typeof window.releaseSend === 'function'")
        cdp.tap("#promptsButton")
        assert cdp.eval("!promptPins.offsetHeight && ids('#promptItems .prompt-item').length === 3")
        cdp.tap("#promptItems .prompt-item")
        cdp.eval("releaseSend()")
        cdp.wait("!dropSendButton.disabled")
        assert cdp.eval("textInput.value") == "上一条\n" + rows[0].body, "Late send erased new prompt"
        cdp.tap("#promptUndo")
        assert cdp.eval("textInput.value") == "上一条\n"
        cdp.load(folder, "zh", count=0, pins=0)
        assert cdp.eval("promptsButton.hidden")
        print("PASS no pins, append during pending send, empty library")


if __name__ == "__main__":
    main()
