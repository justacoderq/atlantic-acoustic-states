#!/bin/sh
# Usage: sh poster/make.sh <design> | all      Output: poster/build/<design>/poster.pdf and preview.png
# Needs python3 (numpy, pillow), curl, ImageMagick, chromium (or CHROME=...), poppler.
cd "$(dirname "$0")" || exit 1
if [ "$1" = all ]; then
  for t in themes/*.py; do t=${t##*/}; sh make.sh "${t%.py}" || exit 1; done
  exit
fi
if [ ! -f "themes/$1.py" ]; then
  echo "usage: sh make.sh <design> | all. Designs:" >&2
  for t in themes/*.py; do t=${t##*/}; echo "  ${t%.py}" >&2; done
  exit 1
fi
[ -f assets/krillion/bg-sky.png ] || sh fetch_assets.sh || exit 1
out="build/$1"
echo "== $1"
python3 build.py "$1" &&
"${CHROME:-chromium}" --headless=new --disable-gpu --no-pdf-header-footer --print-to-pdf="$PWD/$out/poster.pdf" "$PWD/$out/poster.html" &&
pdftoppm -r 50 -png -singlefile "$out/poster.pdf" "$out/preview" && pdfinfo "$out/poster.pdf" | grep -E 'Pages|Page size'
