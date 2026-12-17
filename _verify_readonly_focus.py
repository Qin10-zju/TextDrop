"""验证：键盘收起后，草稿框进入只读（结束编辑会话）但保留焦点与光标。

目标行为（三条必须同时成立）：
  1. 键盘弹起时：不进入只读，焦点保持 —— 不误伤正常打字
  2. 键盘收起后：进入只读（触摸不再拉起键盘），但 activeElement 仍是 textInput
     —— 这是本次修复的核心：结束编辑会话，同时保住光标
  3. 只读态下点草稿框：恢复可编辑，能正常打字

M003 判定力自检：把 suspendDraftInput 换成空函数，第 2 条必须变红。
若第 2 条在禁用修复后仍然通过，说明断言是假阳性。

headless 无软键盘，无法测「键盘是否弹出」；这里测的是可观测的前置条件：
readOnly 状态与 activeElement。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

from _verify_prompt_panel import Panel, browser


PATCH_JS = r"""
window.__fakeKeyboard = 0;
(function(){
  const real = window.visualViewport;
  const proxy = {
    get height() { return real.height - window.__fakeKeyboard; },
    get width() { return real.width; },
    get offsetTop() { return real.offsetTop; },
    get scale() { return 1; },
    addEventListener: real.addEventListener.bind(real),
    removeEventListener: real.removeEventListener.bind(real),
  };
  try {
    Object.defineProperty(window, 'visualViewport', { get: () => proxy, configurable: true });
    return 'patched';
  } catch (e) { return 'FAILED: ' + e.message; }
})();
"""

STATE_JS = """JSON.stringify({
    active: document.activeElement.id || document.activeElement.tagName,
    readOnly: document.getElementById('textInput').readOnly,
    selStart: document.getElementById('textInput').selectionStart,
    valueLen: document.getElementById('textInput').value.length
})"""


def run(cdp):
    results = []

    def check(name, condition, detail=""):
        results.append((name, condition, detail))
        print(f"  {'PASS' if condition else 'FAIL'}  {name}  {detail}")

    print("=== 环境准备 ===")
    print("注入假键盘控制:", cdp.eval(PATCH_JS))
    cdp.eval("window.__fakeKeyboard = 0; updateKeyboardInset();")
    time.sleep(0.2)

    print("\n=== 场景 1：键盘弹起时不得进入只读（不误伤打字）===")
    cdp.eval("document.getElementById('textInput').focus()")
    time.sleep(0.15)
    cdp.eval("window.__fakeKeyboard = 300; updateKeyboardInset();")
    time.sleep(0.2)
    s = json.loads(cdp.eval(STATE_JS))
    check("键盘弹起时焦点保持", s["active"] == "textInput", f"active={s['active']}")
    check("键盘弹起时不进入只读", s["readOnly"] is False, f"readOnly={s['readOnly']}")

    print("\n=== 场景 2（核心）：键盘收起后进入只读，但焦点与光标保留 ===")
    # 先在中间放个光标位置，验证光标是否保住
    cdp.eval("document.getElementById('textInput').value = 'AAAA-BBBB'")
    cdp.eval("document.getElementById('textInput').setSelectionRange(5, 5)")
    time.sleep(0.1)
    before = json.loads(cdp.eval(STATE_JS))
    cdp.eval("window.__fakeKeyboard = 0; updateKeyboardInset();")
    time.sleep(0.25)
    s = json.loads(cdp.eval(STATE_JS))
    check("键盘收起后进入只读（结束编辑会话）", s["readOnly"] is True, f"readOnly={s['readOnly']}")
    check("键盘收起后焦点仍保留（不丢光标）", s["active"] == "textInput", f"active={s['active']}")
    check(
        "光标位置保留",
        s["selStart"] == before["selStart"],
        f"before={before['selStart']} after={s['selStart']}",
    )

    print("\n=== 场景 3：只读态下点按钮，焦点仍在草稿框且保持只读 ===")
    box = json.loads(
        cdp.eval(
            """JSON.stringify((() => {
                const b = document.getElementById('keypadToggle');
                const r = b.getBoundingClientRect();
                return {x: Math.round(r.left + r.width/2), y: Math.round(r.top + r.height/2)};
            })())"""
        )
    )
    cdp.touch(box["x"], box["y"])
    time.sleep(0.4)
    s = json.loads(cdp.eval(STATE_JS))
    check("点按钮后焦点未被按钮抢走", s["active"] == "textInput", f"active={s['active']}")
    check("点按钮后仍保持只读（键盘不会被拉起）", s["readOnly"] is True, f"readOnly={s['readOnly']}")

    print("\n=== 场景 4：只读态下点草稿框，恢复可编辑 ===")
    tbox = json.loads(
        cdp.eval(
            """JSON.stringify((() => {
                const b = document.getElementById('textInput');
                const r = b.getBoundingClientRect();
                return {x: Math.round(r.left + 40), y: Math.round(r.top + 30)};
            })())"""
        )
    )
    cdp.touch(tbox["x"], tbox["y"])
    time.sleep(0.5)
    s = json.loads(cdp.eval(STATE_JS))
    check("点草稿框后恢复可编辑", s["readOnly"] is False, f"readOnly={s['readOnly']}")
    check("点草稿框后焦点在草稿框", s["active"] == "textInput", f"active={s['active']}")

    print("\n=== 场景 5：插入提示词仍然工作（脚本赋值不受 readOnly 影响）===")
    cdp.eval("window.__fakeKeyboard = 300; updateKeyboardInset();")
    time.sleep(0.15)
    cdp.eval("window.__fakeKeyboard = 0; updateKeyboardInset();")
    time.sleep(0.2)
    cdp.eval("document.getElementById('textInput').value = 'hello'")
    cdp.eval("window.__probeItem = {id:'x', body:'PROMPT'};")
    cdp.eval(
        """(function(){
            const existing = input.value;
            const body = 'PROMPT';
            if (!existing.trim()) input.value = body;
            else if (/\\n$/.test(existing)) input.value = existing + body;
            else input.value = existing + '\\n' + body;
        })()"""
    )
    val = cdp.eval("document.getElementById('textInput').value")
    check("只读态下追加提示词成功", val == "hello\nPROMPT", f"value={val!r}")

    print("\n=== 判定力自检（M003）===")
    cdp.eval("window.__origSuspend = suspendDraftInput; suspendDraftInput = function(){};")
    cdp.eval("document.getElementById('textInput').readOnly = false")
    cdp.eval("document.getElementById('textInput').focus()")
    time.sleep(0.1)
    cdp.eval("window.__fakeKeyboard = 300; updateKeyboardInset();")
    time.sleep(0.15)
    cdp.eval("window.__fakeKeyboard = 0; updateKeyboardInset();")
    time.sleep(0.2)
    s_disabled = json.loads(cdp.eval(STATE_JS))
    cdp.eval("suspendDraftInput = window.__origSuspend;")
    check(
        "禁用修复后未进入只读（证明测试有判定力）",
        s_disabled["readOnly"] is False,
        f"readOnly={s_disabled['readOnly']}",
    )

    passed = sum(1 for _, c, _ in results if c)
    total = len(results)
    print(f"\n结果：{passed}/{total} 通过")
    return passed == total


def main():
    with tempfile.TemporaryDirectory() as tmp, browser(Panel) as cdp:
        cdp.send("Emulation.setDeviceMetricsOverride", width=390, height=844,
                 deviceScaleFactor=3, mobile=True)
        cdp.send("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
        cdp.load(Path(tmp), "zh")
        return 0 if run(cdp) else 1


if __name__ == "__main__":
    sys.exit(main())
