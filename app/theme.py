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
