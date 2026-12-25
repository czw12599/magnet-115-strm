"""三套主题：light 清爽浅色 / dark 深色科技 / orange 暖橙。
两个页面共用同一份覆盖 CSS 和切换脚本，主题存数据卷 theme.json。"""

THEME_CSS = """
  /* ---------- 主题切换按钮 ---------- */
  .theme-btn{margin-left:auto;flex:none;background:rgba(255,255,255,.18);color:#fff;
    border:1px solid rgba(255,255,255,.4);border-radius:999px;padding:9px 18px;
    font-size:14px;font-weight:600;cursor:pointer;box-shadow:none;backdrop-filter:blur(4px)}
  .theme-btn:hover:not(:disabled){background:rgba(255,255,255,.3);box-shadow:none}
  .tabs{display:flex;gap:10px;margin-bottom:16px}
  .tabs a{flex:1;text-align:center;padding:12px;border-radius:12px;text-decoration:none;font-weight:600}
  .tabs .on{background:linear-gradient(135deg,#2563eb,#0284c7);color:#fff;box-shadow:0 6px 16px rgba(37,99,235,.25)}
  .tabs .off{background:#fff;color:#334155;border:1px solid #e2e8f0}

  /* ---------- 深色科技 ---------- */
  body[data-theme="dark"]{background:radial-gradient(900px 420px at 15% -5%,rgba(30,58,138,.4),transparent),
    radial-gradient(800px 400px at 90% 0,rgba(124,45,18,.35),transparent),#0b1120;color:#e2e8f0}
  body[data-theme="dark"] .hero{background:linear-gradient(120deg,#172554,#1e3a8a 50%,#164e63);
    box-shadow:0 18px 40px rgba(0,0,0,.5)}
  body[data-theme="dark"] .card{background:rgba(17,28,48,.9);border-color:#1e293b;box-shadow:0 12px 32px rgba(0,0,0,.35)}
  body[data-theme="dark"] .card-head .ic{background:#1e293b}
  body[data-theme="dark"] .card-head .desc,body[data-theme="dark"] .hint{color:#64748b}
  body[data-theme="dark"] label{color:#cbd5e1}
  body[data-theme="dark"] input[type="text"],body[data-theme="dark"] input[type="password"],
  body[data-theme="dark"] input[type="number"],body[data-theme="dark"] input[type="time"],
  body[data-theme="dark"] select{background:#0f172a;border-color:#334155;color:#e2e8f0}
  body[data-theme="dark"] input:focus,body[data-theme="dark"] select:focus{background:#0f172a;border-color:#38bdf8}
  body[data-theme="dark"] input[type="checkbox"]{accent-color:#38bdf8}
  body[data-theme="dark"] button.ghost{background:#1e293b;color:#e2e8f0;border-color:#334155}
  body[data-theme="dark"] button.ghost:hover:not(:disabled){background:#273549}
  body[data-theme="dark"] .status-line{background:#0f172a;border-color:#1e293b}
  body[data-theme="dark"] #qrBox,body[data-theme="dark"] #qrBox115{background:#0f172a;border-color:#334155}
  body[data-theme="dark"] #resultList,body[data-theme="dark"] #folderList,
  body[data-theme="dark"] #history{background:#0f172a;border-color:#1e293b}
  body[data-theme="dark"] .rrow,body[data-theme="dark"] .frow,body[data-theme="dark"] .hrow,
  body[data-theme="dark"] .row{border-bottom-color:#16233c}
  body[data-theme="dark"] .rrow:hover,body[data-theme="dark"] .frow:hover{background:#172a4a}
  body[data-theme="dark"] .rrow:has(.resck:checked){background:#172a4a}
  body[data-theme="dark"] #crumbs{color:#64748b}
  body[data-theme="dark"] #crumbs a{color:#38bdf8}
  body[data-theme="dark"] .seg{background:#111c30;border-color:#1e293b}
  body[data-theme="dark"] .seg div{color:#94a3b8}
  body[data-theme="dark"] .seg div.on-xunlei,body[data-theme="dark"] .seg div.on-pan115{color:#fff}
  body[data-theme="dark"] .seg .on{background:#1e293b;color:#7dd3fc;box-shadow:none}
  body[data-theme="dark"] .cleanup{background:#2a1f08;border-color:#713f12;color:#fcd34d}
  body[data-theme="dark"] .cleanup label{color:#fcd34d}
  body[data-theme="dark"] #log{background:#050a16;color:#6ee7b7}
  body[data-theme="dark"] .tabs .off{background:#111c30;color:#cbd5e1;border-color:#1e293b}
  body[data-theme="dark"] .target-line{background:#052e22;color:#34d399;border-color:#065f46}
  body[data-theme="dark"] .switch{color:#cbd5e1}
  body[data-theme="dark"] .row span{color:#64748b}
  body[data-theme="dark"] #msg,body[data-theme="dark"] #autoMsg,
  body[data-theme="dark"] #alistMsg{color:#7dd3fc}

  /* ---------- 暖橙 ---------- */
  body[data-theme="orange"]{background:radial-gradient(900px 420px at 85% -80px,rgba(249,115,22,.18),transparent 60%),
    radial-gradient(800px 400px at -10% 0,rgba(244,63,94,.10),transparent 55%),#fff7ec;color:#3f2a17}
  body[data-theme="orange"] .hero{background:linear-gradient(120deg,#ea580c,#f97316 50%,#f43f5e);
    box-shadow:0 18px 40px rgba(249,115,22,.3)}
  body[data-theme="orange"] .card{border-color:#fdebd3;border-radius:24px;box-shadow:0 8px 26px rgba(194,65,12,.07)}
  body[data-theme="orange"] .card-head .ic{background:#fff3e4;border-radius:50%}
  body[data-theme="orange"] .card-head .desc,body[data-theme="orange"] .hint{color:#c2a37e}
  body[data-theme="orange"] label{color:#7c5a36}
  body[data-theme="orange"] input[type="text"],body[data-theme="orange"] input[type="password"],
  body[data-theme="orange"] input[type="number"],body[data-theme="orange"] input[type="time"],
  body[data-theme="orange"] select{background:#fffaf3;border-color:#f3d9b8}
  body[data-theme="orange"] input:focus,body[data-theme="orange"] select:focus{border-color:#f97316;
    box-shadow:0 0 0 4px rgba(249,115,22,.15)}
  body[data-theme="orange"] input[type="checkbox"]{accent-color:#f97316}
  body[data-theme="orange"] button{background:linear-gradient(120deg,#f97316,#fb923c);
    box-shadow:0 6px 16px rgba(249,115,22,.3);border-radius:999px}
  body[data-theme="orange"] button.ghost{background:#fff3e4;color:#9a3412;border-color:#fde2c4;box-shadow:none}
  body[data-theme="orange"] button.ghost:hover:not(:disabled){background:#ffe9d2}
  body[data-theme="orange"] .theme-btn{background:rgba(255,255,255,.2);color:#fff;border-color:rgba(255,255,255,.45)}
  body[data-theme="orange"] .status-line{background:#fffaf3;border-color:#fde2c4}
  body[data-theme="orange"] #resultList,body[data-theme="orange"] #folderList,
  body[data-theme="orange"] #history{border-color:#fde2c4;background:#fffdf9}
  body[data-theme="orange"] .rrow,body[data-theme="orange"] .frow,body[data-theme="orange"] .hrow,
  body[data-theme="orange"] .row{border-bottom-color:#fdf0dd}
  body[data-theme="orange"] .rrow:hover,body[data-theme="orange"] .frow:hover{background:#fff3e4}
  body[data-theme="orange"] .rrow:has(.resck:checked){background:#fff3e4}
  body[data-theme="orange"] #crumbs{color:#c2a37e}
  body[data-theme="orange"] #crumbs a{color:#ea580c}
  body[data-theme="orange"] .seg{background:#ffe9d2;border-color:#fde2c4;border-radius:999px}
  body[data-theme="orange"] .seg div{color:#a1805f;border-radius:999px}
  body[data-theme="orange"] .seg .on{background:#fff;color:#ea580c}
  body[data-theme="orange"] .seg div.on-xunlei,body[data-theme="orange"] .seg div.on-pan115{color:#fff}
  body[data-theme="orange"] .seg div.on-xunlei{background:linear-gradient(120deg,#f97316,#fb923c)}
  body[data-theme="orange"] .cleanup{background:#fff7ed;border-color:#fed7aa;color:#9a3412}
  body[data-theme="orange"] .cleanup label{color:#9a3412}
  body[data-theme="orange"] #log{background:#2b1a0e;color:#fcd9a8;border-color:#713f12}
  body[data-theme="orange"] .tabs a{border-radius:999px}
  body[data-theme="orange"] .tabs .on{background:linear-gradient(135deg,#f97316,#fb923c);
    box-shadow:0 6px 16px rgba(249,115,22,.3)}
  body[data-theme="orange"] .tabs .off{background:#fff;color:#7c5a36;border-color:#fde2c4}
  body[data-theme="orange"] .switch{color:#7c5a36}
  body[data-theme="orange"] .sw.on{background:linear-gradient(120deg,#f97316,#fb923c)}
  body[data-theme="orange"] .row span{color:#c2a37e}
  body[data-theme="orange"] #msg,body[data-theme="orange"] #autoMsg,
  body[data-theme="orange"] #alistMsg{color:#ea580c}
"""

THEME_BUTTON = '<button class="theme-btn" id="btnTheme" type="button">🎨 主题切换</button>'

THEME_JS = """
<script>
(function(){
  var order = ["light", "dark", "orange"];
  function apply(t){ document.body.dataset.theme = t; }
  fetch("/api/theme").then(function(r){ return r.json(); })
    .then(function(j){ if(j && j.theme) apply(j.theme); }).catch(function(){});
  var btn = document.getElementById("btnTheme");
  if(btn) btn.onclick = function(){
    var cur = document.body.dataset.theme || "light";
    var next = order[(order.indexOf(cur) + 1) % order.length];
    apply(next);
    fetch("/api/theme", {method:"POST", headers:{"Content-Type":"application/json"},
      body: JSON.stringify({theme: next})}).catch(function(){});
  };
})();
</script>
"""

SHELL_CSS = """
  /* ---------- 顶部标题栏 + 左侧功能区 ---------- */
  .topbar{display:flex;align-items:center;gap:14px;padding:15px 26px;
    background:rgba(255,255,255,.78);backdrop-filter:blur(8px);border-bottom:1px solid #e2e8f0}
  .topbar .logo{width:46px;height:46px;flex:0 0 46px;border-radius:13px;font-size:24px;
    background:linear-gradient(135deg,#2563eb,#06b6d4);border:0;color:#fff;
    box-shadow:0 8px 20px rgba(37,99,235,.35)}
  .topbar h1{font-size:22px;color:#0f172a}
  .topbar .ver{background:#dbeafe;color:#1d4ed8}
  .topbar .sub{color:#64748b;font-size:12.5px;margin-top:2px}
  .top-actions{margin-left:auto;display:flex;align-items:center;gap:10px}
  .top-btn{padding:9px 18px;border-radius:999px;font-size:14px;font-weight:600;background:#fff;
    color:#1d4ed8;border:1px solid #dbe4ee;box-shadow:0 4px 14px rgba(37,99,235,.14);
    cursor:pointer;font-family:inherit;white-space:nowrap}
  .top-btn:hover:not(:disabled){background:#eff6ff;box-shadow:0 4px 14px rgba(37,99,235,.2)}
  #updateInfo{font-size:13px;color:#64748b}
  .top-actions .theme-btn{margin-left:0;background:#fff;color:#1d4ed8;border:1px solid #dbe4ee;
    box-shadow:0 4px 14px rgba(37,99,235,.14);backdrop-filter:none}
  body[data-theme="dark"] .top-actions .theme-btn{background:#111c30;color:#7dd3fc;border-color:#1e293b;box-shadow:none}
  body[data-theme="orange"] .top-actions .theme-btn{color:#ea580c;border-color:#fde2c4}
  .shell{display:grid;grid-template-columns:280px minmax(0,1fr);align-items:start}
  .side-nav{position:sticky;top:0;padding:22px 14px;min-height:calc(100vh - 117px);
    background:transparent;border-right:1px solid #e2e8f0}
  .big-nav{display:flex;align-items:center;gap:13px;padding:17px 16px;border-radius:17px;
    cursor:pointer;margin-bottom:8px;background:#fff;border:1.5px solid #e2e8f0;
    text-decoration:none;transition:.15s}
  .big-nav:hover{transform:translateY(-1px)}
  .big-ic{width:50px;height:50px;flex:0 0 50px;border-radius:15px;background:#eff6ff;
    display:flex;align-items:center;justify-content:center;font-size:26px}
  .big-ic.alt{background:#fff3e4}
  .big-title{font-size:19px;font-weight:800;color:#0f172a}
  .big-desc{font-size:12.5px;color:#94a3b8;margin-top:3px}
  .big-nav.magnet.on{background:linear-gradient(135deg,#2563eb,#0284c7);border-color:transparent;
    box-shadow:0 12px 26px rgba(37,99,235,.35)}
  .big-nav.strm.on{background:linear-gradient(135deg,#f97316,#f43f5e);border-color:transparent;
    box-shadow:0 12px 26px rgba(249,115,22,.35)}
  .big-nav.on .big-title{color:#fff}
  .big-nav.on .big-desc{color:rgba(255,255,255,.85)}
  .big-nav.on .big-ic{background:rgba(255,255,255,.22)}
  .subnav{margin:4px 0 16px 24px;padding-left:14px;border-left:2px solid #dbeafe}
  .sub-item{display:flex;align-items:center;gap:9px;padding:10px 13px;border-radius:11px;
    font-size:14.5px;font-weight:600;color:#64748b;cursor:pointer;margin-bottom:4px;text-decoration:none}
  .sub-item.on-xunlei{background:#eff6ff;color:#1d4ed8}
  .sub-item.on-pan115{background:#fff3e4;color:#c2410c}
  .content{padding:22px 24px 40px;min-width:0}
  .content .wrap{max-width:1100px;margin:0 auto;padding:0}
  @media (max-width:860px){
    .shell{grid-template-columns:minmax(0,1fr)}
    .side-nav{position:static;min-height:0;display:flex;flex-wrap:wrap;gap:8px;align-items:stretch}
    .big-nav{flex:1;min-width:200px;margin-bottom:0}
    .subnav{display:flex;gap:8px;margin:0;width:100%;border-left:0;padding-left:0}
    .sub-item{flex:1;justify-content:center;background:#fff;border:1px solid #e2e8f0}
    .content{padding:16px 12px 36px}
    .topbar{flex-wrap:wrap;padding:14px 16px}
  }
  body[data-theme="dark"] .topbar{background:rgba(11,17,32,.85);border-bottom-color:#1e293b}
  body[data-theme="dark"] .topbar h1{color:#e2e8f0}
  body[data-theme="dark"] .topbar .sub{color:#94a3b8}
  body[data-theme="dark"] .topbar .ver{background:#1e293b;color:#7dd3fc}
  body[data-theme="dark"] .top-btn{background:#111c30;color:#7dd3fc;border-color:#1e293b;box-shadow:none}
  body[data-theme="dark"] .side-nav{background:transparent;border-right-color:#1e293b}
  body[data-theme="dark"] .big-nav{background:#111c30;border-color:#1e293b}
  body[data-theme="dark"] .big-title{color:#e2e8f0}
  body[data-theme="dark"] .big-desc{color:#64748b}
  body[data-theme="dark"] .big-ic{background:#1e293b}
  body[data-theme="dark"] .big-nav.on .big-title{color:#fff}
  body[data-theme="dark"] .big-nav.on .big-desc{color:rgba(255,255,255,.85)}
  body[data-theme="dark"] .subnav{border-left-color:#1e293b}
  body[data-theme="dark"] .sub-item{color:#94a3b8}
  body[data-theme="dark"] .sub-item.on-xunlei{background:#172a4a;color:#7dd3fc}
  body[data-theme="dark"] .sub-item.on-pan115{background:#431407;color:#fdba74}
  body[data-theme="orange"] .topbar{background:rgba(255,250,243,.85);border-bottom-color:#fde2c4}
  body[data-theme="orange"] .topbar .logo{background:linear-gradient(135deg,#f97316,#f43f5e);
    box-shadow:0 8px 20px rgba(249,115,22,.35)}
  body[data-theme="orange"] .topbar h1{color:#3f2a17}
  body[data-theme="orange"] .topbar .sub{color:#a1805f}
  body[data-theme="orange"] .topbar .ver{background:#ffedd5;color:#c2410c}
  body[data-theme="orange"] .top-btn{color:#ea580c;border-color:#fde2c4;box-shadow:0 4px 14px rgba(249,115,22,.14)}
  body[data-theme="orange"] .side-nav{background:transparent;border-right-color:#f3d9b8}
  body[data-theme="orange"] .big-nav{border-color:#fde2c4}
  body[data-theme="orange"] .big-title{color:#3f2a17}
  body[data-theme="orange"] .big-desc{color:#c2a37e}
  body[data-theme="orange"] .big-nav.on .big-title{color:#fff}
  body[data-theme="orange"] .big-nav.on .big-desc{color:rgba(255,255,255,.85)}
  body[data-theme="orange"] .subnav{border-left-color:#fde2c4}
  body[data-theme="orange"] .sub-item{color:#a1805f}
  body[data-theme="orange"] .sub-item.on-xunlei{background:#fff3e4;color:#ea580c}
  body[data-theme="orange"] .sub-item.on-pan115{background:#ffedd5;color:#c2410c}

  /* 顶部标题栏色块，随主题变化 */
  .topbar{padding:30px 26px;background:linear-gradient(120deg,#2563eb,#0284c7);
    border-bottom:0;box-shadow:0 6px 20px rgba(37,99,235,.28)}
  .topbar .logo{width:56px;height:56px;flex:0 0 56px;font-size:29px}
  .topbar h1{font-size:25px}
  body[data-theme] .topbar h1{color:#fff}
  body[data-theme] .topbar .sub{color:rgba(255,255,255,.85)}
  body[data-theme] .topbar .ver{background:rgba(255,255,255,.22);color:#fff}
  body[data-theme] .topbar .logo{background:rgba(255,255,255,.2);box-shadow:none}
  body[data-theme] .top-btn,body[data-theme] .top-actions .theme-btn{
    background:rgba(255,255,255,.16);color:#fff;border:1px solid rgba(255,255,255,.4);box-shadow:none}
  body[data-theme] #updateInfo{color:rgba(255,255,255,.9)}
  body[data-theme="dark"] .topbar{background:linear-gradient(120deg,#0f2044,#155e75);
    box-shadow:0 6px 20px rgba(0,0,0,.45)}
  body[data-theme="orange"] .topbar{background:linear-gradient(120deg,#f97316,#f43f5e);
    box-shadow:0 6px 20px rgba(249,115,22,.3)}

  .top-actions button{width:auto;margin-top:0;flex:0 0 auto}

  .topbar h1{color:#fff}
  .topbar .sub{color:rgba(255,255,255,.85)}
  .topbar .ver{background:rgba(255,255,255,.22);color:#fff}
  .topbar .logo{background:rgba(255,255,255,.2);box-shadow:none}
  .top-actions .top-btn,.top-actions .theme-btn{background:rgba(255,255,255,.16);color:#fff;
    border:1px solid rgba(255,255,255,.4);box-shadow:none}
"""


def topbar_html(logo: str, update: bool = False) -> str:
    upd = ('<button class="top-btn" id="btnUpdate" type="button">⬆️ 检查更新</button>'
           '<span id="updateInfo"></span>') if update else ""
    return f"""
<div class="topbar">
  <div class="logo">{logo}</div>
  <div><h1>magnet-115-strm<span class="ver">v__APP_VERSION__</span></h1>
  <div class="sub">磁力转存到迅雷 / 115 网盘 · 115 目录树生成 STRM</div></div>
  <div class="top-actions">{upd}{THEME_BUTTON}</div>
</div>
<div class="shell">
"""


def sidebar_html(active: str) -> str:
    """active: 'magnet' 或 'strm'。磁力转存页的子项带 id 供切换网盘。"""
    strm_on = " on" if active == "strm" else ""
    magnet_on = " on" if active == "magnet" else ""
    if active == "magnet":
        sub = """
  <div class="subnav">
    <div class="sub-item on-xunlei" id="segXunlei">☁️ 迅雷网盘</div>
    <div class="sub-item" id="segPan115">☁️ 115 网盘</div>
  </div>"""
    else:
        sub = """
  <div class="subnav">
    <a class="sub-item" href="/">☁️ 迅雷网盘</a>
    <a class="sub-item" href="/">☁️ 115 网盘</a>
  </div>"""
    return f"""
<aside class="side-nav">
  <a class="big-nav strm{strm_on}" href="/strm">
    <div class="big-ic alt">🎬</div>
    <div><div class="big-title">115-STRM</div><div class="big-desc">目录树生成 STRM</div></div>
  </a>
  <a class="big-nav magnet{magnet_on}" href="/">
    <div class="big-ic">🧲</div>
    <div><div class="big-title">磁力转存</div><div class="big-desc">搜索磁力 · 转存到网盘</div></div>
  </a>{sub}
</aside>
<main class="content">
"""
