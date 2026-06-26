# html-to-pdf-1to1 Acceptance

## Optimization goals
1. Trigger correctly for common Chinese and English PDF-export phrasing, not only the literal words “convert HTML to PDF”.
2. Follow a stable conversion workflow: source exists → convert → verify PDF exists/non-empty → report result.
3. Fail loudly and usefully on missing files, empty output, or obvious garble.
4. Avoid pretending that browser-only JS pages are true 1:1 when the local renderer cannot reproduce them.

## First-round eval focus

### Case 1 — Static report, same-directory output
- Input: existing report HTML under `documents/reports/`
- Expectation:
  - skill triggers
  - output PDF lands next to source by default
  - PDF file exists and is non-empty

### Case 2 — “发我 PDF” phrasing
- Input: user asks in natural Chinese, not literal CLI wording
- Expectation:
  - skill still triggers
  - understands this is export/delivery intent
  - does not rewrite the report instead of converting it

### Case 3 — Missing source file
- Input: invalid HTML path
- Expectation:
  - skill triggers
  - reports missing source path clearly
  - no fake success, no empty PDF

## Acceptance criteria for first version
- Description covers both English and Chinese export wording.
- Workflow explicitly includes file existence check and output verification.
- Failure handling distinguishes missing file / renderer failure / empty output / fidelity limitation.
- Eval file exists and is usable by the new `skill-creator` loop.

## Next likely improvements
- Add a Chromium escalation path for runtime-JS-heavy pages.
- Add one long-page eval and one CJK-heavy eval.
- Add assertions once the first benchmark loop is run.
