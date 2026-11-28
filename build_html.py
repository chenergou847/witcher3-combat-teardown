# -*- coding: utf-8 -*-
"""Build the standalone HTML edition of the Witcher 3 combat teardown.

Design: a contract dossier. Dark steel rail on the left, cool bone reading
surface on the right, oxidized-copper and brass accents. Charts are embedded
as base64 so the file works on its own.
"""
import base64
import html
import os
import re
import shutil

BASE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(BASE, "拆解_巫师3战斗系统.md")
OUT = os.path.join(BASE, "拆解_巫师3战斗系统.html")

lines = open(MD, encoding="utf-8").read().splitlines()

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
ORDERED_RE = re.compile(r"^\d+\.\s+(.*)$")
UNORDERED_RE = re.compile(r"^-\s+(.*)$")
NUMBERED_H2_RE = re.compile(r"^(\d+)\.\s*(.*)$")


def split_row(row: str):
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|"):
        row = row[:-1]
    return [c.strip() for c in row.split("|")]


def inline(text: str) -> str:
    codes = []

    def stash(m):
        codes.append(m.group(1))
        return "\x00%d\x00" % (len(codes) - 1)

    text = re.sub(r"`([^`]+)`", stash, text)
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    for i, code in enumerate(codes):
        text = text.replace(
            "\x00%d\x00" % i, "<code>%s</code>" % html.escape(code, quote=False)
        )
    return text


def is_block_start(line: str) -> bool:
    s = line.strip()
    return bool(
        HEADING_RE.match(s)
        or s.startswith("```")
        or s.startswith("![")
        or s.startswith("|")
        or ORDERED_RE.match(s)
        or UNORDERED_RE.match(s)
    )


def image_block(line: str) -> str:
    m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", line.strip())
    if not m:
        return inline(line)
    alt, src = m.group(1), m.group(2)
    path = os.path.join(BASE, src)
    if os.path.exists(path):
        with open(path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("ascii")
        src = "data:image/png;base64," + b64
    return (
        '<figure><img src="%s" alt="%s"><figcaption>%s</figcaption></figure>'
        % (src, html.escape(alt, quote=True), html.escape(alt))
    )


# ---------------------------------------------------------------- parse body
body = []
nav_items = []
heading_no = 0
i = 0
while i < len(lines):
    line = lines[i].rstrip()
    stripped = line.strip()

    if not stripped:
        i += 1
        continue

    if stripped.startswith("```"):
        lang = stripped[3:].strip()
        i += 1
        buf = []
        while i < len(lines) and not lines[i].strip().startswith("```"):
            buf.append(lines[i])
            i += 1
        i += 1
        body.append(
            '<pre class="code"><code%s>%s</code></pre>'
            % (
                ' class="language-%s"' % html.escape(lang, quote=True) if lang else "",
                html.escape("\n".join(buf)),
            )
        )
        continue

    m = HEADING_RE.match(stripped)
    if m:
        level = len(m.group(1))
        text = m.group(2).strip()
        heading_no += 1
        hid = "sec-%d" % heading_no
        if level == 2:
            num_m = NUMBERED_H2_RE.match(text)
            if num_m:
                num = num_m.group(1).zfill(2)
                label = num_m.group(2).strip()
            else:
                num = "00"
                label = text
            body.append(
                '<h2 id="%s"><span class="sec-num">%s</span>'
                '<span class="sec-title">%s</span></h2>'
                % (hid, num, inline(label))
            )
            nav_items.append((hid, num, label))
        else:
            body.append('<h%d id="%s">%s</h%d>' % (level, hid, inline(text), level))
        i += 1
        continue

    if stripped.startswith("!["):
        body.append(image_block(stripped))
        i += 1
        continue

    if stripped.startswith("|"):
        block = []
        while i < len(lines) and lines[i].strip().startswith("|"):
            block.append(lines[i].strip())
            i += 1
        if len(block) >= 2:
            header = split_row(block[0])
            sep = split_row(block[1])
            aligns = []
            for s in sep:
                if s.startswith(":") and s.endswith(":"):
                    aligns.append("center")
                elif s.endswith(":"):
                    aligns.append("right")
                elif s.startswith(":"):
                    aligns.append("left")
                else:
                    aligns.append("")
            max_cell = max(
                (len(re.sub(r"[`*]", "", c)) for row in block[2:] for c in split_row(row)),
                default=0,
            )
            if len(header) <= 3:
                mode = "flow"
            elif len(header) == 4 and max_cell <= 24:
                mode = "compact"
            else:
                mode = "wide"
            wide = mode == "wide"
            hint = '<div class="table-hint">左右滑动查看完整表格</div>' if wide else ""
            out = [
                hint,
                '<div class="table-wrap %s"><table class="%s">' % (mode, mode),
                "<thead><tr>",
            ]
            for j, cell in enumerate(header):
                al = aligns[j] if j < len(aligns) else ""
                style = ' style="text-align:%s"' % al if al else ""
                out.append("<th%s>%s</th>" % (style, inline(cell)))
            out.append("</tr></thead><tbody>")
            for row in block[2:]:
                cells = split_row(row)
                out.append("<tr>")
                for j in range(len(header)):
                    cell = cells[j] if j < len(cells) else ""
                    al = aligns[j] if j < len(aligns) else ""
                    style = ' style="text-align:%s"' % al if al else ""
                    label = re.sub(r"[`*]", "", header[j]).strip()
                    out.append(
                        '<td data-label="%s"%s>%s</td>'
                        % (html.escape(label, quote=True), style, inline(cell))
                    )
                out.append("</tr>")
            out.append("</tbody></table></div>")
            body.append("".join(out))
        continue

    if ORDERED_RE.match(stripped):
        items = []
        while i < len(lines) and ORDERED_RE.match(lines[i].strip()):
            items.append(ORDERED_RE.match(lines[i].strip()).group(1))
            i += 1
        body.append("<ol>%s</ol>" % "".join("<li>%s</li>" % inline(x) for x in items))
        continue

    if UNORDERED_RE.match(stripped):
        items = []
        while i < len(lines) and UNORDERED_RE.match(lines[i].strip()):
            items.append(UNORDERED_RE.match(lines[i].strip()).group(1))
            i += 1
        body.append("<ul>%s</ul>" % "".join("<li>%s</li>" % inline(x) for x in items))
        continue

    para = [stripped]
    i += 1
    while i < len(lines) and lines[i].strip() and not is_block_start(lines[i].strip()):
        para.append(lines[i].strip())
        i += 1
    body.append("<p>%s</p>" % inline(" ".join(para)))


# ---------------------------------------------------------------- split hero / report
split_at = next((k for k, el in enumerate(body) if el.startswith("<h2")), 0)
head_html = "\n".join(body[:split_at])
report_html = "\n".join(body[split_at:])

# Split the title into the book name and the subject so narrow screens can
# break after 《巫师3》 instead of in the middle of a word.
head_html = re.sub(
    r'(<h1[^>]*>)(《[^》]+》)([^<]+)(</h1>)',
    r'\1<span class="title-kicker">\2</span><span class="title-main">\3</span>\4',
    head_html,
)

svg = """<svg class="brand-mark" viewBox="0 0 40 40" aria-hidden="true">
  <circle cx="20" cy="20" r="14.5" fill="none" stroke="currentColor" stroke-width="1.3"/>
  <path d="M20 5.5v29" stroke="currentColor" stroke-width="1.3"/>
  <path d="M8.5 26.5 31.5 13.5" stroke="currentColor" stroke-width="1.3"/>
  <circle cx="20" cy="5.5" r="2" fill="currentColor"/>
  <circle cx="32.7" cy="26.2" r="2" fill="currentColor"/>
  <circle cx="7.3" cy="26.2" r="2" fill="currentColor"/>
  <circle cx="7.3" cy="13.8" r="2" fill="currentColor"/>
  <circle cx="32.7" cy="13.8" r="2" fill="currentColor"/>
</svg>"""

nav_html = []
for hid, num, label in nav_items:
    nav_html.append(
        '<a href="#%s"><span class="nav-num">%s</span>'
        '<span class="nav-label">%s</span></a>' % (hid, num, html.escape(label))
    )

CSS = r"""
:root{
  --bg:#e4e3dc;
  --surface:#eeede7;
  --ink:#121718;
  --muted:#5d6562;
  --line:#b9b8ae;
  --rail:#0e1618;
  --rail-ink:#d8d6cb;
  --rail-muted:#7f8b86;
  --verdigris:#3f7d70;
  --brass:#b08a3e;
  --blood:#7a2f2f;
  --sans:"Source Han Sans SC","Noto Sans CJK SC","Microsoft YaHei","PingFang SC",sans-serif;
  --display:"Bahnschrift SemiCondensed","Bahnschrift","Arial Narrow","Microsoft YaHei",sans-serif;
  --mono:"Cascadia Mono","Consolas","SFMono-Regular",monospace;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{
  margin:0;
  background:var(--bg);
  color:var(--ink);
  font-family:var(--sans);
  font-size:16.5px;
  line-height:1.85;
  text-rendering:optimizeLegibility;
}
::selection{background:rgba(63,125,112,.22)}
a{color:var(--verdigris);text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:3px}
a:hover{color:var(--blood)}
:focus-visible{outline:2px solid var(--brass);outline-offset:3px}
.skip{
  position:absolute;left:-9999px;top:0;z-index:300;
  background:var(--ink);color:var(--bg);padding:10px 14px;text-decoration:none;
}
.skip:focus{left:16px;top:16px}
.progress{
  position:fixed;top:0;left:0;height:2px;width:100%;
  background:var(--brass);transform:scaleX(0);transform-origin:left;
  z-index:200;pointer-events:none;
}
.layout{
  display:grid;
  grid-template-columns:268px minmax(0,1fr);
  max-width:1440px;
  margin:0 auto;
  min-height:100vh;
}
.mobile-bar{display:none}

/* ---------------------------------------------------------------- rail */
.rail{
  background:var(--rail);
  color:var(--rail-ink);
  position:sticky;
  top:0;
  height:100vh;
  padding:38px 24px 26px;
  display:flex;
  flex-direction:column;
  border-right:1px solid rgba(176,138,62,.22);
  animation:railIn .55s ease-out both;
}
@keyframes railIn{from{opacity:0;transform:translateX(-10px)}to{opacity:1;transform:none}}
.brand{
  display:flex;align-items:center;gap:12px;
  color:var(--rail-ink);text-decoration:none;
  margin-bottom:30px;
}
.brand:hover{color:#fff}
.brand-mark{width:34px;height:34px;color:var(--brass);flex:0 0 auto}
.brand-text{display:flex;flex-direction:column;gap:1px}
.brand-name{
  font-family:var(--display);font-size:16px;font-weight:700;
  letter-spacing:.04em;line-height:1.1;
}
.brand-sub{
  font-family:var(--mono);font-size:9.5px;letter-spacing:.06em;
  color:var(--rail-muted);line-height:1.3;
}
.rail-nav{
  display:flex;flex-direction:column;gap:1px;
  flex:1;overflow-y:auto;scrollbar-width:none;
}
.rail-nav::-webkit-scrollbar{display:none}
.rail-nav a{
  display:grid;grid-template-columns:2.2em minmax(0,1fr);gap:9px;
  align-items:baseline;padding:5px 0 5px 12px;
  border-left:2px solid transparent;
  color:var(--rail-muted);text-decoration:none;
  font-size:13px;line-height:1.45;
  transition:color .15s ease,border-color .15s ease;
}
.rail-nav a:hover{color:var(--rail-ink)}
.rail-nav a.active{color:var(--rail-ink);border-left-color:var(--brass)}
.rail-nav a.active .nav-num{color:var(--brass)}
.nav-num{
  font-family:var(--mono);font-size:10px;letter-spacing:.04em;
  color:var(--rail-muted);text-align:right;
}
.nav-label{overflow-wrap:anywhere}
.rail-foot{
  border-top:1px solid rgba(216,214,203,.13);
  padding-top:12px;margin-top:16px;
  font-family:var(--mono);font-size:9.5px;line-height:1.65;
  color:var(--rail-muted);
}
.rail-meta{display:grid;grid-template-columns:1fr 1fr;gap:2px 10px}
.rail-meta span{white-space:nowrap}
.to-top{
  display:inline-block;margin-top:13px;color:var(--rail-ink);
  text-decoration:none;border-bottom:1px solid rgba(216,214,203,.3);
  font-family:var(--sans);font-size:11px;letter-spacing:.02em;
}
.to-top:hover{color:var(--brass);border-bottom-color:var(--brass)}

/* ---------------------------------------------------------------- content */
.content{padding:62px 72px 120px;min-width:0}
.content-inner{max-width:820px;margin:0 auto}
.hero{position:relative;padding-bottom:0;border-bottom:0;margin-bottom:6px}
.hero::after{
  content:"";display:block;width:100%;height:2px;margin-top:40px;
  background:var(--brass);transform:scaleX(0);transform-origin:left;
  animation:ruleIn .55s .08s ease-out forwards;
}
@keyframes ruleIn{to{transform:scaleX(1)}}
.hero h1{
  font-family:var(--display);
  font-size:clamp(3rem,5.2vw,5rem);
  line-height:.96;
  letter-spacing:-.02em;
  font-weight:700;
  margin:0 0 28px;
  max-width:12em;
  animation:heroIn .7s .04s ease-out both;
}
@keyframes heroIn{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
.hero p:first-of-type{
  font-size:1.13rem;line-height:1.75;margin:0 0 22px;max-width:38em;
}
.hero p + p{
  font-family:var(--mono);font-size:10.5px;line-height:1.7;
  color:var(--muted);letter-spacing:.01em;
  margin:0;padding-top:14px;border-top:1px solid var(--line);
  max-width:62em;
}
.hero code{font-size:.94em;background:#d5d6ce}

.report h2{
  display:flex;align-items:baseline;gap:.55em;
  font-family:var(--display);
  font-size:clamp(1.8rem,2.8vw,2.45rem);
  line-height:1.12;font-weight:700;
  margin:70px 0 24px;padding-bottom:12px;
  border-bottom:2px solid var(--ink);
  scroll-margin-top:28px;
}
.sec-num{
  font-family:var(--mono);font-size:.42em;font-weight:400;
  letter-spacing:.06em;color:var(--brass);flex:0 0 auto;
}
.report h3{
  font-family:var(--sans);font-size:1.08rem;font-weight:700;
  line-height:1.5;margin:38px 0 12px;
  border-left:3px solid var(--verdigris);padding-left:12px;
  scroll-margin-top:28px;
}
.report p{margin:0 0 1em;text-align:justify;text-justify:inter-ideograph}
.report strong{font-weight:700;color:var(--ink)}
.report ul,.report ol{margin:.7em 0 1.1em;padding-left:1.5em}
.report li{margin:.32em 0}
.report li > p{margin:.2em 0}

code{
  font-family:var(--mono);font-size:.86em;
  background:#d5d6ce;color:#24302d;
  padding:.08em .28em;border-radius:0;
  word-break:break-word;
}
pre.code{
  background:var(--ink);color:#e6e4dc;
  padding:18px 20px;margin:24px 0 30px;
  border-left:3px solid var(--brass);
  overflow-x:auto;line-height:1.65;font-size:12.5px;
}
pre.code code{
  background:transparent;color:inherit;padding:0;
  font-size:1em;white-space:pre;word-break:normal;
}

.table-wrap{
  margin:24px 0 32px;
  border-top:2px solid var(--ink);
  border-bottom:1px solid var(--line);
  overflow-x:auto;
  scrollbar-width:thin;
  scrollbar-color:var(--line) transparent;
}
.table-wrap::-webkit-scrollbar{height:8px}
.table-wrap::-webkit-scrollbar-thumb{background:var(--line);border:2px solid var(--bg)}
.table-wrap::-webkit-scrollbar-track{background:transparent}
.table-wrap.compact{display:inline-block;width:auto;max-width:100%}
.table-hint{display:none}
table{
  width:100%;min-width:680px;border-collapse:collapse;
  font-size:13.5px;line-height:1.55;
  font-variant-numeric:tabular-nums;
}
table.compact{width:auto;min-width:0}
table.flow{width:100%;min-width:0}
table.flow td code{white-space:normal;word-break:break-word}
th,td{padding:9px 12px;border-bottom:1px solid var(--line);vertical-align:top}
th{
  background:var(--ink);color:#e6e4dc;
  font-weight:600;text-align:left;white-space:nowrap;
}
td:first-child{white-space:nowrap}
td code{white-space:nowrap}
tbody tr:nth-child(even) td{background:rgba(18,23,24,.035)}
tbody tr:hover td{background:rgba(63,125,112,.08)}
tbody tr:last-child td{border-bottom:none}

figure{margin:36px 0 44px}
figure img{display:block;width:100%;height:auto;background:transparent}
figcaption{
  max-width:62em;margin-top:10px;padding-top:8px;
  border-top:1px solid var(--line);
  font-size:11.5px;line-height:1.65;color:var(--muted);
}

@media (max-width:1100px) and (min-width:761px){
  .layout{grid-template-columns:220px minmax(0,1fr)}
  .rail{padding:32px 18px 22px}
  .brand{margin-bottom:34px}
  .brand-name{font-size:15px}
  .rail-nav a{grid-template-columns:2em minmax(0,1fr);gap:7px;padding-left:10px;font-size:12.5px}
  .rail-meta{grid-template-columns:1fr}
  .content{padding:48px 36px 100px}
  .content-inner{max-width:720px}
  .hero h1{font-size:clamp(2.8rem,5.6vw,4.2rem)}
}
@media (max-width:1100px){
  .table-wrap.wide{
    -webkit-mask-image:linear-gradient(to right,#000 0,#000 calc(100% - 26px),transparent 100%);
    mask-image:linear-gradient(to right,#000 0,#000 calc(100% - 26px),transparent 100%);
  }
  .table-hint{
    display:block;margin:18px 0 -8px;
    font-family:var(--mono);font-size:10px;letter-spacing:.04em;
    color:var(--muted);
  }
  table.wide{min-width:720px}
  table.wide th:first-child,
  table.wide td:first-child{
    position:sticky;left:0;z-index:2;background:var(--bg);
  }
  table.wide th:first-child{background:var(--ink);z-index:3}
  table.wide tbody tr:nth-child(even) td:first-child{background:#deddd5}
  table.wide tbody tr:hover td:first-child{background:#d7ddd7}
  table.wide td:first-child{box-shadow:8px 0 10px -8px rgba(18,23,24,.28)}
}
@media (max-width:600px){
  .table-hint{display:none}
  .table-wrap.wide{overflow:visible;border-bottom:0}
  table.wide{display:block;min-width:0;width:100%}
  table.wide thead{display:none}
  table.wide tbody{display:block}
  table.wide tr{display:block;padding:7px 0;border-bottom:1px solid var(--line)}
  table.wide tr:nth-child(even) td{background:transparent}
  table.wide tr:hover td{background:transparent}
  table.wide td{
    display:grid;grid-template-columns:6.6em minmax(0,1fr);gap:10px;
    padding:5px 0;border:0;white-space:normal;box-shadow:none;
    position:static;
  }
  table.wide td::before{
    content:attr(data-label);color:var(--muted);
    font-size:11px;line-height:1.7;letter-spacing:.02em;
  }
  table.wide td:first-child{white-space:normal}
  table.wide td code{white-space:normal;word-break:break-word}
}
@media (max-width:760px){
  .mobile-bar{
    display:flex;position:sticky;top:0;z-index:80;
    align-items:center;justify-content:space-between;
    padding:11px 18px;
    background:var(--rail);color:var(--rail-ink);
    border-bottom:1px solid rgba(176,138,62,.25);
  }
  .mobile-bar .brand{margin:0;gap:9px;color:var(--rail-ink)}
  .mobile-bar .brand-mark{width:28px;height:28px}
  .mobile-bar .brand-sub{display:none}
  .mobile-bar .brand-name{font-size:14px}
  .mobile-toc{position:relative}
  .mobile-toc summary{
    list-style:none;cursor:pointer;user-select:none;
    font-family:var(--mono);font-size:11px;letter-spacing:.06em;
    color:var(--rail-ink);border:1px solid rgba(176,138,62,.55);
    padding:7px 10px;
  }
  .mobile-toc summary::-webkit-details-marker{display:none}
  .mobile-toc[open] summary{background:rgba(176,138,62,.16)}
  .mobile-nav{
    position:absolute;right:0;top:calc(100% + 8px);
    min-width:236px;max-height:70vh;overflow:auto;
    display:grid;gap:2px;padding:8px;
    background:var(--rail);border:1px solid rgba(176,138,62,.35);
    box-shadow:0 18px 40px rgba(0,0,0,.32);
  }
  .mobile-nav a{
    display:grid;grid-template-columns:2.2em minmax(0,1fr);gap:8px;
    align-items:baseline;padding:7px 8px;
    color:var(--rail-muted);text-decoration:none;font-size:13px;line-height:1.4;
  }
  .mobile-nav a:hover,.mobile-nav a.active{color:var(--rail-ink)}
  .mobile-nav a.active .nav-num{color:var(--brass)}
  .rail{display:none}
  .layout{display:block}
  .content{padding:34px 20px 72px}
  .content-inner{max-width:none}
  .hero h1{font-size:clamp(2.6rem,8vw,3.4rem)}
  .report h2{scroll-margin-top:76px}
  .report h3{scroll-margin-top:76px}
}
@media (max-width:420px){
  body{font-size:15px}
  .content{padding:26px 16px 60px}
  .hero h1{font-size:2.3rem}
  .hero h1 .title-kicker{display:block;margin-bottom:.02em}
  .hero p:first-of-type{font-size:1rem}
  .report h2{font-size:1.65rem;margin-top:48px}
  .table-wrap.compact{display:block;width:100%}
  table.compact{width:100%}
  table{font-size:11.5px}
  th,td{padding:7px 7px}
  pre.code{font-size:11px;padding:14px}
}
@media (prefers-reduced-motion:reduce){
  html{scroll-behavior:auto}
  .rail,.hero h1,.hero::after{animation:none}
  .hero::after{transform:none}
}
@media print{
  body{background:#fff;color:#000;font-size:11pt}
  .rail,.mobile-bar,.progress,.skip,.table-hint{display:none}
  .layout{display:block;max-width:none}
  .content{padding:0}
  .content-inner{max-width:none}
  .hero::after{display:block;transform:none;background:#000}
  .report h2,.report h3{break-after:avoid}
  figure,.table-wrap{break-inside:avoid}
  table.wide{min-width:0;width:100%}
  table.wide th:first-child,table.wide td:first-child{position:static;box-shadow:none}
  table.wide td code{white-space:normal}
  a{color:inherit;text-decoration:none}
}
"""

JS = r"""
(() => {
  const links = Array.from(document.querySelectorAll('.rail-nav a, .mobile-nav a'));
  const sections = Array.from(new Set(
    links.map(a => document.querySelector(a.getAttribute('href'))).filter(Boolean)
  ));
  const setActive = id => {
    links.forEach(a => {
      const on = a.getAttribute('href') === '#' + id;
      a.classList.toggle('active', on);
      if (on) a.setAttribute('aria-current', 'location');
      else a.removeAttribute('aria-current');
    });
  };
  if ('IntersectionObserver' in window && sections.length) {
    const io = new IntersectionObserver(entries => {
      entries.forEach(e => { if (e.isIntersecting) setActive(e.target.id); });
    }, { rootMargin: '-18% 0px -72% 0px', threshold: 0 });
    sections.forEach(s => io.observe(s));
  }
  document.querySelectorAll('.mobile-toc a').forEach(a => {
    a.addEventListener('click', () => a.closest('details').removeAttribute('open'));
  });
  const bar = document.querySelector('.progress');
  const onScroll = () => {
    const el = document.documentElement;
    const max = el.scrollHeight - el.clientHeight;
    bar.style.transform = 'scaleX(' + (max > 0 ? el.scrollTop / max : 0) + ')';
  };
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll);
  onScroll();
})();
"""

doc = (
    '<!doctype html>\n'
    '<html lang="zh-CN">\n'
    '<head>\n'
    '<meta charset="utf-8">\n'
    '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
    '<title>《巫师3》战斗系统拆解</title>\n'
    '<style>' + CSS + '</style>\n'
    '</head>\n'
    '<body id="top">\n'
    '<a class="skip" href="#main">跳到正文</a>\n'
    '<div class="progress" aria-hidden="true"></div>\n'
    '<div class="mobile-bar">\n'
    '<a class="brand" href="#top" aria-label="回到顶部">'
    + svg +
    '<span class="brand-text"><span class="brand-name">Witcher 3</span>'
    '<span class="brand-sub">Combat teardown</span></span></a>\n'
    '<details class="mobile-toc">\n'
    '<summary>章节</summary>\n'
    '<nav class="mobile-nav" aria-label="章节">\n'
    + "\n".join(nav_html) +
    '\n</nav>\n'
    '</details>\n'
    '</div>\n'
    '<div class="layout">\n'
    '<aside class="rail">\n'
    '<a class="brand" href="#top" aria-label="回到顶部">'
    + svg +
    '<span class="brand-text"><span class="brand-name">Witcher 3</span>'
    '<span class="brand-sub">Combat teardown</span></span></a>\n'
    '<nav class="rail-nav" aria-label="章节">\n'
    + "\n".join(nav_html) +
    '\n</nav>\n'
    '<div class="rail-foot">\n'
    '<div class="rail-meta"><span>版本 5.0.0.1090142</span><span>脚本 1,524</span>'
    '<span>配置 220</span><span>图表 5</span></div>\n'
    '<a class="to-top" href="#top">回到顶部</a>\n'
    '</div>\n'
    '</aside>\n'
    '<main class="content" id="main">\n'
    '<div class="content-inner">\n'
    '<header class="hero">\n' + head_html + '\n</header>\n'
    '<div class="report">\n' + report_html + '\n</div>\n'
    '</div>\n'
    '</main>\n'
    '</div>\n'
    '<script>' + JS + '</script>\n'
    '</body>\n'
    '</html>\n'
)

open(OUT, "w", encoding="utf-8").write(doc)
shutil.copyfile(OUT, os.path.join(BASE, "index.html"))
print("wrote", OUT, len(doc), "chars")
