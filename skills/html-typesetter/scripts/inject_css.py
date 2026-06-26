#!/usr/bin/env python3
"""Inject html-typesetter CSS into an existing HTML file.

This is a deterministic helper so the skill can be used in automated pipelines.
It does NOT try to redesign the HTML structure; it only:
- Ensures <meta charset> and <meta viewport>
- Inserts/replaces a <style id="html-typesetter"> block
- Adds body class "typeset" (keeps existing classes)

Usage:
  python3 skills/html-typesetter/scripts/inject_css.py \
    --in input.html --out output.html \
    --css skills/html-typesetter/assets/typesetter.css

If --out is omitted, it overwrites --in.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re

STYLE_ID = "html-typesetter"

META_CHARSET_RE = re.compile(r"<meta\s+charset=", re.I)
META_VIEWPORT_RE = re.compile(r"<meta\s+name=\"viewport\"", re.I)
HEAD_CLOSE_RE = re.compile(r"</head\s*>", re.I)
BODY_OPEN_RE = re.compile(r"<body(\s[^>]*)?>", re.I)
STYLE_BLOCK_RE = re.compile(r"<style\s+id=\"%s\"[^>]*>.*?</style>" % re.escape(STYLE_ID), re.I | re.S)


def ensure_meta(head: str) -> str:
    out = head
    if not META_CHARSET_RE.search(out):
        out = out.replace("<head>", "<head>\n<meta charset=\"utf-8\">", 1) if "<head>" in out.lower() else "<meta charset=\"utf-8\">\n" + out
    if not META_VIEWPORT_RE.search(out):
        out = out.replace("<head>", "<head>\n<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">", 1) if "<head>" in out.lower() else "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n" + out
    return out


def add_body_class(html_text: str) -> str:
    m = BODY_OPEN_RE.search(html_text)
    if not m:
        return html_text
    tag = m.group(0)
    attrs = m.group(1) or ""
    # find class=
    if re.search(r"\bclass=", attrs, re.I):
        # append typeset if not present
        def repl(mm):
            val = mm.group(2)
            if "typeset" in val.split():
                return mm.group(0)
            return f'{mm.group(1)}"{val} typeset"'
        new_attrs = re.sub(r"(class=)(\"|')([^\"']*)(\2)", lambda mm: f"class=\"{(mm.group(3) + ' typeset').strip()}\"", attrs, count=1, flags=re.I)
        new_tag = "<body" + new_attrs + ">"
        return html_text[: m.start()] + new_tag + html_text[m.end() :]
    else:
        new_tag = tag[:-1] + ' class="typeset">'
        return html_text[: m.start()] + new_tag + html_text[m.end() :]


def inject_style(html_text: str, css_text: str) -> str:
    style_block = f"<style id=\"{STYLE_ID}\">\n{css_text}\n</style>"
    if STYLE_BLOCK_RE.search(html_text):
        return STYLE_BLOCK_RE.sub(style_block, html_text)

    # insert before </head>
    if HEAD_CLOSE_RE.search(html_text):
        return HEAD_CLOSE_RE.sub(style_block + "\n</head>", html_text, count=1)

    # no head? prepend
    return style_block + "\n" + html_text


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", dest="out", default="")
    ap.add_argument("--css", dest="css", required=True)
    args = ap.parse_args()

    inp = Path(args.inp)
    outp = Path(args.out) if args.out else inp
    cssp = Path(args.css)

    html_text = inp.read_text(encoding="utf-8", errors="replace")
    css_text = cssp.read_text(encoding="utf-8", errors="replace")

    # ensure head meta
    # naive approach: inject into first <head> block if exists
    if "<head" in html_text.lower():
        # split at first </head>
        m = HEAD_CLOSE_RE.search(html_text)
        if m:
            head_block = html_text[: m.end()]
            rest = html_text[m.end() :]
            head_block = ensure_meta(head_block)
            html_text = head_block + rest

    html_text = inject_style(html_text, css_text)
    html_text = add_body_class(html_text)

    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(html_text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
