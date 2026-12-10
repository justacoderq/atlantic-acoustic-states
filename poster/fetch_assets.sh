#!/bin/sh
# Downloads the Krillion pixel art (krillion.io) the poster uses. Not committed: it is not ours.
# Needs curl and ImageMagick.
D="$(dirname "$0")/assets/krillion"; mkdir -p "$D"
for p in tiers/krillion-gold.png gen/optimized/v1/bg-sky.webp; do
  f="$D/$(basename "$p")"
  curl -sfL "https://krillion.io/$p" -o "$f" || { echo "failed: $p" >&2; exit 1; }
  case "$f" in *.webp) magick "$f" "${f%.webp}.png" && rm "$f" ;; esac
done
