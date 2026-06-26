#!/usr/bin/env python3
"""Typeset a Daily Reflection HTML into the html-typesetter house style.

Designed for inputs that look like:
- <div class="wrap"> ... <section class="card"> ...</section> ...
- Each card begins with <p class="k">SECTION TITLE</p>

It will:
- Extract date/title + the “今天一句话” as header summary
- Remove the original <style> block (to avoid style conflicts)
- Rebuild HTML using the typesetter CSS + a few small helpers for k/v/ul

Usage:
  python3 skills/html-typesetter/scripts/typeset_daily_reflection.py \
    --in  /path/to/input.html \
    --out /path/to/output.html

If --out omitted, writes next to input with _typeset.html suffix.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path


SECTION_RE = re.compile(r"<section\s+class=\"card\"\s*>(.*?)</section>", re.I | re.S)
K_RE = re.compile(r"<p\s+class=\"k\"\s*>(.*?)</p>", re.I | re.S)
DATE_RE = re.compile(r"<div\s+class=\"date\"\s*>(.*?)</div>", re.I | re.S)
H1_RE = re.compile(r"<h1>(.*?)</h1>", re.I | re.S)
TITLE_RE = re.compile(r"<title>(.*?)</title>", re.I | re.S)
STYLE_RE = re.compile(r"<style.*?>.*?</style>", re.I | re.S)
BODY_RE = re.compile(r"<body.*?>.*?</body>", re.I | re.S)


def _strip_tags(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def load_css(css_path: Path) -> str:
    css = css_path.read_text(encoding="utf-8", errors="replace")
    # add a few helpers for the legacy k/v markup + v2 layout primitives
    css += "\n\n/* daily-reflection helpers (v2) */\n"
    css += "body.typeset .k{font-size:13px;color:var(--sub);margin:0 0 8px;font-weight:800}\n"
    css += "body.typeset .v{margin:0;font-size:15px;line-height:1.7}\n"
    css += "body.typeset ul{margin:6px 0 0 18px;padding:0}\n"
    css += "body.typeset li{margin:6px 0;line-height:1.65}\n"
    css += "body.typeset .hl{color:var(--accent);font-weight:800}\n"
    css += "body.typeset .meta-row{margin-top:10px;display:flex;flex-wrap:wrap;gap:8px;justify-content:center}\n"
    css += "body.typeset .meta-pill{display:inline-block;padding:2px 10px;border-radius:999px;border:1px solid rgba(255,255,255,.35);font-size:12px;opacity:.95}\n"

    # timeline
    css += "body.typeset .timeline{margin-top:10px}\n"
    css += "body.typeset .titem{display:grid;grid-template-columns:14px 1fr;gap:10px;align-items:start;margin:12px 0}\n"
    css += "body.typeset .tdot{width:10px;height:10px;border-radius:999px;background:var(--accent);margin-top:6px;box-shadow:0 0 0 4px rgba(79,70,229,.12)}\n"
    css += "body.typeset .tcontent{color:var(--ink);line-height:1.7}\n"
    css += "body.typeset .tcontent b{font-weight:800}\n"

    # kv
    css += "body.typeset .kv{display:grid;gap:10px}\n"
    css += "body.typeset .kv-row{display:grid;grid-template-columns:92px 1fr;gap:10px;align-items:start}\n"
    css += "body.typeset .kv-k{color:var(--sub);font-weight:800}\n"
    css += "body.typeset .kv-v{color:var(--ink)}\n"

    # details
    css += "body.typeset details.card{padding:0}\n"
    css += "body.typeset details.card > summary{list-style:none;cursor:pointer;padding:16px 18px}\n"
    css += "body.typeset details.card > summary::-webkit-details-marker{display:none}\n"
    css += "body.typeset details.card .details-body{padding:0 18px 16px}\n"

    css += "body.typeset .foot{margin-top:10px;color:var(--sub);font-size:12px}\n"
    return css


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", dest="out", default="")
    ap.add_argument("--css", dest="css", default="")
    args = ap.parse_args()

    inp = Path(args.inp)
    out = Path(args.out) if args.out else inp.with_name(inp.stem + "_typeset.html")
    css_path = Path(args.css) if args.css else Path(__file__).resolve().parents[1] / "assets" / "typesetter.css"

    raw = inp.read_text(encoding="utf-8", errors="replace")

    title = _strip_tags(TITLE_RE.search(raw).group(1)) if TITLE_RE.search(raw) else "当日复盘"
    page_h1 = _strip_tags(H1_RE.search(raw).group(1)) if H1_RE.search(raw) else "当日复盘"
    date_line = _strip_tags(DATE_RE.search(raw).group(1)) if DATE_RE.search(raw) else ""

    sections_html = SECTION_RE.findall(raw)
    sections: list[tuple[str, str]] = []
    for sec in sections_html:
        km = K_RE.search(sec)
        k = _strip_tags(km.group(1)) if km else ""
        body = K_RE.sub("", sec, count=1) if km else sec
        sections.append((k, body.strip()))

    # Find “今天一句话” content for header summary
    summary = ""
    for k, body in sections:
        if "今天一句话" in k:
            summary = _strip_tags(body)
            break
    if not summary:
        summary = "今天复盘已生成。"

    # Meta: char count (rough) + cards
    rough_chars = len(_strip_tags(raw))
    meta_pills = [
        f"字数≈{max(0, rough_chars // 2)}字",
        f"卡片={len(sections)}",
        "中文优先",
        "深浅色自适应",
    ]

    # --- transforms ---
    def _li_items(html_ul: str) -> list[str]:
        return re.findall(r"<li>(.*?)</li>", html_ul, flags=re.I | re.S)

    def transform_timeline(body: str) -> str:
        lis = _li_items(body)
        if not lis:
            return body
        items = "\n".join(
            f"<div class='titem'><div class='tdot'></div><div class='tcontent'>{li.strip()}</div></div>" for li in lis
        )
        return f"<div class='timeline'>{items}</div>"

    def transform_tomorrow_kv(body: str) -> str:
        txt = body
        def grab(label: str) -> str:
            m = re.search(rf"<b>{re.escape(label)}：</b>(.*?)(<br\s*/?>|$)", txt, flags=re.I | re.S)
            return (m.group(1).strip() if m else "")

        action = grab("动作")
        done = grab("完成标准")
        ddl = grab("截止时间")
        if not (action or done or ddl):
            return body
        return (
            "<div class='kv'>"
            + (f"<div class='kv-row'><div class='kv-k'>动作</div><div class='kv-v'>{action}</div></div>" if action else "")
            + (f"<div class='kv-row'><div class='kv-k'>完成标准</div><div class='kv-v'>{done}</div></div>" if done else "")
            + (f"<div class='kv-row'><div class='kv-k'>截止时间</div><div class='kv-v'>{ddl}</div></div>" if ddl else "")
            + "</div>"
        )

    def card(k: str, body: str) -> str:
        # content-specific upgrades
        upgraded = body
        if "关键事件时间线" in k:
            upgraded = transform_timeline(body)
        if "明天一件事" in k:
            upgraded = transform_tomorrow_kv(body)

        # fold less-critical sections by default
        fold = ("今日链接" in k) or ("Claude/Cloud" in k)
        if fold:
            return f"<details class='card'><summary class='k'>{k}</summary><div class='details-body'>{upgraded}</div></details>"
        return f"<section class='card'><div class='k'>{k}</div>{upgraded}</section>"

    # Group into 4 blocks (keeps it readable)
    blocks = [
        ("📌 复盘要点", [0, 1, 2]),
        ("🧾 材料与委托", [3, 4]),
        ("🧠 状态与复盘", [5, 6]),
        ("🎯 明天一件事", [7]),
    ]

    body_parts: list[str] = []
    for bt, idxs in blocks:
        body_parts.append(f"<div class='section-title'>{bt}</div>")
        for i in idxs:
            if i < len(sections):
                k, b = sections[i]
                body_parts.append(card(k, b))

    css = load_css(css_path)

    meta_row = "<div class='meta-row'>" + "".join(f"<span class='meta-pill'>{m}</span>" for m in meta_pills) + "</div>"

    html_out = f"""<!doctype html>
<html lang='zh-CN'>
<head>
  <meta charset='utf-8'/>
  <meta name='viewport' content='width=device-width,initial-scale=1'/>
  <title>{title}</title>
  <style id='html-typesetter'>\n{css}\n</style>
</head>
<body class='typeset'>
  <div class='header'>
    <div class='date-badge'>{date_line or ''}</div>
    <h1>{page_h1}</h1>
    <p class='summary'>{summary}</p>
    {meta_row}
  </div>

  <div class='container'>
    {''.join(body_parts)}
    <div class='footer'>Generated by html-typesetter · 中文为主 · 不编造，缺失项标“未获取到”</div>
  </div>
</body>
</html>
"""

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_out, encoding="utf-8")
    print(str(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
