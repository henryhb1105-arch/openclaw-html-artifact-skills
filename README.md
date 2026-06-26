# OpenClaw HTML Artifact Skills

Two small OpenClaw skills for polishing and exporting agent-generated HTML artifacts.

## Skills

### `html-typesetter`

Turns plain or rough HTML/Markdown reports into mobile-first, light/dark adaptive, card-based HTML pages.

Useful when an agent has already produced the content, but the report needs better hierarchy, spacing, typography, and scanability before sharing.

### `html-to-pdf-1to1`

Converts an existing local HTML file into a PDF while preserving layout as closely as the local renderer allows.

It prefers `weasyprint` when available and falls back to Google Chrome headless on macOS. It also performs basic output checks and optional CJK garble detection when `pdftotext` is installed.

## Install

Copy the desired skill folder into your OpenClaw workspace skills directory:

```bash
cp -R skills/html-typesetter ~/.openclaw/workspace/skills/
cp -R skills/html-to-pdf-1to1 ~/.openclaw/workspace/skills/
```

Adjust the destination if your OpenClaw skills live somewhere else.

## Requirements

- Python 3 for the `html-typesetter` helper scripts.
- `weasyprint` or Google Chrome for `html-to-pdf-1to1`.
- Optional: `pdftotext` from Poppler for stronger PDF text QA.

If Chrome headless crashes in your local automation environment, install WeasyPrint and rerun the same command:

```bash
python3 -m pip install weasyprint
```

## Examples

Typeset Markdown into HTML:

```bash
python3 skills/html-typesetter/scripts/typeset_markdown.py \
  --in README.md \
  --out /tmp/typeset-readme.html \
  --title "Typeset README" \
  --badge "demo"
```

Convert HTML to PDF:

```bash
skills/html-to-pdf-1to1/scripts/html_to_pdf.sh \
  examples/reports/static_report.html \
  /tmp/static_report.pdf
```

## Privacy

This public version is sanitized: local absolute paths, personal names, and private workflow assumptions have been removed. The skills are intended to be portable starting points rather than a dump of a private OpenClaw workspace.

## License

MIT
