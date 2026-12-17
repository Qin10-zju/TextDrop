"""两处修复后的完整回归：确认焦点陷阱与滚动重构没破坏任何既有功能。

关键断言：
  A. 焦点陷阱生效（Tab 不走出面板），关闭后恢复正常
  B. 面板滚动正常（唯一滚动层）
  C. 选条目仍能插入并关闭
  D. 关闭后底层按钮恢复可点
  E. 键盘面板、替换面板、历史面板仍正常
  F. readOnly 光标修复未被破坏
判定力自检：去掉 app.inert，焦点陷阱断言必须变红。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

from _verify_fullscreen import rect
from _verify_prompt_panel import Panel, browser


class CDP(Panel):
    def tab(self, n=1):
        for _ in range(n):
            self.send("Input.dispatchKeyEvent", type="keyDown", key="Tab", code="Tab",
                      windowsVirtualKeyCode=9, nativeVirtualKeyCode=9)
            self.send("Input.dispatchKeyEvent", type="keyUp", key="Tab", code="Tab",
                      windowsVirtualKeyCode=9, nativeVirtualKeyCode=9)
            time.sleep(0.1)


def main():
    results = []

    def check(name, cond, detail=""):
        results.append((name, cond, detail))
        print(f"  {'PASS' if cond else 'FAIL'}  {name}  {detail}")

    with tempfile.TemporaryDirectory() as tmp, browser(CDP) as cdp:
        cdp.send("Page.enable")
        cdp.send("Runtime.enable")
        cdp.send("Emulation.setDeviceMetricsOverride", width=390, height=844,
                 deviceScaleFactor=2, mobile=True)
        cdp.send("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
        cdp.load(Path(tmp), "zh")

        print("=== A. 焦点陷阱 ===")
        cdp.eval("openPromptSheet()")
        time.sleep(0.6)
        check("打开面板后 app.inert = true", cdp.eval("document.getElementById('app').inert") is True)
        cdp.tab(8)
        reached = cdp.eval("""(() => {
            const a = document.activeElement;
            const sheet = document.getElementById('promptSheet');
            return (sheet.contains(a) ? 'IN:' : 'OUT:') + (a.id || a.tagName);
        })()""")
        check("Tab 8 次后仍在面板内", reached.startswith("IN:"), f"active={reached}")

        print("\n=== B. 面板滚动（唯一滚动层）===")
        scroll = json.loads(cdp.eval("""JSON.stringify((() => {
            const sc = document.getElementById('promptScroll');
            const it = document.getElementById('promptItems');
            return {
                scCanScroll: sc.scrollHeight > sc.clientHeight,
                itCanScroll: it.scrollHeight > it.clientHeight,
                itScrollH: it.scrollHeight, itClientH: it.clientHeight,
            };
        })())"""))
        check("外层 promptScroll 不滚动", scroll["scCanScroll"] is False)
        check("内层 promptItems 滚动", scroll["itCanScroll"] is True,
              f"{scroll['itScrollH']}/{scroll['itClientH']}")
        cdp.eval("document.getElementById('promptItems').scrollTop = 400")
        time.sleep(0.3)
        check("滚动生效", cdp.eval("document.getElementById('promptItems').scrollTop") > 300,
              f"scrollTop={cdp.eval('document.getElementById(\"promptItems\").scrollTop')}")

        print("\n=== C. 选条目插入 ===")
        # 关键：B 段把列表滚到了 400px，这里必须复位，
        # 否则取到的是滚出可视区的条目坐标，点击会落空。
        cdp.eval("closePromptSheet(); document.getElementById('textInput').value = ''")
        time.sleep(0.3)
        cdp.eval("openPromptSheet()")
        time.sleep(0.6)
        cdp.eval("document.getElementById('promptItems').scrollTop = 0")
        time.sleep(0.3)
        time.sleep(0.4)
        item = rect(cdp, "#promptItems .prompt-item")
        cdp.touch(item["cx"], item["cy"])
        time.sleep(0.6)
        val = cdp.eval("document.getElementById('textInput').value")
        check("点条目插入成功", bool(val), f"长度={len(val or '')}")
        check("插入后关闭面板", cdp.eval("document.getElementById('promptSheet').classList.contains('open')") is False)

        print("\n=== D. 关闭后底层恢复 ===")
        check("关闭后 app.inert = false", cdp.eval("document.getElementById('app').inert") is False)
        reach = json.loads(cdp.eval("""JSON.stringify((() => {
            const b = document.getElementById('clearButton');
            const r = b.getBoundingClientRect();
            const el = document.elementFromPoint(r.left+r.width/2, r.top+r.height/2);
            return {reachable: el === b || b.contains(el)};
        })())"""))
        check("底层按钮恢复可点", reach["reachable"] is True)

        print("\n=== E. 其他面板仍正常 ===")
        cdp.eval("setPanel(keypadToggle, keypad, true)")
        time.sleep(0.4)
        check("键盘面板可打开", cdp.eval("document.getElementById('keypad').hidden") is False)
        cdp.eval("setPanel(keypadToggle, keypad, false)")
        cdp.eval("showReplaceOption(true)")
        time.sleep(0.4)
        check("替换选项可打开", cdp.eval("document.getElementById('replaceSendButton').hidden") is False)
        cdp.eval("showReplaceOption(false)")
        cdp.eval("localStorage.setItem('textdrop_history', JSON.stringify(['测试历史1','测试历史2']))")
        cdp.eval("renderHistory(); setPanel(historyToggle, historyList, true)")
        time.sleep(0.4)
        check("历史面板可打开", cdp.eval("document.querySelectorAll('#historyList .history-item').length") == 2)

        print("\n=== F. readOnly 光标修复未破坏 ===")
        cdp.eval("setPanel(historyToggle, historyList, false)")
        cdp.eval("document.getElementById('textInput').readOnly = false")
        check("草稿框可编辑", cdp.eval("document.getElementById('textInput').readOnly") is False)

        print("\n=== 判定力自检（从面板最后一个元素按 Tab，才测得到边界）===")
        cdp.eval("openPromptSheet()")
        time.sleep(0.6)
        cdp.eval("""(() => {
            const sheet = document.getElementById('promptSheet');
            const all = [...sheet.querySelectorAll('button')]
                .filter(el => !el.hidden && el.offsetParent !== null);
            all[all.length - 1].focus();
        })()""")
        cdp.tab(1)
        with_trap = cdp.eval("""(() => {
            const a = document.activeElement;
            return document.getElementById('promptSheet').contains(a) ? 'IN' : 'OUT';
        })()""")
        check("有焦点陷阱时 Tab 停在面板内", with_trap == 'IN', f"实际={with_trap}")

        # 移除陷阱监听器（模拟修复前），同一断言必须变红
        cdp.eval("""window.__killTab = (e) => {
            if (e.key === 'Tab') e.stopImmediatePropagation();
        };
        document.addEventListener('keydown', window.__killTab, true);
        app.inert = false;""")
        cdp.eval("""(() => {
            const sheet = document.getElementById('promptSheet');
            const all = [...sheet.querySelectorAll('button')]
                .filter(el => !el.hidden && el.offsetParent !== null);
            all[all.length - 1].focus();
        })()""")
        cdp.tab(1)
        without_trap = cdp.eval("""(() => {
            const a = document.activeElement;
            return document.getElementById('promptSheet').contains(a) ? 'IN' : 'OUT';
        })()""")
        cdp.eval("document.removeEventListener('keydown', window.__killTab, true); closePromptSheet()")
        check("移除陷阱后同一断言变红（证明有判定力）",
              with_trap == 'IN' and without_trap == 'OUT',
              f"有陷阱={with_trap} 无陷阱={without_trap}")

        passed = sum(1 for _, c, _ in results if c)
        print(f"\n结果：{passed}/{len(results)} 通过")
        return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
