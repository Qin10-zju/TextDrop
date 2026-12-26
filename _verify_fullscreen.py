"""全屏提示词面板回归。访问本机首页，词库和所有 API 使用隔离的固定样本。"""
import json
import os
import sys
import tempfile
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path

from _edge_job import edge_job

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
W, H = 390, 844

# 固定 11 个分类、42 条提示词和 5 个置顶。截图、日志、浏览器缓存均不接触真实词库。
FIXTURE = """
(() => {
    const categories = ['代码审查', '项目维护', '写作', '验证', '会话交接', '部署',
                        '长任务', '需求设计', '实现与排障', '资料调研', '未分类'];
    const items = [];
    [9, 7, 3, 1, 3, 2, 3, 4, 6, 3, 1].forEach((total, group) => {
        for (let index = 0; index < total; index++) {
            const id = String(items.length + 1);
            items.push({id, category:categories[group], code:'', title:'示例提示词 ' + id,
                        body:'这是用于测试显示范围与触摸追加的合成内容。' + id,
                        pinned:index < ([3, 1, 0, 0, 1][group] || 0)});
        }
    });
    window.__unexpectedWrites = 0;
    window.fetch = async (url, options = {}) => {
        const path = String(url).split('?')[0];
        if ((options.method || 'GET') === 'GET') {
            if (path === '/api/health') return Response.json({ok:true,prompt_available:true,prompt_mode:'quicker',prompt_scope:'fixture',prompt_version:'v1',prompt_error:''});
            if (path === '/api/prompts') return Response.json({items,categories,scope:'fixture',version:'v1'});
        }
        window.__unexpectedWrites++;
        return Response.json({ok:false}, {status:403});
    };
})();
"""


class CDP:
    def __init__(self, ws_url):
        from websocket import create_connection
        self.ws = create_connection(ws_url, timeout=30, suppress_origin=True)
        self._id = 0

    def send(self, method, **params):
        self._id += 1
        mid = self._id
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})

    def eval(self, expr):
        r = self.send("Runtime.evaluate", expression=expr, returnByValue=True)
        if r.get("exceptionDetails"):
            raise RuntimeError(r["exceptionDetails"]["exception"].get("description"))
        return r.get("result", {}).get("value")

    def touch(self, x, y):
        self.send("Input.dispatchTouchEvent", type="touchStart",
                  touchPoints=[{"x": x, "y": y, "id": 1, "radiusX": 6, "radiusY": 6, "force": 1}])
        time.sleep(0.06)
        self.send("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])

    def close(self):
        self.ws.close(timeout=1)

    def close_browser(self):
        # The CDP endpoint belongs to our new, private user-data-dir. Don't wait
        # for a response on the socket that Browser.close itself disconnects.
        from websocket import WebSocketException
        try:
            self.ws.settimeout(1)
            self._id += 1
            self.ws.send(json.dumps({"id": self._id, "method": "Browser.close"}))
        except (OSError, WebSocketException):
            pass  # The job still owns every process if CDP has disconnected.
        finally:
            self.close()


def rect(cdp, sel):
    return json.loads(cdp.eval(f"""JSON.stringify((() => {{
        const el = document.querySelector({sel!r});
        if (!el) return null;
        const r = el.getBoundingClientRect();
        return {{x: Math.round(r.left), y: Math.round(r.top),
                 w: Math.round(r.width), h: Math.round(r.height),
                 cx: Math.round(r.left+r.width/2), cy: Math.round(r.top+r.height/2)}};
    }})())"""))


def tap(cdp, selector):
    r = rect(cdp, selector)
    assert r and r["w"] and r["h"], f"不可见的按钮 {selector}"
    cdp.touch(r["cx"], r["cy"])
    time.sleep(0.25)


@contextmanager
def test_directory(prefix="textdrop-ui-"):
    # After forced job termination Windows can report zero processes just
    # before releasing the last file locks. Retry only our own fresh directory.
    folder = tempfile.TemporaryDirectory(prefix=prefix)
    try:
        yield folder.name
    finally:
        deadline = time.monotonic() + 5
        while True:
            try:
                folder.cleanup()
                break
            except OSError as exc:
                if exc.winerror not in (5, 32, 33, 145) or time.monotonic() >= deadline:
                    raise
                time.sleep(.1)


@contextmanager
def browser(cdp_class=CDP):
    """使用独立的临时配置与随机调试端口，避免连到用户正在使用的浏览器。"""
    # Job exits before TemporaryDirectory tries to remove the profile.
    with test_directory() as profile:
        with edge_job([
            EDGE, "--headless=new", "--disable-gpu", "--remote-debugging-port=0",
            "--no-first-run", "--no-default-browser-check", "--allow-insecure-localhost",
            f"--user-data-dir={profile}", "about:blank",
        ]):
            for _ in range(100):
                time.sleep(0.1)
                try:
                    port = (Path(profile) / "DevToolsActivePort").read_text().splitlines()[0]
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2) as r:
                        pages = [t for t in json.load(r) if t.get("type") == "page"]
                    if pages:
                        break
                except (OSError, IndexError, ValueError):
                    continue
            else:
                raise RuntimeError("未找到独立 Edge 测试窗口")
            cdp = cdp_class(pages[0]["webSocketDebuggerUrl"])
            try:
                yield cdp
            finally:
                cdp.close_browser()


def load_mobile(cdp):
    cdp.send("Page.enable")
    cdp.send("Runtime.enable")
    cdp.send("Network.enable")
    cdp.send("Network.setBlockedURLs", urls=["*/api/send*", "*/api/key*"])
    cdp.send("Page.addScriptToEvaluateOnNewDocument", source=FIXTURE)
    cdp.send("Emulation.setDeviceMetricsOverride", width=W, height=H, deviceScaleFactor=2, mobile=True)
    cdp.send("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
    port = int(os.environ.get("TEXTDROP_TEST_PORT", "8765"))
    for scheme in ("https", "http"):
        response = cdp.send("Page.navigate", url=f"{scheme}://127.0.0.1:{port}/")
        if not response.get("errorText"):
            break
    else:
        raise RuntimeError(f"TextDrop 本机首页不可用，端口 {port}")
    for _ in range(60):
        time.sleep(0.1)
        if cdp.eval("Boolean(document.querySelector('#promptsButton:not([hidden])'))"):
            return
    raise RuntimeError("首页未显示提示词入口，请确认运行中的服务已更新")


def verify(cdp, check):
    print("=== 全屏与右侧悬浮按钮 ===")
    tap(cdp, "#promptsButton")
    sheet = rect(cdp, "#promptSheet")
    check("面板占满视口", abs(sheet["w"] - W) <= 2 and abs(sheet["h"] - H) <= 2
          and abs(sheet["x"]) <= 2 and abs(sheet["y"]) <= 2, str(sheet))
    close = rect(cdp, "#promptSheetClose")
    grid = rect(cdp, "#promptFilter")
    check("两键都在右下方", min(close["cx"], grid["cx"]) > W * 0.75
          and min(close["cy"], grid["cy"]) > H * 0.7)
    check("分类在上，关闭在下，同一列且互不重叠",
          grid["y"] + grid["h"] <= close["y"] and abs(grid["cx"] - close["cx"]) <= 1)

    print("\n=== 列表和常用区的完整可见行 ===")
    counts = cdp.eval("""(() => {
        const visible = (root, selector) => {
            const box = root.getBoundingClientRect();
            return [...root.querySelectorAll(selector)].filter(el => {
                const r = el.getBoundingClientRect();
                const x = r.left + r.width / 2;
                return r.width > 0 && r.height >= 44 && r.left >= 0 && r.right <= innerWidth
                    && r.top >= Math.max(0, box.top) && r.bottom <= Math.min(innerHeight, box.bottom)
                    && [r.top + 1, r.bottom - 1].every(y => el.contains(document.elementFromPoint(x, y)));
            }).length;
        };
        return {rows:visible(document.querySelector('#promptItems'), '.prompt-item'),
                pins:visible(document.querySelector('#promptPins'), '.prompt-pin')};
    })()""")
    check("首屏至少完整展示 6 条普通提示词和全部 5 条置顶",
          counts["rows"] >= 6 and counts["pins"] == 5, str(counts))
    first = rect(cdp, "#promptItems .prompt-item")
    check("分类标题下方首条 y < 85", 0 <= first["y"] < 85, f"y={first['y']}")
    check("常用区位于列表下方", rect(cdp, "#promptPinsToggle")["y"] >= H / 2)

    print("\n=== 关闭、重开与追加 ===")
    tap(cdp, "#promptSheetClose")
    check("关闭不触发底层按钮", cdp.eval(
        "!document.querySelector('#promptSheet').offsetHeight && window.__unexpectedWrites === 0"))
    cdp.eval("document.querySelector('#textInput').value = '原草稿  '")
    tap(cdp, "#promptsButton")
    check("可重新打开", rect(cdp, "#promptSheet")["h"] >= H - 2)
    tap(cdp, "#promptItems .prompt-item")
    check("首条普通提示词追加到草稿末尾并保留原空格", cdp.eval(
        r"document.querySelector('#textInput').value === '原草稿  \n这是用于测试显示范围与触摸追加的合成内容。4'"))
    check("选取后回到草稿", not rect(cdp, "#promptSheet")["h"])

    # 对照：禁用入口后，在同一坐标轻触不应再打开面板。
    cdp.eval("document.querySelector('#promptsButton').disabled = true")
    tap(cdp, "#promptsButton")
    check("禁用入口后不打开", not rect(cdp, "#promptSheet")["h"])


def run_test(verify_fn, cdp_class=CDP):
    results = []

    def check(name, cond, detail=""):
        results.append(cond)
        print(f"  {'PASS' if cond else 'FAIL'}  {name}  {detail}")

    with browser(cdp_class) as cdp:
        load_mobile(cdp)
        verify_fn(cdp, check)
        check("没有误触发投递或电脑按键", cdp.eval("window.__unexpectedWrites === 0"))
    print(f"\n结果：{sum(bool(ok) for ok in results)}/{len(results)} 通过")
    return 0 if all(results) else 1


def main():
    return run_test(verify)


if __name__ == "__main__":
    sys.exit(main())
