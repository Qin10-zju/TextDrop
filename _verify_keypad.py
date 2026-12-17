"""验证键盘面板网格：11 键是否已填满 4 列（Space 跨两列）。"""
import base64
import json
import os
import sys
import tempfile
import time
from pathlib import Path

from _verify_prompt_panel import Panel, browser


def main():
    with tempfile.TemporaryDirectory() as tmp, browser(Panel) as cdp:
        send, ev = cdp.send, cdp.eval
        send("Emulation.setDeviceMetricsOverride", width=390, height=844,
             deviceScaleFactor=2, mobile=True)
        send("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
        cdp.load(Path(tmp), "zh")
        ev("setPanel(keypadToggle, keypad, true)")
        time.sleep(0.6)

        print("=== 键盘面板网格 ===")
        data = json.loads(ev("""JSON.stringify((() => {
          const kp = document.getElementById('keypad');
          const btns = [...kp.querySelectorAll('button')];
          const cs = getComputedStyle(kp);
          const colW = parseFloat(cs.gridTemplateColumns.split(' ')[0]);
          const rows = {};
          btns.forEach(b => {
            const r = b.getBoundingClientRect();
            const key = Math.round(r.top);
            rows[key] = rows[key] || [];
            rows[key].push({
              label: b.textContent.trim(),
              w: Math.round(r.width),
              x: Math.round(r.left),
              spanCols: Math.round(r.width / colW),
            });
          });
          return {
            cols: cs.gridTemplateColumns.split(' ').length,
            gap: cs.gap,
            rowCount: Object.keys(rows).length,
            rows: Object.values(rows),
          };
        })())"""))
        print(f"  列数={data['cols']} 间距={data['gap']} 行数={data['rowCount']}")
        for idx, row in enumerate(data["rows"], 1):
            labels = ", ".join(f"{k['label']}({k['spanCols']}列)" for k in row)
            print(f"  第{idx}行: {labels}")

        # 判定：最后一行是否填满
        last = data["rows"][-1]
        total_span = sum(k["spanCols"] for k in last)
        print(f"\n  最后一行占列数 = {total_span} / {data['cols']}")
        ok = total_span == data["cols"]
        print(f"  {'PASS' if ok else 'FAIL'} 最后一行填满")

        # 检查右下角无空洞：最后一行最右元素右缘应接近容器右缘
        last_right = max(k["x"] + k["w"] for k in last)
        container = json.loads(ev("""JSON.stringify((() => {
            const r = document.getElementById('keypad').getBoundingClientRect();
            return {left: Math.round(r.left), right: Math.round(r.right)};
        })())"""))
        gap_right = container["right"] - last_right
        print(f"  最后一行右缘到容器右缘距离 = {gap_right}px（应约等于内边距 8px）")
        print(f"  {'PASS' if gap_right <= 12 else 'FAIL'} 右下角无空洞")

        if target := os.environ.get("TEXTDROP_TEST_SHOTS"):
            folder = Path(target)
            folder.mkdir(parents=True, exist_ok=True)
            r = send("Page.captureScreenshot", format="png")
            (folder / "keypad.png").write_bytes(base64.b64decode(r["data"]))
        return 0 if ok and gap_right <= 12 else 1


if __name__ == "__main__":
    sys.exit(main())
