---
name: html-to-pdf-1to1
description: Convert an existing HTML artifact into a shareable PDF with layout fidelity kept as close as possible to the source. Use this skill whenever the user asks to export HTML as PDF, says “发我 PDF / 转成 PDF / 导出 PDF / 保存成可分享 PDF”, or cares about preserving visual style, spacing, tables, charts, or report layout rather than producing a plain text summary.
---

# HTML to PDF (1:1-ish)

Use this skill to turn an existing local HTML artifact into a PDF while keeping visual layout as close to the source HTML as the current local renderer allows.

## Use this skill when
- The user already has an HTML file and wants a PDF version.
- The user says things like “转成 PDF”, “发我 PDF”, “导出成 PDF”, “保存成可分享 PDF”, “把这个 HTML 出成 PDF”.
- The user cares about preserving layout, spacing, typography, tables, cards, charts, or overall report style.
- The HTML lives under `documents/reports/` or another local path and should be converted directly, not rewritten.

## Do not use this skill when
- The user wants a brand-new report written from scratch rather than a format conversion.
- The source is Markdown, text, or a web URL with no local HTML artifact yet.
- The page depends heavily on browser runtime JavaScript and the task really requires live Chromium rendering instead of the local WeasyPrint path.

## Inputs
- Source HTML path (required)
- Target PDF path (optional; default: same basename with `.pdf`)

## Default output rules
- Keep output in `documents/reports/` unless the user explicitly asks otherwise.
- Prefer writing the PDF next to the source HTML.
- Preserve the original HTML; do not overwrite it.

## Conversion workflow
1. Verify the source HTML exists and is a local file.
2. Resolve the output PDF path.
3. Run `scripts/html_to_pdf.sh <source.html> [target.pdf]`.
4. Verify the output PDF exists and is non-empty.
5. If `pdftotext` is available, rely on the script’s built-in CJK garble check.
6. If the user asked for delivery, send the PDF file after conversion.

## Quality bar
Treat conversion as successful only if all of the following are true:
- Source HTML exists.
- Output PDF file exists.
- Output PDF is non-empty.
- The conversion command exits successfully.
- No obvious CJK garble is detected by the built-in QA check when Chinese text is present.

## Failure handling
- If the source file does not exist, stop and report the missing path clearly.
- If conversion fails, return the actual renderer error instead of a vague “failed”.
- If the PDF is empty or garbled, treat that as failure, not a partial success.
- If the page uses browser-only JS or unsupported CSS and fidelity is clearly off, say that the current path is WeasyPrint-based and recommend a Chromium print path as the next escalation.

## Notes on fidelity
- This skill prefers a local renderer that actually exists on the machine.
- Current renderer order: `weasyprint` first if installed, otherwise Google Chrome headless.
- It is strongest on static HTML reports.
- It may not perfectly reproduce browser-only behaviors such as runtime JS charts, sticky UI, or advanced print-unsupported CSS.
- For those edge cases, escalate explicitly instead of pretending the result is 1:1.

## Files in this skill
- `scripts/html_to_pdf.sh` — main conversion script with UTF-8 validation, renderer detection, warning capture, non-empty output checks, and optional CJK garble QA when `pdftotext` exists.
- `assets/print_fidelity.css` — local print stylesheet for font consistency and page defaults.
- `references/acceptance.md` — test cases and acceptance criteria for future iteration.
- `evals/evals.json` — starter eval prompts for improving this skill with the new skill-creator loop.
