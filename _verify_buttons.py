"""验证右下悬浮键、分类菜单与末条可达性。可设 TEXTDROP_TEST_SHOTS 保存合成截图。"""
import base64
import os
import sys
import time
from pathlib import Path

from _verify_fullscreen import CDP as BaseCDP
from _verify_fullscreen import H, W, rect, run_test, tap


class CDP(BaseCDP):
    def shot(self, name):
        if target := os.environ.get("TEXTDROP_TEST_SHOTS"):
            folder = Path(target)
            folder.mkdir(parents=True, exist_ok=True)
            r = self.send("Page.captureScreenshot", format="png")
            (folder / name).write_bytes(base64.b64decode(r["data"]))


def last_reachable(cdp):
    """末条必须在滚动容器内完整显示，与两个圆形按钮的触控区均无交集。"""
    return cdp.eval("""(() => {
        const list = document.querySelector('#promptItems');
        const row = [...list.querySelectorAll('.prompt-item')].at(-1);
        const r = row.getBoundingClientRect();
        const box = list.getBoundingClientRect();
        const buttons = ['#promptFilter', '#promptSheetClose'].map(
            sel => document.querySelector(sel).getBoundingClientRect());
        return r.height >= 44 && r.width > 0
            && r.top >= Math.max(box.top, 0) && r.bottom <= Math.min(box.bottom, innerHeight)
            && r.left >= Math.max(box.left, 0) && r.right <= Math.min(box.right, innerWidth)
            && buttons.every(b => r.bottom <= b.top || r.top >= b.bottom
                               || r.right <= b.left || r.left >= b.right)
            && row.contains(document.elementFromPoint(r.left + r.width / 2, r.bottom - 1));
    })()""")


def verify(cdp, check):
    tap(cdp, "#promptsButton")
    print("=== 位置与尺寸 ===")
    for sel in ("#promptFilter", "#promptSheetClose"):
        r = rect(cdp, sel)
        check(f"{sel} 51×51", r["w"] == r["h"] == 51, str(r))
        check(f"{sel} 圆形无文字、有图标和读屏名称", cdp.eval(f"""(() => {{
            const el = document.querySelector('{sel}');
            const radius = getComputedStyle(el).borderRadius;
            return (radius === '50%' || (radius.endsWith('px') && parseFloat(radius) >= 25.5))
                && !el.textContent.trim() && Boolean(el.querySelector('svg'))
                && !!el.getAttribute('aria-label')?.trim();
        }})()"""))
        check(f"{sel} 位于右下方", r["cx"] > W * .75 and r["cy"] > H * .7)
    grid = rect(cdp, "#promptFilter")
    close = rect(cdp, "#promptSheetClose")
    check("两键竖排同列，分类在上且不重叠",
          abs(grid["cx"] - close["cx"]) <= 1 and grid["y"] + grid["h"] <= close["y"])

    print("\n=== 列表被正确裁切，末条可达 ===")
    for state in ("展开", "收起"):
        if state == "收起":
            tap(cdp, "#promptPinsToggle")
        check(f"常用区{state}", cdp.eval(
            "document.querySelector('#promptPinsToggle').getAttribute('aria-expanded')"
        ) == ("true" if state == "展开" else "false"))
        cdp.eval("document.querySelector('#promptItems').scrollTop = 0")
        check(f"{state}时末条尚未滚入视口（对照）", not last_reachable(cdp))
        cdp.eval("(() => { const list = document.querySelector('#promptItems');"
                 " list.scrollTop = list.scrollHeight; })()")
        time.sleep(0.25)
        check(f"{state}时滚到底，末条未裁切、未被悬浮按钮盖住", last_reachable(cdp))
    tap(cdp, "#promptPinsToggle")
    cdp.eval("document.querySelector('#promptItems').scrollTop = 0")

    print("\n=== 分类与关闭行为 ===")
    tap(cdp, "#promptFilter")
    check("分类菜单打开", not cdp.eval("document.querySelector('#promptCatsWrap').hidden"))
    cdp.shot("01_cats_open.png")
    tap(cdp, "#promptSheetClose")
    check("第一次关闭只收起分类菜单", cdp.eval(
        "document.querySelector('#promptCatsWrap').hidden && document.querySelector('#promptSheet').offsetHeight > 0"))
    tap(cdp, "#promptSheetClose")
    check("再次关闭回到草稿", not rect(cdp, "#promptSheet")["h"])

    print("\n=== 筛选状态 ===")
    tap(cdp, "#promptsButton")
    tap(cdp, "#promptFilter")
    tap(cdp, '.prompt-cat[data-cat="代码审查"]')
    check("分类选中后包含置顶共 9 条", cdp.eval(
        "document.querySelectorAll('#promptItems .prompt-item').length === 9"))
    check("筛选后有标记且读屏名称包含分类", cdp.eval("""(() => {
        const el = document.querySelector('#promptFilter');
        const dot = getComputedStyle(el, '::after');
        return el.classList.contains('filtered') && el.getAttribute('aria-label').includes('代码审查')
            && dot.content !== 'none' && parseFloat(dot.width) > 0 && parseFloat(dot.height) > 0;
    })()"""))
    cdp.shot("02_filtered.png")
    tap(cdp, "#promptAll")
    check("清除筛选后标记消失，常用区恢复", cdp.eval(
        "!document.querySelector('#promptFilter').classList.contains('filtered')"
        " && document.querySelector('#promptPins').offsetHeight > 0"))
    cdp.shot("03_normal.png")


def main():
    return run_test(verify, CDP)


if __name__ == "__main__":
    sys.exit(main())
