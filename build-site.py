"""生成 GitHub Pages 站点：只做一件事——把每张表的手机填写界面摆出来给人看。

从 草料/<表目录>/扫码预览.html 生成 demos/<slug>/index.html，再生成根目录 index.html 作为列表。

用法：
    python build-site.py
"""
import os
import re
import shutil
import datetime
from PIL import Image
ROOT = os.path.dirname(os.path.abspath(__file__))
CAOLIAO = os.path.join(ROOT, "草料")
DEMOS = os.path.join(ROOT, "demos")
UPDATED = "2026-12-10"

# 每次构建生成一个新版本号，拼到链接上强制绕过浏览器缓存
BUILD_ID = datetime.datetime.now().strftime("%Y%m%d%H%M%S")

# 只列要展示的表；顺序即页面顺序
TABLES = [
    {"slug": "d6", "folder": "D6-消防水泵房日检记录表", "name": "消防水泵房日检记录表",
     "url": "https://qr61.cn/o81kxX/qGqRPZw"},
    {"slug": "d7", "folder": "D7-生活水泵房日检记录表", "name": "生活水泵房日检记录表",
     "url": "https://qr71.cn/o81kxX/qUFRvk3"},
    {"slug": "d10", "folder": "D10-二次加压生活水泵房日常巡查记录表", "name": "二次加压生活水泵房日常巡查记录表",
     "url": "https://qr71.cn/o81kxX/q6PMOST"},
    {"slug": "d11", "folder": "D11-1号高配房1号2号低配房日检记录表", "name": "1号高配房、1号2号低配房日检记录表",
     "url": "https://qr71.cn/o81kxX/qxaJzOD"},
    {"slug": "d12", "folder": "D12-3号低配房日检记录表", "name": "3号低配房日检记录表",
     "url": "https://qr71.cn/o81kxX/qvOjkzP"},
    {"slug": "d13", "folder": "D13-集水井月度检查", "name": "集水井月度检查（样板 B2-01）",
     "url": "https://qr71.cn/o81kxX/qi0KWCc"},
    {"slug": "d15", "folder": "D15-消防防排烟风机房月度检查", "name": "消防防排烟风机房月度检查（样板 F2-01）",
     "url": "https://qr71.cn/o81kxX/qwagxod"},
    {"slug": "d16", "folder": "D16-安全培训", "name": "安全培训（改版草稿）",
     "url": ""},
]

FONT = ('-apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", '
        '"Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif')

CACHE_META = """<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
<meta http-equiv="Pragma" content="no-cache">
<meta http-equiv="Expires" content="0">"""

DETAIL_EXTRA_CSS = """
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
  .mini-refresh {
    margin-left: auto; flex-shrink: 0;
    display: inline-flex; align-items: center; gap: 5px;
    padding: 4px 12px;
    font: inherit; font-size: 12.5px; font-weight: 700;
    color: #0060a0; background: #fff;
    border: 1px solid rgba(0,96,160,.28);
    border-radius: 999px;
    cursor: pointer;
  }
  .mini-refresh:hover { background: rgba(0,96,160,.07); border-color: #0060a0; }
  .mini-refresh:active { transform: scale(.97); }

  /* 预览区收紧底部留白 */
  .shell { padding-bottom: 26px; }

  /* 页面最下方的现场标签 */
  .labelsec {
    max-width: 960px; margin: 0 auto;
    padding: 40px 24px 56px;
    text-align: center;
    border-top: 1px solid #eef1f5;
  }
  .labelsec h2 {
    margin: 0 0 18px;
    font-size: 16px; font-weight: 700; color: #41474f; letter-spacing: .2px;
  }
  .labelframe {
    display: inline-block;
    padding: 14px;
    background: #fff;
    border-radius: 12px;
    box-shadow: 0 1px 3px rgba(16,24,40,.07), 0 8px 24px rgba(16,24,40,.05);
  }
  .labelframe img {
    display: block; height: auto; border-radius: 4px;
  }
  .labelframe img.landscape { width: min(886px, 78vw); }
  .labelframe img.portrait  { width: min(400px, 62vw); }
  .labelmeta {
    margin: 14px 0 0; font-size: 12.5px; color: #868e99;
  }
  .labelmeta code {
    padding: 2px 7px; border-radius: 5px;
    background: #f2f4f7; color: #4a5c6b;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 12px;
  }
  .sitefoot {
    padding: 20px 24px 36px;
    text-align: center; font-size: 12px; color: #a2abb6;
  }

  @media (max-width: 460px) {
    .phone { width: 340px; height: 720px; border-width: 7px; border-radius: 32px; }
    .sitehead { padding: 10px 14px; font-size: 12.5px; }
    .labelsec { padding: 28px 14px 40px; }
    .labelframe img.landscape { width: 88vw; }
    .labelframe img.portrait  { width: 62vw; }
  }
""".replace("FONT_STACK", FONT)

HUB_CSS = """
  * { box-sizing: border-box; }
  body {
    margin: 0; background: #fff; color: #1f2329;
    font-family: FONT_STACK; line-height: 1.6;
    -webkit-font-smoothing: antialiased;
  }
  .wrap { max-width: 680px; margin: 0 auto; padding: 34px 18px 40px; }

  .top {
    display: flex; align-items: center; gap: 14px;
    margin-bottom: 22px;
  }
  .top h1 {
    margin: 0; font-size: 22px; font-weight: 800; letter-spacing: -.3px;
  }
  .refresh {
    margin-left: auto; flex-shrink: 0;
    padding: 8px 16px;
    font: inherit; font-size: 14px; font-weight: 700;
    color: #0060a0; background: #fff;
    border: 1px solid rgba(0,96,160,.3);
    border-radius: 999px;
    cursor: pointer;
  }
  .refresh:active { transform: scale(.97); }

  .grid { list-style: none; margin: 0; padding: 0; display: grid; gap: 12px; }

  .cardlink {
    display: flex; align-items: center; gap: 12px;
    padding: 20px 18px;
    background: #fff;
    border: 1px solid #e3e8ef;
    border-radius: 14px;
    text-decoration: none; color: inherit;
  }
  .cardlink:active { border-color: #0060a0; background: #f7fbfe; }
  .cardlink .name { font-size: 18px; font-weight: 750; line-height: 1.35; }
  .cardlink .chev { margin-left: auto; font-size: 24px; color: #c3cad7; }

  @media (max-width: 430px) {
    .wrap { padding: 24px 14px 32px; }
    .cardlink { padding: 18px 15px; }
    .cardlink .name { font-size: 17px; }
    .top h1 { font-size: 20px; }
  }
""".replace("FONT_STACK", FONT)

REFRESH_JS = """<script>
(function () {
  var b = document.getElementById('miniRefresh');
  if (!b) return;
  b.addEventListener('click', function () {
    b.textContent = '刷新中';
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
    btn.textContent = '刷新中';
    // 绕过缓存：换一个带时间戳的地址重新加载
    location.replace(location.pathname + '?v=' + Date.now());
  });
})();
</script>
"""


def strip_side_notes(html, name):
    """去掉左侧内部说明（老曹反馈、决策记录等），只留手机预览。"""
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

    html = re.sub(r"<title>.*?</title>",
                  f"<title>{table['name']}</title>", html, count=1, flags=re.S)

    if "</style>" not in html:
        raise SystemExit(f"{table['name']}: 找不到 </style>")
    html = html.replace("</style>", DETAIL_EXTRA_CSS + "\n</style>", 1)

    if "</head>" in html:
        html = html.replace("</head>", CACHE_META + "\n</head>", 1)

    head = f"""<header class="sitehead">
  <a href="../../"><span aria-hidden="true">←</span> 返回</a>
  <button class="mini-refresh" id="miniRefresh" type="button">⟳ 刷新</button>
</header>

"""
    out_dir = os.path.join(DEMOS, table["slug"])
    os.makedirs(out_dir, exist_ok=True)

    # 有短链且标签图已出，才在底部放标签；还没出码的表只出填写界面预览
    label_src = os.path.join(CAOLIAO, table["folder"], "标签.png")
    label_dst = os.path.join(out_dir, "label.png")
    if table.get("url") and os.path.exists(label_src):
        shutil.copyfile(label_src, label_dst)
        lw, lh = Image.open(label_src).size
        orient = "portrait" if lh > lw else "landscape"
        tail = f"""
<section class="labelsec">
  <h2>现场标签</h2>
  <div class="labelframe">
    <img class="{orient}" src="label.png?v={BUILD_ID}" alt="{table['name']} 二维码标签" width="{lw}" height="{lh}" loading="lazy" decoding="async">
  </div>
  <p class="labelmeta">扫码地址：<code>{table['url']}</code></p>
</section>

<footer class="sitefoot">南路科技 NanluTech</footer>
"""
    else:
        print(f"  提示：{'缺 url' if not table.get('url') else '缺标签图'}，{table['name']} 不出标签区")
        if os.path.exists(label_dst):
            os.remove(label_dst)
        tail = """
<footer class="sitefoot">南路科技 NanluTech</footer>
"""

    if "<body>" not in html:
        raise SystemExit(f"{table['name']}: 找不到 <body>")
    html = html.replace("<body>", "<body>\n" + head, 1)
    html = html.replace("</body>", tail + REFRESH_JS + "\n</body>", 1)

    out = os.path.join(out_dir, "index.html")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    return out


def build_hub():
    items = []
    for t in TABLES:
        items.append(f"""    <li>
      <a class="cardlink" href="demos/{t['slug']}/?v={BUILD_ID}">
        <span class="name">{t['name']}</span>
        <span class="chev" aria-hidden="true">›</span>
      </a>
    </li>""")

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>设备巡检表</title>
<meta name="theme-color" content="#0060A0">
<meta name="robots" content="noindex">
{CACHE_META}
<style>
{HUB_CSS}
</style>
</head>
<body>

<main class="wrap">
  <div class="top">
    <h1>设备巡检表</h1>
    <button class="refresh" id="refreshBtn" type="button">⟳ 刷新</button>
  </div>

  <ul class="grid">
{chr(10).join(items)}
  </ul>
</main>

{HUB_JS}

</body>
</html>
"""
    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(html)


def main():
    os.makedirs(DEMOS, exist_ok=True)
    for name in ("downloads", "qr"):
        p = os.path.join(ROOT, name)
        if os.path.isdir(p):
            shutil.rmtree(p)
            print("删除", name + "/")
    for t in TABLES:
        p = build_detail(t)
        print("生成", os.path.relpath(p, ROOT))
    build_hub()
    print("生成 index.html")


if __name__ == "__main__":
    main()
