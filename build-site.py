"""生成 GitHub Pages 站点。

从 草料/ 读取每张表的 扫码预览.html 与 标签.png，去掉内部批注（左侧说明），
输出到 demos/<slug>/index.html + label.png，并重写根目录 index.html 作为总览。

用法：
    python build-site.py
"""
import os
import re
import shutil
import datetime
import zipfile
from urllib.parse import quote

from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
CAOLIAO = os.path.join(ROOT, "草料")
DEMOS = os.path.join(ROOT, "demos")
DOWNLOADS = os.path.join(ROOT, "downloads")
UPDATED = "2026-12-10"

# 每次构建生成一个新的版本号，拼到链接上强制绕过浏览器/CDN 缓存
BUILD_ID = datetime.datetime.now().strftime("%Y%m%d%H%M%S")

# ZIP 内文件时间戳固定，保证「内容不变则打包字节不变」
ZIP_EPOCH = (2020, 1, 1, 0, 0, 0)

TABLES = [
    {
        "code": "D6",
        "slug": "d6",
        "folder": "D6-消防水泵房日检记录表",
        "name": "消防水泵房日检记录表",
        "cadence": "每日检查",
        "desc": "13 个检查项，含喷淋泵、消防泵管道压力读数与两台稳压泵的控制方式；照片必填，末尾填巡查员。",
        "url": "https://qr61.cn/o81kxX/qGqRPZw",
    },
    {
        "code": "D7",
        "slug": "d7",
        "folder": "D7-生活水泵房日检记录表",
        "name": "生活水泵房日检记录表",
        "cadence": "每日检查",
        "desc": "11 个检查项，覆盖泵房卫生照明、阀门管路、电流压力、水泵运转与控制柜状态。",
        "url": "https://qr71.cn/o81kxX/qUFRvk3",
    },
    {
        "code": "D10",
        "slug": "d10",
        "folder": "D10-二次加压生活水泵房日常巡查记录表",
        "name": "二次加压生活水泵房日常巡查记录表",
        "cadence": "每周至少 1 次",
        "desc": "14 个检查项，检查项下方直接标注标准与参数（≤65℃、0.3~0.6MPa 等），异常须拍照说明。",
        "url": "https://qr71.cn/o81kxX/q6PMOST",
    },
    {
        "code": "D11",
        "slug": "d11",
        "folder": "D11-1号高配房配电房日检记录表",
        "name": "1号高配房/配电房日检记录表",
        "cadence": "每日 · 白班/晚班各 1 次",
        "desc": "15 个检查项，表头带班别（白班/晚班）。变压器高压 10kV ±7%、低压 400V ±7%、温度 ≤65℃ 三项填实测值，本机房 4 台变压器，运行几台拍几张。",
        "url": "https://qr71.cn/o81kxX/qxaJzOD",
    },
    {
        "code": "D12",
        "slug": "d12",
        "folder": "D12-2号高配房配电房日检记录表",
        "name": "2号高配房/配电房日检记录表",
        "cadence": "每日 · 白班/晚班各 1 次",
        "desc": "与 1 号高配房内容完全一致，仅变压器运行台数不同（本机房 2 台，可选 1 台或 2 台）。",
        "url": "https://qr71.cn/o81kxX/qvOjkzP",
    },
]

FONT = ('-apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", '
        '"Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif')

DETAIL_EXTRA_CSS = """
  /* ===== 站点头部 ===== */
  .sitehead {
    position: sticky; top: 0; z-index: 30;
    display: flex; align-items: center; gap: 10px;
    padding: 11px 20px;
    background: rgba(255,255,255,.9);
    backdrop-filter: saturate(180%) blur(14px);
    -webkit-backdrop-filter: saturate(180%) blur(14px);
    border-bottom: 1px solid #e3e8ef;
    font-size: 13.5px;
  }
  .sitehead a {
    color: #0060a0; text-decoration: none; font-weight: 600;
    display: inline-flex; align-items: center; gap: 5px;
  }
  .sitehead a:hover { text-decoration: underline; }
  .sitehead .sep { color: #c3cad4; }
  .sitehead .here { color: #1f2329; font-weight: 600; }
  .sitehead .code {
    margin-left: auto;
    padding: 2px 9px; border-radius: 999px;
    font-size: 12px; font-weight: 700; letter-spacing: .3px;
    color: #0060a0; background: rgba(0,96,160,.1);
    border: 1px solid rgba(0,96,160,.2);
  }

  /* 详情页刷新按钮 */
  .mini-refresh {
    margin-left: auto;
    flex-shrink: 0;
    display: inline-flex; align-items: center; gap: 5px;
    padding: 4px 12px;
    font: inherit; font-size: 12.5px; font-weight: 700;
    color: #0060a0;
    background: #fff;
    border: 1px solid rgba(0,96,160,.28);
    border-radius: 999px;
    cursor: pointer;
    transition: background .16s, border-color .16s;
  }
  .mini-refresh:hover { background: rgba(0,96,160,.07); border-color: #0060a0; }
  .mini-refresh:active { transform: scale(.97); }
  .sitehead .code { margin-left: 0; }

  /* 手机预览区收紧底部留白 */
  .shell { padding-bottom: 26px; }

  /* ===== 标签区 ===== */
  .labelsec {
    max-width: 960px; margin: 0 auto;
    padding: 6px 24px 56px;
    text-align: center;
  }
  .labelsec .lh2 {
    font-size: 17px; font-weight: 700; letter-spacing: .2px;
    margin: 0 0 6px; color: #1f2329;
  }
  .labelsec .lhint {
    margin: 0 0 20px; font-size: 12.5px; color: #868e99;
  }
  .labelframe {
    display: inline-block;
    padding: 14px;
    background: #fff;
    border-radius: 12px;
    box-shadow: 0 1px 3px rgba(16,24,40,.07), 0 8px 24px rgba(16,24,40,.05);
  }
  .labelframe img {
    display: block; width: min(886px, 76vw); height: auto; border-radius: 4px;
  }
  .lmeta {
    margin: 18px 0 0; font-size: 12.5px; color: #868e99;
  }
  .lmeta code {
    padding: 2px 7px; border-radius: 5px;
    background: #f2f4f7; color: #4a5c6b;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 12px;
  }

  /* ===== 页脚 ===== */
  .sitefoot {
    padding: 22px 24px 40px;
    text-align: center;
    font-size: 12px;
    color: #a2abb6;
    border-top: 1px solid #e3e8ef;
  }

  /* ===== 窄屏 ===== */
  @media (max-width: 460px) {
    .phone { width: 340px; height: 720px; border-width: 7px; border-radius: 32px; }
    .sitehead { padding: 10px 14px; font-size: 12.5px; }
    .labelsec { padding: 6px 14px 44px; }
    .labelframe img { width: 88vw; }
  }
"""

HUB_CSS = """
  :root {
    --brand: #0060A0;
    --brand-light: #1a78b8;
    --ink: #0f1c26;
    --ink-soft: #4a5c6b;
    --ink-mute: #7a8b99;
    --bg: #ffffff;
    --bg-soft: #f5f8fb;
    --line: #e3eaf1;
    --card: #ffffff;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --ink: #eaf1f7;
      --ink-soft: #a8bac8;
      --ink-mute: #7d90a0;
      --bg: #0b1620;
      --bg-soft: #101f2b;
      --line: #1d3242;
      --card: #0f1d29;
    }
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: FONT_STACK;
    color: var(--ink);
    background: var(--bg);
    line-height: 1.7;
    -webkit-font-smoothing: antialiased;
  }
  .wrap { max-width: 1080px; margin: 0 auto; padding: 64px 24px 40px; }

  /* ===== 强制刷新按钮 ===== */
  .herotop {
    display: flex; align-items: flex-start;
    justify-content: space-between; gap: 18px;
    margin-bottom: 20px;
  }
  .hbtns { display: flex; align-items: center; gap: 10px; flex-shrink: 0; }
  .dlbtn {
    display: inline-flex; align-items: center; gap: 7px;
    padding: 9px 16px;
    font: inherit; font-size: 13px; font-weight: 700;
    color: #fff; text-decoration: none;
    background: var(--brand);
    border: 1px solid var(--brand);
    border-radius: 999px;
    white-space: nowrap;
    box-shadow: 0 2px 8px color-mix(in srgb, var(--brand) 26%, transparent);
    transition: background .16s, transform .12s;
  }
  .dlbtn:hover { background: var(--brand-light); border-color: var(--brand-light); }
  .dlbtn:active { transform: scale(.97); }
  .refresh {
    display: inline-flex; align-items: center; gap: 7px;
    flex-shrink: 0;
    padding: 8px 15px;
    font: inherit; font-size: 13px; font-weight: 700;
    color: var(--brand);
    background: var(--card);
    border: 1px solid color-mix(in srgb, var(--brand) 34%, var(--line));
    border-radius: 999px;
    cursor: pointer;
    transition: background .16s, border-color .16s, transform .12s;
  }
  .refresh:hover {
    background: color-mix(in srgb, var(--brand) 8%, var(--card));
    border-color: var(--brand);
  }
  .refresh:active { transform: scale(.97); }
  .refresh .ri { font-size: 15px; line-height: 1; display: inline-block; }
  .refresh.busy .ri { animation: spin .8s linear infinite; }
  @keyframes spin { to { transform: rotate(360deg); } }

  .hero { margin-bottom: 34px; }
  .badge {
    display: inline-flex; align-items: center; gap: 7px;
    padding: 5px 13px; border-radius: 999px;
    font-size: 12.5px; font-weight: 700; letter-spacing: .3px;
    color: var(--brand); background: color-mix(in srgb, var(--brand) 10%, transparent);
    border: 1px solid color-mix(in srgb, var(--brand) 22%, transparent);
    margin-bottom: 20px;
  }
  .badge::before {
    content: ""; width: 6px; height: 6px; border-radius: 50%; background: var(--brand);
  }
  .hero h1 {
    margin: 0 0 12px;
    font-size: clamp(26px, 4.4vw, 36px);
    line-height: 1.25; font-weight: 800; letter-spacing: -.6px;
  }
  .hero p {
    margin: 0; max-width: 40em;
    color: var(--ink-soft); font-size: 15.5px;
  }

  .grid { list-style: none; margin: 0; padding: 0; display: grid; gap: 20px; }

  .cardlink {
    display: grid;
    grid-template-columns: 260px 1fr;
    gap: 24px;
    align-items: center;
    padding: 20px;
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 16px;
    text-decoration: none;
    color: inherit;
    transition: border-color .18s, transform .16s, box-shadow .18s;
  }
  .cardlink:hover {
    border-color: color-mix(in srgb, var(--brand) 45%, var(--line));
    transform: translateY(-2px);
    box-shadow: 0 10px 28px rgba(16,24,40,.09);
  }
  .thumb {
    background: #fff;
    border-radius: 10px;
    padding: 10px;
    border: 1px solid var(--line);
  }
  .thumb img { display: block; width: 100%; height: auto; border-radius: 4px; }

  .thumb.preview {
    display: flex; flex-direction: column; gap: 5px;
    align-items: center; justify-content: center;
    min-height: 130px;
    background: linear-gradient(180deg, #f7fafd, #eef4fa);
    border-style: dashed;
    border-color: #cfdbe8;
  }
  .thumb.preview .tp-ic { font-size: 26px; line-height: 1; filter: saturate(.85); }
  .thumb.preview .tp-t { font-size: 13px; font-weight: 700; color: #5b7186; }
  .thumb.preview .tp-s { font-size: 11.5px; color: #93a3b3; }

  .cardlink h2 {
    margin: 0 0 6px; font-size: 18.5px; font-weight: 750; letter-spacing: -.2px;
  }
  .cardmeta {
    display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 10px;
  }
  .tag {
    padding: 2px 9px; border-radius: 6px;
    font-size: 11.5px; font-weight: 700; letter-spacing: .3px;
    color: var(--brand); background: color-mix(in srgb, var(--brand) 9%, transparent);
  }
  .tag.plain { color: var(--ink-mute); background: var(--bg-soft); border: 1px solid var(--line); }
  .cardlink .desc {
    margin: 0 0 12px; color: var(--ink-soft); font-size: 14px; line-height: 1.65;
  }
  .go {
    display: inline-flex; align-items: center; gap: 6px;
    font-size: 14px; font-weight: 700; color: var(--brand);
  }
  .cardlink:hover .go { gap: 10px; }

  /* 卡片底部的「看二维码」直达按钮（不能套在 .cardlink 里） */
  .cardacts {
    display: grid; grid-template-columns: 260px minmax(0, 1fr); gap: 24px;
    padding: 0 20px; margin: 10px 0 0;
  }
  .qbtn {
    grid-column: 2; justify-self: start;
    display: inline-flex; align-items: center; gap: 7px;
    padding: 11px 18px;
    font-size: 15px; font-weight: 750; text-decoration: none;
    color: #fff; background: var(--brand);
    border-radius: 10px;
    box-shadow: 0 2px 10px rgba(0,96,160,.24);
  }
  .qbtn:hover { background: #00528a; }
  @media (max-width: 760px) {
    .cardacts { grid-template-columns: 1fr; gap: 0; padding: 0; margin: 10px 0 0; }
    .qbtn { grid-column: 1; justify-self: stretch; justify-content: center; }
  }

  .sitefoot {
    max-width: 1080px;
    margin: 0 auto;
    padding: 26px 24px 48px;
    font-size: 12.5px;
    color: var(--ink-mute);
    text-align: center;
    border-top: 1px solid var(--line);
  }

  @media (max-width: 760px) {
    .wrap { padding: 40px 18px 28px; }
    .cardlink { grid-template-columns: 1fr; gap: 16px; padding: 16px; }
    .thumb { padding: 8px; }
    .herotop { flex-direction: column-reverse; align-items: stretch; gap: 14px; }
    .hbtns { flex-wrap: wrap; }
    .dlbtn { flex: 1; justify-content: center; }
    .refresh { align-self: flex-start; }
  }
  @media (prefers-reduced-motion: reduce) {
    * { transition: none !important; }
  }
""".replace("FONT_STACK", FONT)


CACHE_META = """<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
<meta http-equiv="Pragma" content="no-cache">
<meta http-equiv="Expires" content="0">"""

REFRESH_JS = """<script>
(function () {
  var b = document.getElementById('miniRefresh');
  if (!b) return;
  b.addEventListener('click', function () {
    document.getElementById('miniRefresh').textContent = '刷新中';
    location.replace(location.pathname + '?v=' + Date.now());
  });
})();
</script>
"""

HUB_JS = """<script>
(function () {
  var btn = document.getElementById('refreshBtn');
  if (!btn) return;
  btn.addEventListener('click', function () {
    btn.classList.add('busy');
    btn.querySelector('.rt').textContent = '刷新中';
    // 绕过缓存：换一个带时间戳的地址重新加载
    location.replace(location.pathname + '?v=' + Date.now());
  });

  // 从缓存返回（按了浏览器后退）时，把按钮文字恢复
  window.addEventListener('pageshow', function (e) {
    if (e.persisted) {
      btn.classList.remove('busy');
      btn.querySelector('.rt').textContent = '刷新';
    }
  });
})();
</script>
"""


DL_CSS = """
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: FONT_STACK;
    color: #1f2329;
    background: #f4f6f9;
    line-height: 1.6;
    -webkit-font-smoothing: antialiased;
  }
  a { color: #0060a0; }

  .sitehead {
    position: sticky; top: 0; z-index: 30;
    display: flex; align-items: center; gap: 10px;
    padding: 11px 20px;
    background: rgba(255,255,255,.92);
    backdrop-filter: saturate(180%) blur(14px);
    -webkit-backdrop-filter: saturate(180%) blur(14px);
    border-bottom: 1px solid #e3e8ef;
    font-size: 13.5px;
  }
  .sitehead a {
    color: #0060a0; text-decoration: none; font-weight: 600;
    display: inline-flex; align-items: center; gap: 5px;
  }
  .sitehead a:hover { text-decoration: underline; }
  .sitehead .sep { color: #c3cad4; }
  .sitehead .here { color: #1f2329; font-weight: 600; }

  .dlwrap { max-width: 1060px; margin: 0 auto; padding: 38px 24px 76px; }
  .dlwrap h1 {
    margin: 0 0 10px;
    font-size: clamp(23px, 3.4vw, 30px);
    font-weight: 800; letter-spacing: -.4px;
  }
  .lead {
    margin: 0 0 26px; max-width: 46em;
    font-size: 14.5px; color: #5b6572; line-height: 1.7;
  }

  /* ===== 一键下载 ===== */
  .batch {
    display: flex; flex-wrap: wrap; align-items: center; gap: 12px;
    padding: 18px 20px;
    background: #fff;
    border: 1px solid #e3e8ef;
    border-radius: 14px;
    box-shadow: 0 1px 3px rgba(16,24,40,.05);
    margin-bottom: 40px;
  }
  .bbtn {
    display: inline-flex; align-items: center; gap: 7px;
    padding: 11px 20px;
    font: inherit; font-size: 14px; font-weight: 700;
    text-decoration: none;
    border-radius: 9px;
    border: 1px solid rgba(0,96,160,.3);
    color: #0060a0; background: #fff;
    transition: background .16s, border-color .16s, transform .12s;
  }
  .bbtn:hover { background: rgba(0,96,160,.06); border-color: #0060a0; }
  .bbtn:active { transform: scale(.985); }
  .bbtn.primary {
    color: #fff; background: #0060a0; border-color: #0060a0;
    box-shadow: 0 2px 8px rgba(0,96,160,.24);
  }
  .bbtn.primary:hover { background: #00528a; }
  .bhint { font-size: 12.5px; color: #8b96a3; }

  /* ===== 分区 ===== */
  .sec { margin-bottom: 44px; }
  .sec-h {
    display: flex; align-items: baseline; flex-wrap: wrap; gap: 10px;
    margin: 0 0 5px;
    font-size: 18px; font-weight: 750; letter-spacing: -.2px;
  }
  .sec-h .cnt {
    font-size: 12px; font-weight: 700; color: #0060a0;
    padding: 2px 9px; border-radius: 999px;
    background: rgba(0,96,160,.09);
  }
  .sec-p { margin: 0 0 18px; font-size: 13px; color: #868e99; }

  .grid { display: grid; gap: 18px; }
  .grid.wide { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .grid.square { grid-template-columns: repeat(3, minmax(0, 1fr)); }

  .cell {
    margin: 0;
    display: flex; flex-direction: column;
    background: #fff;
    border: 1px solid #e3e8ef;
    border-radius: 12px;
    overflow: hidden;
    transition: border-color .16s, box-shadow .16s, transform .14s;
  }
  .cell:hover {
    border-color: rgba(0,96,160,.4);
    box-shadow: 0 8px 22px rgba(16,24,40,.08);
    transform: translateY(-2px);
  }
  .cell .pic {
    display: block;
    padding: 12px;
    background: #fafbfc;
    border-bottom: 1px solid #eef1f5;
    line-height: 0;
  }
  .cell .pic img { display: block; width: 100%; height: auto; border-radius: 3px; }
  .grid.square .cell .pic img { aspect-ratio: 1 / 1; object-fit: contain; }
  .cell figcaption {
    display: flex; flex-direction: column; gap: 3px;
    padding: 11px 13px 13px;
  }
  .cname { font-size: 13.5px; font-weight: 700; line-height: 1.4; }
  .cmeta {
    font-size: 11.5px; color: #97a1ac;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  }
  .cbtn {
    align-self: flex-start;
    margin-top: 7px;
    display: inline-flex; align-items: center; gap: 5px;
    padding: 5px 13px;
    font-size: 12.5px; font-weight: 700;
    text-decoration: none; color: #0060a0;
    border: 1px solid rgba(0,96,160,.28);
    border-radius: 999px;
    background: #fff;
  }
  .cbtn:hover { background: rgba(0,96,160,.07); border-color: #0060a0; }

  .note {
    margin: 8px 0 0;
    padding: 14px 16px;
    font-size: 12.5px; color: #8b96a3;
    background: #fff;
    border: 1px dashed #d8e0e9;
    border-radius: 10px;
    line-height: 1.7;
  }

  /* ===== 手机提示（只在窄屏显示） ===== */
  .mhint {
    display: none;
    margin: 0 0 18px;
    padding: 13px 15px;
    font-size: 13px; line-height: 1.75;
    color: #1f4b6b;
    background: linear-gradient(180deg, #f2f8fd, #e9f3fb);
    border: 1px solid #cfe2f2;
    border-radius: 12px;
  }
  .mhint b { color: #00528a; }
  .mhint ol { margin: 6px 0 0; padding-left: 20px; }
  .mhint li { margin: 2px 0; }
  @media (max-width: 760px) {
    .mhint { display: block; }
  }

  .sitefoot {
    padding: 22px 24px 40px;
    text-align: center; font-size: 12px; color: #a2abb6;
    border-top: 1px solid #e3e8ef;
  }

  @media (max-width: 760px) {
    .dlwrap { padding: 26px 16px 56px; }
    .grid.wide { grid-template-columns: 1fr; }
    .grid.square { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
    .batch { padding: 15px 16px; gap: 9px; }
    .bbtn { width: 100%; justify-content: center; }
    .bhint { width: 100%; text-align: center; }
  }
""".replace("FONT_STACK", FONT)


# 手机端保存：桌面保留原生 download；触屏设备改走系统分享（能直接存相册），
# 不支持的（微信 / QQ 内置浏览器）就打开原图，让用户长按「保存图片」。
DL_JS = """
<script>
(function () {
  var isTouch = window.matchMedia('(pointer: coarse)').matches ||
                /Android|iPhone|iPad|iPod|HarmonyOS|Mobile/i.test(navigator.userAgent);
  if (!isTouch) return;

  function openImage(url) {
    var w = window.open(url, '_blank');
    if (!w) location.href = url;
  }

  document.addEventListener('click', function (e) {
    var a = e.target.closest ? e.target.closest('[data-save]') : null;
    if (!a) return;

    var url = a.getAttribute('href');
    var name = a.getAttribute('download') || '二维码.png';

    // 微信 / QQ 内置浏览器没有 Web Share，直接开图，长按保存
    if (!navigator.canShare) return;

    e.preventDefault();
    fetch(url)
      .then(function (r) { return r.blob(); })
      .then(function (b) {
        var f = new File([b], name, { type: b.type || 'image/png' });
        if (!navigator.canShare({ files: [f] })) throw new Error('no file share');
        return navigator.share({ files: [f], title: name }).catch(function (err) {
          if (err && err.name === 'AbortError') return; // 用户取消，别弹新页
          openImage(url);
        });
      })
      .catch(function () { openImage(url); });
  }, false);
})();
</script>
"""


def safe_name(text):
    """把表名转成安全的文件名片段。"""
    for ch in ('/', '\\', ':', '*', '?', '"', '<', '>', '|'):
        text = text.replace(ch, '-')
    return text


def make_preview(src, dst, max_side, binarize=False):
    """生成页面预览用的小图；下载仍用原图。

    1640×1640 的二维码原图只有 20 KB，传得不慢，慢在浏览器解码：
    解码位图 = 1640×1640×4B ≈ 10.3 MB/张，卡片里只显示 300px 左右，5 张就白烧 50 MB 内存，
    低端手机和老电脑上会明显卡住。预览图 640px 足够 2x 屏，下载链接照旧指向原图。

    binarize：二维码是纯黑白，缩放会糊边，二值化后 PNG 从 27 KB 掉到 3 KB，边上也更锐，
    缩小后在屏上照样能扫。带文字的标签图不能二值化（字会变毛刺），只在二维码上开。
    扩展名决定格式：.webp 走有损（标签图 12 KB），.png 走无损（二维码 3 KB）。
    """
    with Image.open(src) as im:
        im = im.convert("RGB")
        w, h = im.size
        scale = max_side / max(w, h)
        if scale < 1:
            im = im.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)
        if binarize:
            im = im.convert("L").point(lambda p: 255 if p > 128 else 0).convert("RGB")
        if dst.lower().endswith(".webp"):
            im.save(dst, "WEBP", quality=85, method=6)
        else:
            im.save(dst, "PNG", optimize=True, dpi=(72, 72))
        return im.size


def make_zip(path, items):
    """把若干 (磁盘路径, 包内文件名) 打包成 zip。

    时间戳写死，不取源文件 mtime：图片内容没变时，重新打包得到的字节完全一致，
    git 里就不会反复出现无意义的二进制变更（每次约 270 KB，纯属垃圾增长）。
    """
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for src, arc in items:
            info = zipfile.ZipInfo(arc, date_time=ZIP_EPOCH)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(src, "rb") as f:
                z.writestr(info, f.read())
    return path


def build_downloads():
    """生成 downloads/：单张下载页 + 两个整包 ZIP。"""
    if os.path.isdir(DOWNLOADS):
        shutil.rmtree(DOWNLOADS)
    os.makedirs(DOWNLOADS)

    tables = [t for t in TABLES if t.get("url")]

    label_items, logo_items = [], []
    label_cards, logo_cards = [], []

    for t in tables:
        folder = os.path.join(CAOLIAO, t["folder"])
        out_dir = os.path.join(DOWNLOADS, t["slug"])
        os.makedirs(out_dir, exist_ok=True)
        base = f"{t['code']}-{safe_name(t['name'])}"

        # 现场标签 886x443
        lab_src = os.path.join(folder, "标签.png")
        if not os.path.exists(lab_src):
            raise SystemExit(f"缺少标签图：{lab_src}")
        lab_dst = os.path.join(out_dir, "label.png")
        shutil.copyfile(lab_src, lab_dst)
        lab_thumb = os.path.join(out_dir, "label-preview.webp")
        tw, th = make_preview(lab_src, lab_thumb, 560)
        lab_arc = base + "-标签-30x60mm.png"
        label_items.append((lab_dst, lab_arc))
        label_cards.append(f"""      <figure class="cell">
        <a class="pic" href="{t['slug']}/label.png?v={BUILD_ID}" download="{lab_arc}" data-save>
          <img src="{t['slug']}/label-preview.webp?v={BUILD_ID}" alt="{t['name']} 二维码标签" width="{tw}" height="{th}" loading="lazy" decoding="async">
        </a>
        <figcaption>
          <div class="cname">{t['name']}</div>
          <div class="cmeta">{t['code']} · 886 × 443 px · 30 × 60 mm</div>
          <a class="cbtn" href="{t['slug']}/label.png?v={BUILD_ID}" download="{lab_arc}" data-save>下载标签</a>
        </figcaption>
      </figure>""")

        # 带 logo 二维码 1640x1640
        logo_src = os.path.join(folder, "二维码-带logo.png")
        if not os.path.exists(logo_src):
            raise SystemExit(f"缺少带 logo 二维码：{logo_src}")
        logo_dst = os.path.join(out_dir, "qr-logo.png")
        shutil.copyfile(logo_src, logo_dst)
        logo_thumb = os.path.join(out_dir, "qr-logo-preview.png")
        qw, qh = make_preview(logo_src, logo_thumb, 640, binarize=True)
        logo_arc = base + "-二维码-带logo.png"
        logo_items.append((logo_dst, logo_arc))
        logo_cards.append(f"""      <figure class="cell">
        <a class="pic" href="{t['slug']}/qr-logo.png?v={BUILD_ID}" download="{logo_arc}" data-save>
          <img src="{t['slug']}/qr-logo-preview.png?v={BUILD_ID}" alt="{t['name']} 带 Logo 二维码" width="{qw}" height="{qh}" loading="lazy" decoding="async">
        </a>
        <figcaption>
          <div class="cname">{t['name']}</div>
          <div class="cmeta">{t['code']} · 1640 × 1640 px</div>
          <a class="cbtn" href="{t['slug']}/qr-logo.png?v={BUILD_ID}" download="{logo_arc}" data-save>下载二维码</a>
        </figcaption>
      </figure>""")

    zip_label_name = "全部标签-30x60mm.zip"
    zip_logo_name = "全部带logo二维码.zip"
    make_zip(os.path.join(DOWNLOADS, zip_label_name), label_items)
    make_zip(os.path.join(DOWNLOADS, zip_logo_name), logo_items)

    n = len(tables)
    pending = [t for t in TABLES if not t.get("url")]
    pending_note = ""
    if pending:
        names = "、".join(f"{t['code']} {t['name']}" for t in pending)
        pending_note = (
            f'\n  <p class="note">另有 {len(pending)} 张表尚未建表出码：{names}。'
            "出码后会自动出现在本页，无需改链接。</p>"
        )

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>二维码下载 · 设备巡检</title>
<meta name="robots" content="noindex">
<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
<meta http-equiv="Pragma" content="no-cache">
<meta http-equiv="Expires" content="0">
<style>
{DL_CSS}
</style>
</head>
<body>

<header class="sitehead">
  <a href="../"><span aria-hidden="true">←</span> 全部表格</a>
  <span class="sep">/</span>
  <span class="here">二维码下载</span>
</header>

<main class="dlwrap">
  <h1>二维码下载</h1>
  <p class="lead">每张表提供两种图：<b>现场标签</b>是排好版的 30 × 60 mm 成品图，可直接送印刷；<b>带 Logo 二维码</b>是正方形单码，需要自己排版时用。点图片或「下载」按钮保存单张，也可以整包下载。</p>

  <div class="mhint">
    <b>手机上下载：</b>
    <ol>
      <li>点任意一张图 → 打开原图 → <b>长按图片 → 保存图片</b>，存进相册（微信里也能这样存）。</li>
      <li>iPhone / 安卓 Chrome 可直接点「<b>下载</b>」，会弹系统菜单，选「存储图像」或「保存到相册」。</li>
      <li>整包 ZIP：iOS 存到「文件」App 后长按解压；只想存几张图，就用上面单张的方式，别下整包。</li>
    </ol>
  </div>

  <div class="batch">
    <a class="bbtn primary" href="{quote(zip_label_name)}" download="{zip_label_name}">
      <span aria-hidden="true">⬇</span> 一键下载全部标签（{n} 张）
    </a>
    <a class="bbtn" href="{quote(zip_logo_name)}" download="{zip_logo_name}">
      <span aria-hidden="true">⬇</span> 一键下载全部带 Logo 二维码（{n} 张）
    </a>
    <span class="bhint">整包为 ZIP，解压即用；手机上建议单张长按保存</span>
  </div>

  <section class="sec">
    <h2 class="sec-h">现场标签 <span class="cnt">{n} 张</span></h2>
    <p class="sec-p">886 × 443 px（约 375 DPI），对应 30 × 60 mm。打印时按 30 × 60 mm 实际尺寸输出，过塑后贴到机房门口。</p>
    <div class="grid wide">
{chr(10).join(label_cards)}
    </div>
  </section>

  <section class="sec">
    <h2 class="sec-h">带 Logo 二维码 <span class="cnt">{n} 张</span></h2>
    <p class="sec-p">1640 × 1640 px 正方形，中间嵌公司 Logo。</p>
    <div class="grid square">
{chr(10).join(logo_cards)}
    </div>
  </section>
{pending_note}
</main>

<footer class="sitefoot">南路科技 NanluTech · 更新于 {UPDATED}</footer>

{DL_JS}
</body>
</html>
"""
    with open(os.path.join(DOWNLOADS, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    return n


def strip_side_notes(html, name):
    """去掉左侧内部说明（老曹反馈、决策记录等），只保留手机预览。"""
    pattern = re.compile(r'<aside class="side">.*?</aside>\s*', re.S)
    html, n = pattern.subn("", html, count=1)
    if n != 1:
        raise SystemExit(f"{name}: 未找到 <aside class=\"side\">，结构可能已变，中止")
    return html


def anonymize(html, name):
    """示例里的填写人不要出现具体同事姓名，换成中性占位。"""
    html, n = re.subn(r"value: '老曹'", "value: '微信名'", html)
    if n == 0:
        print(f"  提示：{name} 未找到填写人姓名占位，跳过")
    return html


def build_detail(table):
    src = os.path.join(CAOLIAO, table["folder"], "扫码预览.html")
    if not os.path.exists(src):
        raise SystemExit(f"缺少文件：{src}")
    html = open(src, encoding="utf-8").read()

    html = strip_side_notes(html, table["name"])
    html = anonymize(html, table["name"])

    # 标题
    html = re.sub(
        r"<title>.*?</title>",
        f"<title>{table['name']} · 扫码填写预览</title>",
        html,
        count=1,
        flags=re.S,
    )

    # 追加站点样式
    if "</style>" not in html:
        raise SystemExit(f"{table['name']}: 找不到 </style>")
    html = html.replace("</style>", DETAIL_EXTRA_CSS + "\n</style>", 1)

    # 禁止缓存，避免领导看到旧版
    if "</head>" in html:
        html = html.replace("</head>", CACHE_META + "\n</head>", 1)

    head = f"""<header class="sitehead">
  <a href="../../"><span aria-hidden="true">←</span> 全部表格</a>
  <span class="sep">/</span>
  <span class="here">{table['name']}</span>
  <button class="mini-refresh" id="miniRefresh" type="button" title="强制重新加载，绕过缓存">
    <span aria-hidden="true">⟳</span> 刷新
  </button>
  <span class="code">{table['code']}</span>
</header>

"""
    label_ok = bool(table.get("url"))
    if label_ok:
        tail = f"""
<section class="labelsec">
  <div class="lh2">现场标签</div>
  <p class="lhint">打印后贴到配电房门口，30 × 60 mm，扫码直接进入填写页</p>
  <div class="labelframe">
    <img src="label.png?v={BUILD_ID}" alt="{table['name']} 二维码标签" width="886" height="443">
  </div>
  <p class="lmeta">扫码地址：<code>{table['url']}</code></p>
</section>

<footer class="sitefoot">南路科技 NanluTech · 更新于 {UPDATED}</footer>
"""
    else:
        tail = f"""
<footer class="sitefoot">南路科技 NanluTech · 表单预览 · 更新于 {UPDATED}</footer>
"""

    if "<body>" not in html:
        raise SystemExit(f"{table['name']}: 找不到 <body>")
    html = html.replace("<body>", "<body>\n" + head, 1)
    html = html.replace("</body>", tail + REFRESH_JS + "\n</body>", 1)

    out_dir = os.path.join(DEMOS, table["slug"])
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(html)

    label_src = os.path.join(CAOLIAO, table["folder"], "标签.png")
    label_dst = os.path.join(out_dir, "label.png")
    if label_ok:
        if not os.path.exists(label_src):
            raise SystemExit(f"缺少标签图：{label_src}")
        shutil.copyfile(label_src, label_dst)
    elif os.path.exists(label_dst):
        os.remove(label_dst)
    return os.path.join(out_dir, "index.html")


# ===== 老人友好版二维码页 =====
# 一屏一张图、字号大、按钮大。核心不是「下载」，而是「看得见 + 能存下来」：
# 长按保存是主路径，截屏是兜底，两者都能进相册。
QR_CSS = """
:root {
  --ink: #1f2329; --ink2: #41474f; --muted: #7b8794;
  --line: #e0e5ec; --brand: #0060a0;
}
* { box-sizing: border-box; }
body {
  margin: 0; background: #fff; color: var(--ink);
  font-family: FONT_STACK;
  -webkit-text-size-adjust: 100%;
  padding-bottom: 40px;
}
.topbar {
  position: sticky; top: 0; z-index: 10;
  display: flex; align-items: center; gap: 12px;
  padding: 14px 16px;
  background: rgba(255,255,255,.96);
  border-bottom: 1px solid var(--line);
}
.topbar a {
  color: var(--brand); text-decoration: none;
  font-size: 17px; font-weight: 700;
  padding: 4px 2px;
}
.qwrap { max-width: 600px; margin: 0 auto; padding: 20px 16px 0; }
.qname {
  margin: 0 0 6px; font-size: 23px; line-height: 1.35;
  font-weight: 800; letter-spacing: -.3px;
}
.qcode { margin: 0 0 22px; font-size: 15px; color: var(--muted); }

.block { margin: 0 0 34px; }
.bh {
  display: flex; align-items: center; gap: 9px;
  margin: 0 0 6px; font-size: 18px; font-weight: 800;
}
.bh .num {
  display: inline-flex; align-items: center; justify-content: center;
  width: 26px; height: 26px; border-radius: 50%;
  background: var(--brand); color: #fff; font-size: 15px;
}
.bhint { margin: 0 0 14px; font-size: 16px; color: var(--ink2); line-height: 1.6; }

.qimg {
  display: block; padding: 14px;
  background: #fff; border: 2px solid var(--line); border-radius: 16px;
}
.qimg img {
  display: block; margin: 0 auto;
  width: auto; max-width: 100%; max-height: 46vh; height: auto;
}

.steps {
  margin: 14px 0 12px; padding: 14px 16px;
  background: #f2f8fd; border: 1px solid #cfe2f2; border-radius: 12px;
  font-size: 16px; line-height: 1.9; color: #17405c;
}
.steps b { color: #00528a; }
.steps p { margin: 0; }

.big {
  display: flex; align-items: center; justify-content: center; gap: 10px;
  width: 100%; padding: 18px 20px;
  font: inherit; font-size: 19px; font-weight: 800;
  text-decoration: none; color: #fff; background: var(--brand);
  border: none; border-radius: 14px;
  box-shadow: 0 6px 18px rgba(0,96,160,.26);
}
.big:active { transform: scale(.99); }

.alt { margin: 10px 0 0; font-size: 15px; color: var(--muted); line-height: 1.7; }
.alt b { color: var(--ink2); }

.tip {
  margin: 0 0 22px; padding: 14px 16px;
  font-size: 15px; line-height: 1.8; color: #5b6572;
  background: #fff; border: 1px dashed #d8e0e9; border-radius: 12px;
}
.foot { padding: 6px 16px 30px; text-align: center; font-size: 13px; color: #a7b0ba; }

/* 选择页 */
.pick { display: grid; gap: 14px; margin: 0 0 26px; padding: 0; list-style: none; }
.pick a {
  display: flex; align-items: center; gap: 14px;
  padding: 14px; text-decoration: none; color: inherit;
  background: #fff; border: 2px solid var(--line); border-radius: 16px;
}
.pick a:active { border-color: var(--brand); }
.pick img {
  flex: none; width: 132px; height: 66px; object-fit: contain;
  background: #fafbfc; border: 1px solid var(--line); border-radius: 8px;
}
.pick .t { font-size: 17px; font-weight: 800; line-height: 1.4; }
.pick .s { margin-top: 3px; font-size: 13.5px; color: var(--muted); }
.pick .chev { margin-left: auto; font-size: 24px; color: #c3cad7; }
@media (max-width: 430px) {
  .pick img { width: 104px; height: 52px; }
  .pick .t { font-size: 16px; }
}
""".replace("FONT_STACK", FONT)


def build_qr_pages():
    """qr/<slug>/ 单表大图页 + qr/ 选择页。给不懂操作的人用。"""
    out_root = os.path.join(ROOT, "qr")
    if os.path.isdir(out_root):
        shutil.rmtree(out_root)
    os.makedirs(out_root)

    tables = [t for t in TABLES if t.get("url")]
    cards = []

    for t in tables:
        slug = t["slug"]
        out_dir = os.path.join(out_root, slug)
        os.makedirs(out_dir, exist_ok=True)
        back = "../"  # qr/<slug>/ -> qr/
        label_href = f"../../downloads/{slug}/label.png?v={BUILD_ID}"
        logo_href = f"../../downloads/{slug}/qr-logo.png?v={BUILD_ID}"
        label_arc = f"{t['code']}-{safe_name(t['name'])}-标签-30x60mm.png"
        logo_arc = f"{t['code']}-{safe_name(t['name'])}-二维码-带logo.png"

        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{t['name']} · 二维码</title>
<meta name="robots" content="noindex">
{CACHE_META}
<style>
{QR_CSS}
</style>
</head>
<body>

<div class="topbar"><a href="{back}"><span aria-hidden="true">←</span> 返回全部二维码</a></div>

<main class="qwrap">
  <h1 class="qname">{t['name']}</h1>
  <p class="qcode">编号 {t['code']} · {t['cadence']}</p>

  <section class="block">
    <div class="bh"><span class="num">1</span> 打印用（带表名）</div>
    <p class="bhint">这张是要打印出来贴门口的那张，送印刷店直接印。</p>
    <a class="qimg" href="{label_href}" target="_blank" rel="noopener">
      <img src="{label_href}" alt="{t['name']} 标签" width="886" height="443" decoding="async">
    </a>
    <div class="steps">
      <p><b>存到手机相册：</b></p>
      <p>① 用手指<b>长按</b>上面这张图</p>
      <p>② 弹出菜单里点「<b>保存图片</b>」</p>
    </div>
    <a class="big" href="{label_href}" download="{label_arc}" data-save>保存这张图</a>
    <p class="alt">存不下来也别急：<b>直接截屏</b>，图片一样会进相册。</p>
  </section>

  <section class="block">
    <div class="bh"><span class="num">2</span> 扫码用（方形码）</div>
    <p class="bhint">只有正方形二维码，需要自己排版时用。</p>
    <a class="qimg" href="{logo_href}" target="_blank" rel="noopener">
      <img src="{logo_href}" alt="{t['name']} 二维码" width="1640" height="1640" decoding="async">
    </a>
    <div class="steps">
      <p><b>存到手机相册：</b></p>
      <p>① 用手指<b>长按</b>上面这张图</p>
      <p>② 弹出菜单里点「<b>保存图片</b>」</p>
    </div>
    <a class="big" href="{logo_href}" download="{logo_arc}" data-save>保存这张二维码</a>
  </section>

  <p class="tip">点一下图片可以看大图，双指能放大。看不清就把手机横过来。</p>
</main>

<footer class="foot">南路科技 NanluTech · 更新于 {UPDATED}</footer>

{DL_JS}
</body>
</html>
"""
        with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(html)

        cards.append(f"""    <li>
      <a href="{slug}/">
        <img src="../../downloads/{slug}/label.png?v={BUILD_ID}" alt="{t['name']} 标签预览" loading="lazy">
        <div>
          <div class="t">{t['name']}</div>
          <div class="s">编号 {t['code']}</div>
        </div>
        <span class="chev" aria-hidden="true">›</span>
      </a>
    </li>""")

    index_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>下载二维码 · 设备巡检</title>
<meta name="robots" content="noindex">
{CACHE_META}
<style>
{QR_CSS}
</style>
</head>
<body>

<div class="topbar"><a href="../"><span aria-hidden="true">←</span> 返回首页</a></div>

<main class="qwrap">
  <h1 class="qname">下载二维码</h1>
  <p class="qcode">点你要的那一张，进去后<b>按住图片</b>选「保存图片」</p>

  <ul class="pick">
{chr(10).join(cards)}
  </ul>
</main>

<footer class="foot">南路科技 NanluTech · 更新于 {UPDATED}</footer>

</body>
</html>
"""
    with open(os.path.join(out_root, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(index_html)
    return len(tables)


def build_hub():
    items = []
    for t in TABLES:
        if t.get("url"):
            thumb = (f'<div class="thumb"><img src="demos/{t["slug"]}/label.png?v={BUILD_ID}" '
                     f'alt="{t["name"]} 标签预览" loading="lazy"></div>')
        else:
            thumb = (f'<div class="thumb preview"><span class="tp-ic">📱</span>'
                     f'<span class="tp-t">手机填写界面</span>'
                     f'<span class="tp-s">点开查看完整表单</span></div>')
        items.append(f"""    <li>
      <a class="cardlink" href="demos/{t['slug']}/?v={BUILD_ID}">
        {thumb}
        <div>
          <h2>{t['name']}</h2>
          <div class="cardmeta">
            <span class="tag">编号 {t['code']}</span>
            <span class="tag plain">{t['cadence']}</span>
          </div>
          <p class="desc">{t['desc']}</p>
          <span class="go">查看手机填写界面 →</span>
        </div>
      </a>
      {f'<div class="cardacts"><a class="qbtn" href="qr/{t["slug"]}/"><span aria-hidden="true">⬇</span> 看二维码 · 可保存到相册</a></div>' if t.get("url") else ''}
    </li>""")

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>设备巡检二维码 · 示例预览 · 南路科技</title>
<meta name="description" content="设备巡检表扫码填写界面与现场二维码标签的示例预览。">
<meta name="theme-color" content="#0060A0">
<meta name="robots" content="noindex">
<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
<meta http-equiv="Pragma" content="no-cache">
<meta http-equiv="Expires" content="0">
<style>
{HUB_CSS}
</style>
</head>
<body>

<main class="wrap">
  <header class="hero">
    <div class="herotop">
      <div class="badge">示例预览</div>
      <div class="hbtns">
        <a class="dlbtn" href="downloads/"><span aria-hidden="true">⬇</span> 下载二维码</a>
        <a class="dlbtn" href="qr/"><span aria-hidden="true">📱</span> 手机上看大图</a>
        <button class="refresh" id="refreshBtn" type="button" title="看到的是旧内容？点这里强制重新加载">
          <span class="ri" aria-hidden="true">⟳</span><span class="rt">刷新</span>
        </button>
      </div>
    </div>
    <h1>设备巡检二维码</h1>
    <p>每张巡检表在手机上的实际填写界面，部分表格附有现场张贴的二维码标签。点开任意一张查看完整效果。</p>
  </header>

  <ul class="grid">
{chr(10).join(items)}
  </ul>
</main>

<footer class="sitefoot">南路科技 NanluTech · 更新于 {UPDATED}</footer>

{HUB_JS}

</body>
</html>
"""
    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(html)


def main():
    os.makedirs(DEMOS, exist_ok=True)
    for t in TABLES:
        p = build_detail(t)
        print("生成", os.path.relpath(p, ROOT))
    n = build_downloads()
    print(f"生成 downloads/（{n} 张表，含 2 个整包 ZIP）")
    m = build_qr_pages()
    print(f"生成 qr/（{m} 张单表大图页 + 选择页）")
    build_hub()
    print("生成 index.html（总览）")


if __name__ == "__main__":
    main()
