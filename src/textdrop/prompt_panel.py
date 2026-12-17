# Published as part of the TextDrop community fork under AGPLv3.
# Changes documented in CHANGELOG.md.

"""Local assets for the full-screen mobile prompt picker, inlined by mobile_page."""

PROMPT_CSS = r"""
    /* 提示词面板。在面板内单独定义颜色，保留草稿和电脑按键的主题。 */
    .prompt-sheet {
      --surface: #fff; --wash: #f6f8ff; --sky: #e7efff99; --ink: #161d31; --dim: #5d6982;
      --rule: #e9ecf3; --accent: #3655d6; --soft: #f3f5fa; --rim: #ffffffed;
      --shadow: #10276324; --veil: #17255333; --close: linear-gradient(155deg,#fffffffa,#f2f5ffef);
      --primary: linear-gradient(152deg,#7096ff,#426bfc 35%,#3a4de7 76%,#5342d9);
      --ice: #b9deff; --iris: #b7baff; --pearl: #fafcff; --tray: #f0f4ff;
      --fab-bottom: max(22px, var(--bottom));
      --safe-right: env(safe-area-inset-right);
      position: fixed; inset: 0 0 auto; z-index: 20; display: none;
      height: var(--visible-height); overflow: hidden; isolation: isolate;
      padding: env(safe-area-inset-top) var(--safe-right) 0 env(safe-area-inset-left);
      background: radial-gradient(ellipse 90% 21% at 80% 0%,var(--sky),transparent 90%),var(--surface);
      color: var(--ink); text-align: left; -webkit-font-smoothing: antialiased;
      font: 400 15px/1.4 -apple-system,BlinkMacSystemFont,"PingFang SC","Noto Sans SC","Microsoft YaHei",sans-serif;
    }
    @media (prefers-color-scheme: dark) {
      .prompt-sheet {
        --surface: #161922; --wash: #151924; --sky: #26355577; --ink: #f3f5fc; --dim: #a9b4cb;
        --rule: #2c3140; --accent: #acbeff; --soft: #242938; --rim: #ffffff36;
        --shadow: #0306126b; --veil: #03051372; --close: linear-gradient(155deg,#475270f5,#2b3652ed);
        --ice: #3263a8; --iris: #6658ba; --pearl: #222c44; --tray: #22283c;
      }
    }
    .prompt-sheet.open { display: flex; outline: none; }
    .prompt-sheet button {
      appearance: none; margin: 0; border: none; background: transparent; padding: 0;
      font: inherit; color: inherit; display: flex; align-items: center;
      text-align: left; user-select: none; -webkit-user-select: none;
    }
    .prompt-sheet button:focus-visible { outline-offset: -3px; }
    .prompt-sheet svg { width: 18px; height: 18px; display: block; flex: none; pointer-events: none; }
    .prompt-scroll { display: flex; flex: 1; flex-direction: column; min-width: 0; min-height: 0; }
    .prompt-notice {
      pointer-events: none; position: absolute; z-index: 3; top: max(12px,env(safe-area-inset-top));
      left: 50%; transform: translateX(-50%); width: max-content; max-width: 90%; border-radius: 18px; padding: 10px 16px;
      color: var(--surface); background: var(--ink); font-size: 14px;
    }
    .prompt-notice:empty { display: none; }
    .prompt-status { padding: 25px 22px; text-align: center; color: var(--dim); }
    .prompt-filter:disabled { opacity: .48; }
    .prompt-items, .prompt-pin-list, .prompt-cats {
      overflow-y: auto; overscroll-behavior: contain; scrollbar-width: none;
    }
    .prompt-items::-webkit-scrollbar, .prompt-pin-list::-webkit-scrollbar { display: none; }
    .prompt-items {
      flex: 1; min-height: 0; overflow-anchor: none;
      padding-bottom: var(--clearance,12px); scroll-padding-bottom: var(--clearance,12px);
    }
    .prompt-heading {
      display: flex; align-items: center; gap: 10px; min-height: 67px; margin: 0;
      padding: 18px 22px 11px; font-size: 20px; letter-spacing: -.035em; font-weight: 690; line-height: 1.28;
    }
    .prompt-heading:not(:first-child) { border-top: 1px solid var(--rule); margin-top: 6px; }
    .prompt-heading .prompt-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .prompt-count {
      color: var(--dim); font-size: 12px; line-height: 20px; font-weight: 500;
      font-variant-numeric: tabular-nums; letter-spacing: .01em; white-space: nowrap;
    }
    .prompt-sheet .prompt-all {
      margin-left: auto; gap: 2px; min-height: 44px; min-width: 48px; justify-content: flex-end;
      color: var(--accent); font-size: 14px; font-weight: 550;
    }
    .prompt-all svg { width: 16px; height: 16px; }
    .prompt-mark {
      --a: #65a4ff; --b: #3257ec; --shade: #344ed547;
      flex: none; position: relative; display: grid; place-items: center; width: 32px; height: 32px;
      border-radius: 10px; isolation: isolate; overflow: hidden; color: white;
      background: linear-gradient(152deg,var(--a),var(--b) 87%);
      box-shadow: inset 0 1px 1px #ffffff85,inset 0 -1px 2px #13218426,0 3px 7px -2px var(--shade);
    }
    .prompt-mark::before {
      content: ""; position: absolute; top: -58%; left: -26%; width: 153%; height: 110%;
      transform: rotate(-16deg); border-radius: 46%; background: linear-gradient(135deg,#ffffff3b,#ffffff05); z-index: -1;
    }
    .prompt-heading .prompt-mark {
      width: 34px; height: 34px; border-radius: 11px;
      background: linear-gradient(145deg,#4f95ff,#4964f7 65%,#664fe6);
    }
    .prompt-heading svg { width: 21px; height: 21px; }
    .prompt-sheet .prompt-item {
      width: calc(100% - 20px); margin: 0 10px; position: relative; min-height: 61px;
      padding: 7px 12px; gap: 3px; flex-direction: column; justify-content: center; align-items: stretch; border-radius: 13px;
    }
    .prompt-item + .prompt-item::before {
      content: ""; position: absolute; inset: 0 12px auto; height: 1px; background: var(--rule); transform: scaleY(.7);
    }
    .prompt-item-title, .prompt-item-body, .prompt-pin strong, .prompt-confirm span {
      overflow: hidden; white-space: nowrap; text-overflow: ellipsis;
    }
    .prompt-item-title { font-size: 16px; font-weight: 610; line-height: 1.38; letter-spacing: -.02em; }
    .prompt-item-body { color: var(--dim); font-size: 13px; line-height: 1.45; }
    /* 仅与右下角悬浮键同高的行收窄，避免整屏预留一条空列。 */
    .prompt-sheet .prompt-item.near-actions { width: calc(100% - 90px); }
    .prompt-heading.near-actions { padding-right: 91px; }
    .prompt-items.short { display: flex; flex-direction: column; }
    .prompt-items.short > * { flex-shrink: 0; }
    .prompt-items.short .prompt-heading { margin-top: auto; }
    .prompt-items.short .prompt-item { min-height: 74px; }
    .prompt-items.short .prompt-item-body {
      -webkit-line-clamp: 2; display: -webkit-box; -webkit-box-orient: vertical; white-space: normal;
    }

    .prompt-pins {
      position: relative; isolation: isolate; overflow: hidden; flex: none; display: flex; flex-direction: column;
      max-height: max(50%, 105px); border-radius: 30px 30px 0 0; padding: 0 10px max(14px,var(--bottom));
      background: radial-gradient(ellipse 66% 90% at 106% 13%,var(--ice),transparent 90%),
        radial-gradient(ellipse 77% 70% at 86% 116%,var(--iris),transparent 94%),
        linear-gradient(123deg,var(--pearl),var(--tray) 68%);
      box-shadow: 0 -8px 28px -9px var(--shadow),0 -1px 0 var(--rule),inset 0 1px 0 var(--rim);
    }
    .prompt-items:empty + .prompt-pins { max-height: 100%; }
    .prompt-silk {
      pointer-events: none; position: absolute; inset: 0; z-index: -1; overflow: hidden; opacity: .9;
      -webkit-mask-image: linear-gradient(90deg,transparent 30%,#000 77%);
      mask-image: linear-gradient(90deg,transparent 30%,#000 77%);
    }
    .prompt-silk i { position: absolute; display: block; }
    .prompt-silk i:nth-child(1) {
      width: 340px; height: 380px; right: -190px; top: 3px; transform: rotate(32deg) skewY(-15deg);
      border-radius: 40% 72% 65% 60%;
      background: linear-gradient(130deg,#ffffff9e 2%,#f7ffff28 12%,transparent 32%,#5659e866 61%,#965dfe5e);
      box-shadow: inset 3px 2px 2px #ffffff9e,inset 10px 5px 24px #ffffff61,0 -6px 30px #578eff57;
    }
    .prompt-silk i:nth-child(2) {
      width: 360px; height: 186px; bottom: 85px; right: -8px; border-radius: 47% 55% 100% 68%;
      transform: rotate(-31deg) skewX(-25deg);
      background: linear-gradient(172deg,transparent 48%,#d4dcff1c 64%,#817ffa4f 87%,#ffffff9c 104%);
      box-shadow: inset -4px -2px 3px #ffffff97,inset -12px -9px 21px #ffffff57,2px 10px 30px #6385e334;
    }
    .prompt-silk i:nth-child(3) {
      width: 365px; height: 186px; bottom: -124px; right: -85px; border-radius: 90% 55% 40% 50%;
      transform: rotate(-29deg);
      background: linear-gradient(155deg,#ffffff90,#7f96fa51 36%,#635def66);
      box-shadow: inset 2px 2px 3px #ffffffae,inset 11px 6px 14px #e1f3ff6b,0 -6px 22px #6a72df3d;
    }
    .prompt-silk i:nth-child(4) {
      width: 5px; height: 5px; right: 21%; top: 18%; border-radius: 100%; background: #ffffffc7;
      box-shadow: 0 0 10px 4px #ffffff9c,45px 59px 0 -1px #ffffff9b,-26px 123px 0 -1px #ffffffae;
    }
    .prompt-sheet .prompt-pins-toggle {
      flex: none; min-height: 48px; gap: 7px; margin-right: 78px; padding: 6px 13px 1px;
      border-radius: 14px; font-size: 14px; letter-spacing: .015em; color: var(--accent); font-weight: 620;
    }
    .prompt-pins-toggle svg { width: 16px; height: 16px; }
    .prompt-pins-toggle svg:first-child { transform: rotate(24deg); }
    .prompt-pins-toggle[aria-expanded=false] svg:last-child { transform: rotate(180deg); }
    .prompt-pins-toggle .prompt-count { color: inherit; }
    .prompt-pin-list { margin-right: 80px; min-height: 0; }
    .prompt-sheet .prompt-pin {
      min-height: 47px; width: 100%; padding: 6px 12px; gap: 12px; border-radius: 15px;
    }
    .prompt-pin strong { font-size: 15px; line-height: 1.42; font-weight: 560; }
    .prompt-pin:nth-child(5n+2) .prompt-mark { --a: #39ccbd; --b: #009686; --shade: #0b998341; }
    .prompt-pin:nth-child(5n+3) .prompt-mark { --a: #b38afe; --b: #7343e7; --shade: #855add4d; }
    .prompt-pin:nth-child(5n+4) .prompt-mark { --a: #ffaf62; --b: #f16a3c; --shade: #ca77394f; }
    .prompt-pin:nth-child(5n+5) .prompt-mark { --a: #65bfff; --b: #2476e2; --shade: #3971d549; }

    .prompt-actions {
      display: flex; flex-direction: column; gap: 12px; position: absolute;
      right: calc(19px + var(--safe-right)); bottom: var(--fab-bottom); z-index: 2;
    }
    .prompt-sheet .prompt-action {
      width: 51px; height: 51px; justify-content: center; border-radius: 50%;
      position: relative; background: var(--close);
      box-shadow: inset 0 1px 1px var(--rim),inset 0 -1px 1px #4d5c8c22,0 5px 14px -4px #273d8147,0 1px 3px #17295620;
    }
    .prompt-action svg { width: 23px; height: 23px; }
    .prompt-sheet .prompt-filter {
      color: white; background: var(--primary);
      box-shadow: inset 0 1px 1px #ffffff82,inset 0 -2px 4px #2948b034,0 8px 20px -5px #3a54db94,0 2px 4px #223fa520;
    }
    .prompt-sheet .prompt-reset {
      position: absolute; right: 61px; top: 2px; height: 47px; width: 84px; gap: 5px;
      border-radius: 24px; font-size: 15px; font-weight: 600; color: var(--accent);
      background: var(--surface);
    }
    .prompt-reset svg { width: 18px; height: 18px; }
    .prompt-sheet .prompt-reset:active { background: var(--wash); }
    .prompt-sheet .prompt-item.near-reset { width: calc(100% - 184px - var(--safe-right)); }
    .prompt-heading.near-reset { padding-right: calc(185px + var(--safe-right)); }
    .prompt-filter.filtered::after {
      content: ""; width: 10px; height: 10px; border-radius: 50%; position: absolute;
      top: 0; right: 0; background: #66ebcf; border: 2px solid var(--surface);
    }
    .prompt-filter[aria-expanded=true] svg { transform: rotate(45deg); }
    .prompt-cats-wrap {
      position: absolute; inset: 0; z-index: 1; display: flex; align-items: flex-end;
      padding: max(14px,env(safe-area-inset-top)) max(12px,var(--safe-right))
        calc(127px + var(--fab-bottom)) max(12px,env(safe-area-inset-left));
      background: var(--veil); backdrop-filter: blur(7px) saturate(1.12); -webkit-backdrop-filter: blur(7px) saturate(1.12);
    }
    .prompt-choices {
      display: flex; flex-direction: column; width: 100%; max-height: 100%; background: linear-gradient(144deg,var(--surface),var(--wash));
      padding: 15px 12px 12px; border-radius: 27px; border: 1px solid var(--rim);
      box-shadow: 0 20px 52px -12px var(--shadow),0 3px 12px #10275913;
    }
    .prompt-pophead { display: flex; align-items: center; justify-content: space-between; flex: none; gap: 8px; margin-top: 9px; padding-top: 8px; border-top: 1px solid var(--rule); }
    .prompt-pophead strong { margin-left: 8px; font-size: 16px; letter-spacing: -.02em; font-weight: 660; }
    .prompt-pophead .prompt-cat { width: calc(50% - 4px); }
    .prompt-cats > :last-child:nth-child(odd) { grid-column: 1 / -1; }
    .prompt-cats { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 7px; }
    .prompt-sheet .prompt-cat {
      gap: 7px; padding: 9px 12px; min-height: 49px; border-radius: 15px; background: var(--soft);
      font-size: 14px; font-weight: 520; overflow-wrap: anywhere;
    }
    .prompt-cat svg { width: 17px; height: 17px; color: var(--dim); }
    .prompt-cat .prompt-count { margin-left: auto; }
    .prompt-sheet .prompt-cat[aria-pressed=true] {
      background: var(--primary); color: white; box-shadow: 0 4px 10px -5px #3c51dc77;
    }
    .prompt-cat[aria-pressed=true] :is(svg,.prompt-count) { color: inherit; }
    .prompt-sheet :is(.prompt-item,.prompt-pin,.prompt-pins-toggle):active { background: var(--accent-wash); }
    @media (hover: hover) {
      .prompt-sheet :is(.prompt-item,.prompt-pin,.prompt-pins-toggle,.prompt-cat[aria-pressed=false]):hover {
        background: var(--accent-wash);
      }
    }
    @media (prefers-reduced-transparency: reduce) {
      .prompt-silk { display: none; }
      .prompt-cats-wrap { backdrop-filter: none; -webkit-backdrop-filter: none; background: var(--wash); }
      .prompt-sheet .prompt-close { background: var(--surface); }
    }
    .prompt-confirm {
      display: flex; align-items: center; gap: 6px; padding: 3px 7px 3px 16px;
      color: var(--muted); font-size: 13px;
    }
    .prompt-confirm button {
      flex: none; margin-left: auto; background: var(--accent-wash); color: var(--accent-text);
      border-radius: 14px; font-weight: 600;
    }
    @media (max-height: 600px) {
      .prompt-sheet .prompt-pin { min-height: 44px; }
    }
    @media (max-width: 370px) {
      .prompt-sheet .prompt-cat { font-size: 13px; padding-inline: 8px; gap: 5px; }
      .prompt-sheet .prompt-pin { gap: 9px; padding-inline: 8px; }
      .draft-bar .draft-button { min-width: 0; font-size: 13px; padding-inline: 6px; gap: 6px; }
      .draft-bar .prompt-open { min-width: 78px; }
      .draft-bar .clear-draft { min-width: 74px; }
    }
"""

PROMPT_HTML = """
  <section class="prompt-sheet" id="promptSheet" role="dialog" tabindex="-1" aria-modal="true" aria-hidden="true">
    <div id="promptNotice" class="prompt-notice" role="status"></div>
    <div class="prompt-scroll" id="promptScroll">
      <div class="prompt-items" id="promptItems"></div>
      <div class="prompt-pins" id="promptPins" hidden>
        <div class="prompt-silk" aria-hidden="true"><i></i><i></i><i></i><i></i></div>
        <button type="button" id="promptPinsToggle" class="prompt-pins-toggle" aria-controls="promptPinList" aria-expanded="true"></button>
        <div id="promptPinList" class="prompt-pin-list"></div>
      </div>
    </div>
    <div class="prompt-cats-wrap" id="promptCatsWrap" hidden>
      <div class="prompt-choices" role="group" aria-labelledby="promptCatTitle">
        <div class="prompt-cats" id="promptCats"></div>
        <div class="prompt-pophead" id="promptFooter">
          <strong id="promptCatTitle"></strong>
        </div>
      </div>
    </div>
    <div class="prompt-actions">
      <button class="prompt-action prompt-reset" id="promptReset" type="button" hidden></button>
      <button class="prompt-action prompt-filter" id="promptFilter" type="button" aria-expanded="false" aria-controls="promptCatsWrap"></button>
      <button class="prompt-action prompt-close" id="promptSheetClose" type="button"></button>
    </div>
  </section>
"""

PROMPT_SCRIPT = r"""
    // 图标路径均为本地常量，提示词库内容只通过 textContent 和属性写入。
    const promptIcons = {
      back: "M9 4 3 10l6 6M3 10h11a6 6 0 0 1 6 6v3",
      grid: "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",
      close: "M6 6l12 12M6 18L18 6",
      pin: "M7 3h10v3l-2 1v5l3 3v1H6v-1l3-3V7L7 6zM12 16v6",
      down: "M6 9l6 6 6-6",
      right: "M9 6l6 6-6 6",
      check: "M4 12l5 5L20 6",
      layers: "M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5",
      code: "M7 7l-5 5 5 5M17 7l5 5-5 5M14 4l-4 16",
      folder: "M3 6q0-2 2-2h5l3 3h6q2 0 2 2v9q0 2-2 2H5q-2 0-2-2z",
      search: "M3 7V5q0-2 2-2h2M17 3h2q2 0 2 2v2M3 17v2q0 2 2 2h2M21 17v2q0 2-2 2h-2M15 11a4 4 0 1 1-8 0 4 4 0 1 1 8 0M14 14l3 3",
      checks: "M3 6l2 2 4-4M12 7h9M3 16l2 2 4-4M12 17h9",
      branch: "M6 3v12M9 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0M21 6a3 3 0 1 1-6 0 3 3 0 1 1 6 0M18 9c0 7-9 2-11 6",
      pen: "M4 16L16 4q2-2 4 0t0 4L8 20l-5 1zM14 6l4 4M13 20h8",
      chat: "M5 4h11v10H9l-4 3zM12 17h4l5 4V9h-2",
      rocket: "M7 12C10 6 15 3 21 3c0 6-3 11-9 14zM8 10H5l-3 4h5M14 16v3l-4 3v-5M5 17l-2 4 4-2M16 9h.1",
      book: "M12 6Q8 3 2 4v15q6-1 10 2 4-3 10-2V4q-6-1-10 2v15",
      design: "M3 3l15 4 1 7-5 5-7-1zM3 3l7 7M14 19l2 2 5-5-2-2M14 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
      tools: "M14 4a6 6 0 0 0-3 7l-8 8 2 2 8-8a6 6 0 0 0 7-7l-4 4-3-3 4-4z",
      inbox: "M3 13l3-9h12l3 9v7H3zM3 13h5l2 3h4l2-3h5",
    };
    function promptIcon(name) {
      const ns = "http://www.w3.org/2000/svg";
      const svg = document.createElementNS(ns, "svg");
      svg.setAttribute("viewBox", "0 0 24 24");
      svg.setAttribute("aria-hidden", "true");
      const path = document.createElementNS(ns, "path");
      path.setAttribute("d", promptIcons[name]);
      path.setAttribute("fill", "none");
      path.setAttribute("stroke", "currentColor");
      path.setAttribute("stroke-width", "1.9");
      path.setAttribute("stroke-linecap", "round");
      path.setAttribute("stroke-linejoin", "round");
      svg.append(path);
      return svg;
    }

    function categoryIcon(name) {
      if (!name) return "layers";
      if (name === "未分类") return "inbox";
      if (/代码|code/i.test(name)) return "code";
      if (/写作|文字|writing/i.test(name)) return "pen";
      if (/交接|会话|chat/i.test(name)) return "chat";
      if (/调研|资料|research/i.test(name)) return "book";
      if (/验证|测试|test/i.test(name)) return "search";
      if (/设计|design/i.test(name)) return "design";
      if (/部署|发布|deploy/i.test(name)) return "rocket";
      if (/任务|task/i.test(name)) return "checks";
      if (/排障|debug/i.test(name)) return "tools";
      return "folder";
    }

    function promptNode(tag, cls, text) {
      const node = document.createElement(tag);
      node.className = cls;
      if (tag === "button") node.type = "button";
      if (text !== undefined) node.textContent = text;
      return node;
    }
    function promptMark(name) {
      const mark = promptNode("span", "prompt-mark");
      mark.append(promptIcon(name));
      return mark;
    }

    const promptPins = document.getElementById("promptPins");
    const promptPinsToggle = document.getElementById("promptPinsToggle");
    const promptPinList = document.getElementById("promptPinList");
    const promptConfirm = document.getElementById("promptConfirm");
    const promptUndo = document.getElementById("promptUndo");
    const draftLabel = document.getElementById("draftLabel");
    let promptData = null;
    let promptCategory = "";
    let pinsFolded = false;
    let keyboardNavigation = false;
    let lastAppend = null;

    const promptReset = document.getElementById("promptReset");
    const promptFooter = document.getElementById("promptFooter");
    promptReset.append(promptIcon("back"), labels.prompts_all);
    promptFilter.append(promptIcon("grid"));
    promptSheetClose.append(promptIcon("close"));
    promptUndo.textContent = labels.prompts_undo;
    document.getElementById("promptCatTitle").textContent = labels.prompts_choose;

    // 只保留本页内存中的词库。打开、恢复前台、心跳若同时触发，共用一次请求。
    let promptRequest = null;
    let promptWarning = "";

    function refreshPrompts() {
      if (!promptRequest) {
        promptRequest = readPrompts().finally(() => { promptRequest = null; });
      }
      return promptRequest;
    }

    function warnPrompts(message) {
      if (message && (message !== promptWarning || promptSheet.hasAttribute("aria-busy"))) showToast(message);
      if (!message && promptWarning && toast.textContent === promptWarning) hideToast();
      promptWarning = message;
    }

    async function readPrompts() {
      const headers = {};
      if (promptData?.version) headers["If-None-Match"] = '"' + promptData.version + '"';
      try {
        const response = await fetchWithTimeout('/api/prompts?token=' + encodeURIComponent(token),
          { headers, cache: "no-store" });
        if (response.status === 304) {
          warnPrompts("");
          return;
        }
        const data = await response.json();
        const switched = promptData?.scope && data.scope && promptData.scope !== data.scope;
        if (response.status === 403 || data.error === "profile_invalid") {
          // 身份无法核对时，不再展示上一账号的库。草稿仍归用户保管。
          replacePrompts(null, true);
          warnPrompts(response.status === 403 ? labels.token_invalid : labels.prompts_profile_invalid);
          return;
        }
        if (switched) replacePrompts(null, true);
        if (!response.ok || !Array.isArray(data.items) || !Array.isArray(data.categories)
            || (data.missing && promptData?.items.length)) {
          throw new Error("Prompt source unavailable");
        }
        warnPrompts("");
        replacePrompts(data, false);
      } catch {
        warnPrompts(promptData?.items.length ? labels.prompts_stale : labels.prompts_unavailable);
      }
    }

    // 只延迟同一来源的绘制。身份变化时立即清空，抬手后拒绝旧节点的点击。
    let pressedPrompt = null;
    let pendingRedraw = false;
    let releaseTimer;
    function finishPromptPress() {
      clearTimeout(releaseTimer);
      pressedPrompt = null;
      if (pendingRedraw) {
        pendingRedraw = false;
        if (promptSheet.classList.contains("open")) redrawPrompts(true);
      }
    }
    function replacePrompts(data, resetProfile) {
      if (resetProfile) pendingRedraw = false;
      promptData = data;
      promptsButton.hidden = !data?.items.length;
      if (resetProfile) pinsFolded = false;
      if (resetProfile || !data?.categories.includes(promptCategory)) promptCategory = "";
      if (promptSheet.classList.contains("open") && !promptSheet.hasAttribute("aria-busy")) {
        if (pressedPrompt && !resetProfile) pendingRedraw = true;
        else redrawPrompts(!resetProfile);
      } else if (resetProfile) {
        promptItems.replaceChildren();
        promptPinList.replaceChildren();
        promptCats.replaceChildren();
        promptFooter.querySelector("button")?.remove();
      }
    }

    function rememberScroll(list) {
      const scroll = list.scrollTop;
      const top = list.getBoundingClientRect().top;
      const anchor = scroll && Array.from(list.querySelectorAll("[data-id]"))
        .find(row => row.getBoundingClientRect().bottom > top);
      const id = anchor && anchor.dataset.id;
      const offset = anchor && anchor.getBoundingClientRect().top - top;
      return () => {
        const row = id && Array.from(list.querySelectorAll("[data-id]")).find(el => el.dataset.id === id);
        list.scrollTop = row ? list.scrollTop + row.getBoundingClientRect().top
          - list.getBoundingClientRect().top - offset : scroll;
      };
    }

    function redrawPrompts(preserve) {
      if (!promptData?.items.length) {
        promptFilter.disabled = true;
        promptPins.hidden = true;
        promptPinList.replaceChildren();
        promptCats.replaceChildren();
        promptFooter.querySelector("button")?.remove();
        promptFilter.classList.remove("filtered");
        promptItems.replaceChildren(promptNode("div", "prompt-status",
          promptData ? labels.prompts_empty : labels.prompts_unavailable));
        setPromptFilterOpen(false);
        return;
      }
      promptFilter.disabled = false;
      const restoreItems = preserve && rememberScroll(promptItems);
      const restorePins = preserve && rememberScroll(promptPinList);
      const choices = promptCats;
      const menuScroll = choices.scrollTop;
      const focused = document.activeElement;
      renderPromptSheet();
      updatePromptLabels();
      if (!preserve) return;
      restoreItems();
      restorePins();
      choices.scrollTop = menuScroll;
      updatePromptClearance();
      // 重画会移除原来获得键盘焦点的按钮。用条目 ID 或分类恢复，避免 Tab 出界。
      if (focused && (!focused.isConnected || focused.offsetParent === null)) {
        const buttons = Array.from(promptSheet.querySelectorAll("button"));
        const next = buttons.find(el => el.offsetParent && !el.closest("[inert]") && (
          (focused.dataset.id && el.dataset.id === focused.dataset.id) ||
          (focused.dataset.cat !== undefined && el.dataset.cat === focused.dataset.cat) ||
          (focused.id && el.id === focused.id)
        ));
        (next || promptSheet).focus({ preventScroll: true });
      }
    }

    function updatePromptLabels() {
      const open = !promptCatsWrap.hidden;
      promptReset.hidden = open || !promptCategory || promptFilter.disabled;
      promptFilter.setAttribute("aria-label", open ? labels.prompts_hide_filter
        : labels.prompts_filter + ": " + (categoryName(promptCategory) || labels.prompts_all));
      promptSheetClose.setAttribute("aria-label", open ? labels.prompts_hide_filter : labels.prompts_close);
    }

    function setPromptFilterOpen(open) {
      setPanel(promptFilter, promptCatsWrap, open);
      promptScroll.inert = open;
      updatePromptLabels();
      const active = open ? promptCatsWrap.querySelector('[aria-pressed="true"]') : promptFilter;
      const target = keyboardNavigation && active && !active.disabled ? active : promptSheet;
      target.focus({ preventScroll: true });
      if (open && !promptCategory) promptCats.scrollTop = 0;
      if (open) active?.scrollIntoView({ block: "nearest" });
    }

    async function openPromptSheet(event) {
      if (!promptData?.items?.length) return;
      keyboardNavigation = event?.detail === 0;
      promptSheet.classList.add("open");
      promptSheet.setAttribute("aria-hidden", "false");
      promptsButton.setAttribute("aria-expanded", "true");
      app.inert = true;
      // 确认版本前不让用户误选旧条目。关闭键一直可用。
      promptSheet.setAttribute("aria-busy", "true");
      promptFilter.disabled = true;
      promptPins.hidden = true;
      promptItems.replaceChildren(promptNode("div", "prompt-status", labels.prompts_loading));
      setPromptFilterOpen(false);
      await refreshPrompts();
      if (!promptSheet.hasAttribute("aria-busy")) return;
      promptSheet.removeAttribute("aria-busy");
      redrawPrompts(false);
      if (keyboardNavigation && !promptFilter.disabled && document.activeElement === promptSheet) {
        promptFilter.focus({ preventScroll: true });
      }
    }

    function closePromptSheet() {
      if (!promptCatsWrap.hidden) {
        setPromptFilterOpen(false);
        return;
      }
      promptSheet.removeAttribute("aria-busy");
      app.inert = false;
      promptsButton.setAttribute("aria-expanded", "false");
      if (keyboardNavigation && !promptsButton.hidden) promptsButton.focus({ preventScroll: true });
      promptSheet.classList.remove("open");
      promptSheet.setAttribute("aria-hidden", "true");
    }

    function chooseCategory(category) {
      promptCategory = category;
      setPromptFilterOpen(false);
      renderPromptSheet();
    }

    function renderCategories(groups, total) {
      promptFooter.querySelector("button")?.remove();
      promptFilter.classList.toggle("filtered", Boolean(promptCategory));
      promptCats.replaceChildren();
      function addCategory(name, count) {
        const active = name === promptCategory;
        const button = promptNode("button", "prompt-cat");
        button.dataset.cat = name;
        button.setAttribute("aria-pressed", String(active));
        button.append(promptIcon(active ? "check" : categoryIcon(name)),
          promptNode("span", "", categoryName(name) || labels.prompts_all),
          promptNode("span", "prompt-count", count));
        bindButton(button, () => chooseCategory(name));
        (name ? promptCats : promptFooter).append(button);
      }
      addCategory("", total);
      groups.forEach((items, name) => addCategory(name, items.length));
    }

    function categoryName(name) {
      return name === "未分类" ? labels.prompts_none : name;
    }

    function promptRow(item, index, pin = false) {
      const button = promptNode("button", pin ? "prompt-pin" : "prompt-item");
      button.dataset.id = item.id;
      button.setAttribute("aria-label", labels.prompts_insert + " · " + item.title);
      if (pin) {
        const icons = ["search", "checks", "branch", "pen", "chat"];
        const symbol = categoryIcon(item.category);
        const icon = ["code", "folder", "inbox"].includes(symbol) ? icons[index % icons.length] : symbol;
        button.append(promptMark(icon), promptNode("strong", "", item.title));
      } else {
        button.append(promptNode("strong", "prompt-item-title", item.title),
          promptNode("span", "prompt-item-body", item.body.replace(/\s+/g, " ").slice(0, 100)));
      }
      // 词库的 id 可以为空或重复，直接绑定当前记录。
      bindButton(button, () => insertPrompt(item));
      return button;
    }

    function renderPromptSheet() {
      const { items, categories = [] } = promptData;
      const groups = new Map(categories.map(name => [name, []]));
      const pinned = [];
      items.forEach((item, index) => {
        if (item.pinned) pinned.push(item);
        if (!groups.has(item.category)) groups.set(item.category, []);
        groups.get(item.category).push(index);
      });
      renderCategories(groups, items.length);
      promptPins.hidden = Boolean(promptCategory) || !pinned.length;
      promptPinsToggle.replaceChildren(promptIcon("pin"), labels.prompts_pinned,
        promptNode("span", "prompt-count", pinned.length), promptIcon("down"));
      setPanel(promptPinsToggle, promptPinList, !pinsFolded);
      const showPins = !promptPins.hidden && !pinsFolded;
      promptPinList.replaceChildren();
      if (showPins) pinned.forEach((item, i) => promptPinList.append(promptRow(item, i, true)));
      promptPinList.scrollTop = 0;
      promptPins.querySelector(".prompt-silk").hidden = !showPins;
      promptItems.replaceChildren();
      promptItems.classList.toggle("short", Boolean(promptCategory) && groups.get(promptCategory).length <= 4);
      for (const [name, indices] of groups) {
        if (promptCategory && name !== promptCategory) continue;
        const visible = indices.filter(i => !showPins || !items[i].pinned);
        if (!visible.length) continue;
        const heading = promptNode("h2", "prompt-heading");
        heading.append(promptMark(categoryIcon(name)), promptNode("span", "prompt-name", categoryName(name)),
          promptNode("span", "prompt-count", labels.prompts_count.replace("{n}", visible.length)));
        if (promptCategory) {
          const all = promptNode("button", "prompt-all", labels.prompts_all);
          all.id = "promptAll";
          all.append(promptIcon("right"));
          bindButton(all, () => chooseCategory(""));
          heading.append(all);
        }
        promptItems.append(heading);
        visible.forEach(i => promptItems.append(promptRow(items[i], i)));
      }
      promptItems.scrollTop = 0;
      updatePromptClearance();
    }

    // 满屏列表和折叠态只在悬浮键附近让位。常用区足够高时，列表可使用整行宽度。
    function avoidPromptActions() {
      const boundary = promptFilter.getBoundingClientRect().top - 8;
      const rows = Array.from(promptItems.children);
      const bounds = rows.map(row => row.getBoundingClientRect());
      rows.forEach((row, i) => {
        const near = bounds[i].bottom > boundary;
        row.classList.toggle("near-actions", near);
        row.classList.toggle("near-reset", near && !!promptCategory && bounds[i].top < boundary + 67);
      });
    }
    function updatePromptClearance() {
      if (!promptSheet.classList.contains("open")) return;
      const overlap = promptItems.getBoundingClientRect().bottom - promptFilter.getBoundingClientRect().top;
      promptItems.style.setProperty("--clearance", Math.max(12, overlap + 10) + "px");
      if (overlap > -8) {
        promptItems.onscroll = avoidPromptActions;
        avoidPromptActions();
      } else {
        promptItems.onscroll = null;
        promptItems.querySelectorAll(".near-actions").forEach(row => row.classList.remove("near-actions"));
      }
    }
    if ("ResizeObserver" in window) new ResizeObserver(updatePromptClearance).observe(promptItems);
    else window.addEventListener("resize", updatePromptClearance);

    function togglePromptPins() {
      const restore = rememberScroll(promptItems);
      pinsFolded = !pinsFolded;
      renderPromptSheet();
      restore();
      updatePromptClearance();
    }

    function clearPromptUndo() {
      lastAppend = null;
      promptConfirm.hidden = true;
      promptConfirm.firstElementChild.textContent = "";
      draftLabel.hidden = false;
    }

    function insertPrompt(item) {
      forgetClearedDraft();
      const before = input.value;
      const separator = before && !before.endsWith("\n") ? "\n" : "";
      input.value = before + separator + item.body;
      // textarea 会将 CRLF 归一化。记录实际内容，撤销时只移除本次追加及分隔符。
      lastAppend = { start: before.length, prefix: input.value };
      promptConfirm.firstElementChild.textContent = labels.prompts_added.replace("{title}", () => item.title);
      promptConfirm.hidden = false;
      draftLabel.hidden = true;
      closePromptSheet();
      input.setSelectionRange(input.value.length, input.value.length);
      input.scrollTop = input.scrollHeight;
    }

    function canUndoPrompt() {
      return lastAppend && input.value.startsWith(lastAppend.prefix);
    }

    input.addEventListener("input", () => {
      if (lastAppend && !canUndoPrompt()) clearPromptUndo();
    });
    bindButton(promptUndo, () => {
      if (canUndoPrompt()) {
        input.setRangeText("", lastAppend.start, lastAppend.prefix.length, "preserve");
      }
      clearPromptUndo();
    });
    bindButton(promptsButton, openPromptSheet);
    bindButton(promptPinsToggle, togglePromptPins);
    bindButton(promptSheetClose, closePromptSheet);
    bindButton(promptReset, () => chooseCategory(""));
    bindButton(promptFilter, () => setPromptFilterOpen(promptCatsWrap.hidden));
    promptCatsWrap.addEventListener("click", event => {
      if (event.target === promptCatsWrap) setPromptFilterOpen(false);
    });

    // 隔离下层控件，Tab 和 Escape 只操作当前层。
    // 只拦截换层后落在原触点附近的第二击，别挡住移向另一处的主动操作。
    const promptNotice = document.getElementById("promptNotice");
    let noticeTimer;
    let lastTransition = null;
    let repeatTouch = false;
    document.addEventListener("pointerdown", event => {
      if (!event.isPrimary) return;
      finishPromptPress();
      promptNotice.textContent = "";
      repeatTouch = lastTransition && performance.now() - lastTransition.time < 280 &&
        Math.hypot(event.clientX - lastTransition.x, event.clientY - lastTransition.y) <= 24;
      lastTransition = null;
      if (!promptSheet.contains(event.target)) return;
      keyboardNavigation = false;
      pressedPrompt = event.target.closest(".prompt-item,.prompt-pin,.prompt-cat");
    }, true);
    document.addEventListener("pointercancel", event => {
      if (event.isPrimary) finishPromptPress();
    }, true);
    document.addEventListener("pointerup", event => {
      // click 通常紧跟 pointerup。拖出按钮或长按没有 click 时也要释放刷新。
      if (event.isPrimary && pressedPrompt) releaseTimer = setTimeout(finishPromptPress, 450);
    }, true);
    document.addEventListener("click", event => {
      if (!event.detail) return;
      const button = event.target.closest("button");
      const changed = pressedPrompt && (!pressedPrompt.isConnected || pendingRedraw);
      finishPromptPress();
      if (changed || (repeatTouch && button && (sendButtons.includes(button) ||
          button.matches("[data-key],.prompt-pin,.prompt-item")))) {
        event.preventDefault();
        event.stopImmediatePropagation();
        if (changed && promptData?.items.length) {
          promptNotice.textContent = labels.prompts_reselect;
          clearTimeout(noticeTimer);
          noticeTimer = setTimeout(() => { promptNotice.textContent = ""; }, 1800);
        }
        return;
      }
      if (button && promptSheet.contains(button) &&
          button.matches("#promptSheetClose,#promptReset,.prompt-cat,.prompt-all,.prompt-item,.prompt-pin")) {
        lastTransition = { x: event.clientX, y: event.clientY, time: performance.now() };
      }
    }, true);
    window.addEventListener("pagehide", finishPromptPress);
    promptSheet.addEventListener("keydown", event => {
      keyboardNavigation = true;
      if (event.key === "Escape") {
        event.preventDefault();
        closePromptSheet();
        return;
      }
      if (event.key !== "Tab") return;
      const buttons = [...promptSheet.querySelectorAll("button")].filter(
        button => !button.disabled && button.offsetParent !== null && !button.closest("[inert]")
      );
      const first = buttons[0], last = buttons[buttons.length - 1];
      if (document.activeElement === promptSheet || document.activeElement === (event.shiftKey ? first : last)) {
        event.preventDefault();
        (event.shiftKey ? last : first).focus();
      }
    });
"""
