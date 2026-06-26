#!/usr/bin/env python3
"""Convert Markdown to a nice HTML report using html-typesetter CSS (zero deps).

This is a pragmatic renderer for our own ops/skill docs. It supports:
- YAML frontmatter stripping
- Headings (#..######)
- Fenced code blocks (```)
- Unordered lists (- / *)
- Ordered lists (1. / 1))
- Blockquotes (>)
- Paragraphs
- Inline code (`code`)
- Bold (**bold**)

Usage:
  python3 skills/html-typesetter/scripts/typeset_markdown.py \
    --in skills/html-typesetter/SKILL.md \
    --out documents/reports/html_typesetter_skill_original_typeset.html \
    --title "html排版大师｜原文" \
    --badge "html-typesetter" \
    --summary "把任意HTML排版打磨到成品级（中文优先）"
"""

from __future__ import annotations

import argparse
import html
import re
from pathlib import Path


FM_RE = re.compile(r"^---\s*$", re.M)


def strip_frontmatter(md: str) -> str:
    # If file starts with '---', remove the first frontmatter block.
    lines = md.splitlines()
    if not lines or lines[0].strip() != "---":
        return md
    # find second ---
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "\n".join(lines[i + 1 :]).lstrip("\n")
    return md


def inline_format(s: str) -> str:
    # Escape first
    s = html.escape(s)
    # bold **x**
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    # inline code `x`
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


def md_to_blocks(md: str) -> list[tuple[str, str]]:
    """Return list of (kind, html) blocks."""
    md = strip_frontmatter(md)
    lines = md.splitlines()

    blocks: list[tuple[str, str]] = []
    i = 0
    in_code = False
    code_lang = ""
    code_buf: list[str] = []

    def flush_para(buf: list[str]):
        if not buf:
            return
        text = " ".join(x.strip() for x in buf).strip()
        if text:
            blocks.append(("p", f"<p>{inline_format(text)}</p>"))
        buf.clear()

    para_buf: list[str] = []

    while i < len(lines):
        line = lines[i]

        # code fences
        if line.strip().startswith("```"):
            if not in_code:
                flush_para(para_buf)
                in_code = True
                code_lang = line.strip()[3:].strip()
                code_buf = []
            else:
                in_code = False
                code_html = html.escape("\n".join(code_buf))
                lang_attr = f" data-lang=\"{html.escape(code_lang)}\"" if code_lang else ""
                blocks.append(("code", f"<pre><code{lang_attr}>{code_html}</code></pre>"))
                code_lang = ""
                code_buf = []
            i += 1
            continue

        if in_code:
            code_buf.append(line)
            i += 1
            continue

        # blank line flush paragraph
        if not line.strip():
            flush_para(para_buf)
            i += 1
            continue

        # headings
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            flush_para(para_buf)
            level = len(m.group(1))
            text = inline_format(m.group(2).strip())
            blocks.append(("h", f"<h{level}>{text}</h{level}>"))
            i += 1
            continue

        # blockquote (single-paragraph)
        if line.lstrip().startswith(">"):
            flush_para(para_buf)
            q_lines = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                q_lines.append(lines[i].lstrip()[1:].lstrip())
                i += 1
            q = inline_format(" ".join(q_lines).strip())
            blocks.append(("quote", f"<blockquote>{q}</blockquote>"))
            continue

        # unordered list
        if re.match(r"^\s*[-*]\s+", line):
            flush_para(para_buf)
            items = []
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                items.append(re.sub(r"^\s*[-*]\s+", "", lines[i]).strip())
                i += 1
            lis = "".join(f"<li>{inline_format(x)}</li>" for x in items)
            blocks.append(("ul", f"<ul>{lis}</ul>"))
            continue

        # ordered list
        if re.match(r"^\s*\d+[\.)]\s+", line):
            flush_para(para_buf)
            items = []
            while i < len(lines) and re.match(r"^\s*\d+[\.)]\s+", lines[i]):
                items.append(re.sub(r"^\s*\d+[\.)]\s+", "", lines[i]).strip())
                i += 1
            lis = "".join(f"<li>{inline_format(x)}</li>" for x in items)
            blocks.append(("ol", f"<ol>{lis}</ol>"))
            continue

        # default: paragraph line
        para_buf.append(line)
        i += 1

    flush_para(para_buf)
    return blocks


def load_css(css_path: Path) -> str:
    css = css_path.read_text(encoding="utf-8", errors="replace")
    css += "\n\n/* markdown report helpers */\n"
    css += "body.typeset h1{margin:18px 0 10px;font-size:20px}\n"
    css += "body.typeset h2{margin:18px 0 10px;font-size:17px;color:var(--accent)}\n"
    css += "body.typeset h3{margin:14px 0 8px;font-size:15px}\n"
    css += "body.typeset p{margin:10px 0}\n"
    css += "body.typeset ul, body.typeset ol{margin:8px 0 8px 18px}\n"
    css += "body.typeset li{margin:6px 0}\n"
    css += "body.typeset blockquote{margin:12px 0;padding:10px 12px;border-left:3px solid var(--accent);background:rgba(79,70,229,.08);border-radius:10px;color:var(--sub)}\n"
    css += "body.typeset pre{margin:12px 0;padding:12px 14px;border:1px solid var(--border);border-radius:12px;overflow:auto;background:rgba(0,0,0,.02)}\n"
    css += "@media (prefers-color-scheme: dark){body.typeset pre{background:rgba(255,255,255,.04)}}\n"
    css += "body.typeset code{font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace;font-size:.92em}\n"
    css += "body.typeset .doc{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:14px 16px}\n"
    return css


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", dest="out", required=True)
    ap.add_argument("--css", dest="css", default="")
    ap.add_argument("--title", dest="title", default="文档")
    ap.add_argument("--badge", dest="badge", default="")
    ap.add_argument("--summary", dest="summary", default="")
    args = ap.parse_args()

    inp = Path(args.inp)
    out = Path(args.out)
    css_path = Path(args.css) if args.css else Path(__file__).resolve().parents[1] / "assets" / "typesetter.css"
    css = load_css(css_path)

    md = inp.read_text(encoding="utf-8", errors="replace")
    blocks = md_to_blocks(md)
    body = "\n".join(b for _, b in blocks)

    badge = args.badge.strip()
    badge_html = f"<div class='date-badge'>{html.escape(badge)}</div>" if badge else ""
    summary = args.summary.strip()
    summary_html = f"<p class='summary'>{html.escape(summary)}</p>" if summary else ""

    html_out = f"""<!doctype html>
<html lang='zh-CN'>
<head>
  <meta charset='utf-8'/>
  <meta name='viewport' content='width=device-width,initial-scale=1'/>
  <title>{html.escape(args.title)}</title>
  <style id='html-typesetter'>\n{css}\n</style>
</head>
<body class='typeset'>
  <div class='header'>
    {badge_html}
    <h1>{html.escape(args.title)}</h1>
    {summary_html}
  </div>
  <div class='container'>
    <div class='doc'>
      {body}
    </div>
    <div class='footer'>Generated by html-typesetter · 中文优先</div>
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
