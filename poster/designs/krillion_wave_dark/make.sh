#!/bin/sh
# Rebuild poster.pdf and preview.png. Needs python3 (numpy, pillow), curl, ImageMagick, chromium (or CHROME=...), poppler.
cd "$(dirname "$0")" || exit 1
[ -f ../../assets/krillion/bg-sky.png ] || sh ../../fetch_assets.sh || exit 1
[ -f sky.png ] || python3 sky.py || exit 1
python3 build.py &&
"${CHROME:-chromium}" --headless=new --disable-gpu --no-pdf-header-footer --print-to-pdf=poster.pdf poster.html &&
pdftoppm -r 50 -png -singlefile poster.pdf preview && pdfinfo poster.pdf | grep -E 'Pages|Page size'
