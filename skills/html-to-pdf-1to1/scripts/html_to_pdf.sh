#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <source.html> [target.pdf]" >&2
  exit 1
fi

SRC="$1"
if [[ ! -f "$SRC" ]]; then
  echo "Source HTML not found: $SRC" >&2
  exit 2
fi

if [[ $# -ge 2 ]]; then
  OUT="$2"
else
  OUT="${SRC%.*}.pdf"
fi

mkdir -p "$(dirname "$OUT")"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
CSS="$SKILL_DIR/assets/print_fidelity.css"
if [[ ! -f "$CSS" ]]; then
  echo "Missing fidelity stylesheet: $CSS" >&2
  exit 4
fi

CHROME_BIN="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# 1) Basic input sanity (must be valid UTF-8)
python3 - <<'PY' "$SRC"
from pathlib import Path
import sys
p=Path(sys.argv[1])
try:
    p.read_text(encoding='utf-8')
except Exception as e:
    print(f"Input HTML is not valid UTF-8: {e}", file=sys.stderr)
    raise SystemExit(5)
PY

# 2) Convert using the best local renderer available
WARN_LOG="$(mktemp -t html2pdf_warn.XXXXXX.log)"
if command -v weasyprint >/dev/null 2>&1; then
  if ! weasyprint "$SRC" "$OUT" -s "$CSS" 2>"$WARN_LOG"; then
    cat "$WARN_LOG" >&2
    rm -f "$WARN_LOG"
    exit 6
  fi
elif [[ -x "$CHROME_BIN" ]]; then
  CHROME_PROFILE="$(mktemp -d -t html2pdf_chrome.XXXXXX)"
  chrome_print() {
    local headless_flag="$1"
    "$CHROME_BIN" \
      "$headless_flag" \
      --disable-gpu \
      --disable-dev-shm-usage \
      --no-first-run \
      --no-default-browser-check \
      --user-data-dir="$CHROME_PROFILE" \
      --allow-file-access-from-files \
      --print-to-pdf="$OUT" \
      "file://$SRC" >"$WARN_LOG" 2>&1
  }
  if ! chrome_print --headless=new; then
    : >"$WARN_LOG"
    if ! chrome_print --headless; then
      cat "$WARN_LOG" >&2
      rm -rf "$CHROME_PROFILE"
      rm -f "$WARN_LOG"
      exit 6
    fi
  fi
  rm -rf "$CHROME_PROFILE"
  echo "Renderer: chrome-headless" >&2
else
  echo "No supported HTML->PDF renderer found. Tried: weasyprint, Google Chrome headless." >&2
  rm -f "$WARN_LOG"
  exit 8
fi

# 3) PDF basic checks
if [[ ! -s "$OUT" ]]; then
  echo "PDF conversion failed (empty output): $OUT" >&2
  rm -f "$WARN_LOG"
  exit 3
fi

# 4) Garble QA: run only when pdftotext is available
if command -v pdftotext >/dev/null 2>&1; then
  python3 - <<'PY' "$SRC" "$OUT"
from pathlib import Path
import re, subprocess, sys
src = Path(sys.argv[1]).read_text(encoding='utf-8', errors='ignore')
src_cjk = len(re.findall(r'[\u4e00-\u9fff]', src))
text = subprocess.check_output(['pdftotext', sys.argv[2], '-'], text=True, errors='ignore')
pdf_cjk = len(re.findall(r'[\u4e00-\u9fff]', text))
if src_cjk >= 40 and pdf_cjk < max(15, int(src_cjk * 0.25)):
    print(f'Potential garble detected: source CJK={src_cjk}, pdf CJK={pdf_cjk}', file=sys.stderr)
    raise SystemExit(7)
print(f'QA OK: source CJK={src_cjk}, pdf CJK={pdf_cjk}')
PY
else
  echo "QA skipped: pdftotext not found" >&2
fi

# 5) Print renderer warnings if any (non-fatal)
if [[ -s "$WARN_LOG" ]]; then
  echo "Renderer warnings:" >&2
  cat "$WARN_LOG" >&2
fi
rm -f "$WARN_LOG"

echo "OK: $OUT"
