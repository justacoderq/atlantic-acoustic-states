#!/bin/sh
# Downloads the Krillion pixel art (krillion.io) the poster uses. Not committed: it is not ours.
# Needs curl and ImageMagick.
D="$(dirname "$0")/assets/krillion"; mkdir -p "$D"
for p in tiers/krillion.png tiers/krillion-gold.png tiers/schooler.png tiers/rare.png tiers/plankton.png tiers/deepcut.png tiers/deepcut-gold.png \
  gen/optimized/v1/bg-sky.webp gen/optimized/v1/bg-top.webp gen/optimized/v1/bg-mid.webp gen/optimized/v1/bg-trench.webp water-bg.webp; do
  f="$D/$(basename "$p")"
  curl -sfL "https://krillion.io/$p" -o "$f" || { echo "failed: $p" >&2; exit 1; }
  case "$f" in *.webp) magick "$f" "${f%.webp}.png" && rm "$f" ;; esac
done
