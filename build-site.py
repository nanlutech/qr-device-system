"""生成 GitHub Pages 站点。

从 草料/ 读取每张表的 扫码预览.html 与 标签.png，去掉内部批注（左侧说明），
输出到 demos/<slug>/index.html + label.png，并重写根目录 index.html 作为总览。

用法：
    python build-site.py
"""
import os
import re
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
CAOLIAO = os.path.join(ROOT, "草料")
DEMOS = os.path.join(ROOT, "demos")
UPDATED = "2026-12-09"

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

  .hero { margin-bottom: 46px; }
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
  }
  @media (prefers-reduced-motion: reduce) {
    * { transition: none !important; }
  }
""".replace("FONT_STACK", FONT)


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

    head = f"""<header class="sitehead">
  <a href="../../"><span aria-hidden="true">←</span> 全部表格</a>
  <span class="sep">/</span>
  <span class="here">{table['name']}</span>
  <span class="code">{table['code']}</span>
</header>

"""
    tail = f"""
<section class="labelsec">
  <div class="lh2">现场标签</div>
  <p class="lhint">打印后贴到泵房门口，30 × 60 mm，扫码直接进入填写页</p>
  <div class="labelframe">
    <img src="label.png" alt="{table['name']} 二维码标签" width="886" height="443">
  </div>
  <p class="lmeta">扫码地址：<code>{table['url']}</code></p>
</section>

<footer class="sitefoot">南路科技 NanluTech · 更新于 {UPDATED}</footer>
"""

    if "<body>" not in html:
        raise SystemExit(f"{table['name']}: 找不到 <body>")
    html = html.replace("<body>", "<body>\n" + head, 1)
    html = html.replace("</body>", tail + "\n</body>", 1)

    out_dir = os.path.join(DEMOS, table["slug"])
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(html)

    label_src = os.path.join(CAOLIAO, table["folder"], "标签.png")
    if not os.path.exists(label_src):
        raise SystemExit(f"缺少标签图：{label_src}")
    shutil.copyfile(label_src, os.path.join(out_dir, "label.png"))
    return os.path.join(out_dir, "index.html")


def build_hub():
    items = []
    for t in TABLES:
        items.append(f"""    <li>
      <a class="cardlink" href="demos/{t['slug']}/">
        <div class="thumb"><img src="demos/{t['slug']}/label.png" alt="{t['name']} 标签预览" loading="lazy"></div>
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
<style>
{HUB_CSS}
</style>
</head>
<body>

<main class="wrap">
  <header class="hero">
    <div class="badge">示例预览</div>
    <h1>设备巡检二维码</h1>
    <p>每张巡检表在手机上的实际填写界面，以及对应打印张贴的二维码标签。点开任意一张查看完整效果。</p>
  </header>

  <ul class="grid">
{chr(10).join(items)}
  </ul>
</main>

<footer class="sitefoot">南路科技 NanluTech · 更新于 {UPDATED}</footer>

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
    build_hub()
    print("生成 index.html（总览）")


if __name__ == "__main__":
    main()
