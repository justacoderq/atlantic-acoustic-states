# Posters

## Krillion Wave
`designs/krillion_wave/`

![Krillion Wave](previews/krillion_wave.png)

## Krillion Deep Wave
`designs/krillion_wave_dark/`

![Krillion Deep Wave](previews/krillion_wave_dark.png)

## Krillion Night Wave
`designs/krillion_night_wave/`

![Krillion Night Wave](previews/krillion_night_wave.png)

## Krillion Dive White
`designs/krillion_dive_white/`

![Krillion Dive White](previews/krillion_dive_white.png)

## Krillion Dive
`designs/krillion_dive/`

![Krillion Dive](previews/krillion_dive.png)

## Working on a design (point your agent at this folder)

Edit `designs/<name>/build.py` (layout, text and styling), then run `sh designs/<name>/make.sh` and
look at `preview.png` in that folder.

- Needs python3 with numpy and pillow, chromium (or CHROME=...), ImageMagick, curl and poppler.
- The Krillion art downloads on the first build (fetch_assets.sh).
- plots.py redraws the charts (also needs pandas, matplotlib and REPO=path to this repo).
- poster.html and poster.pdf are generated. Do not hand-edit them.
- The report in ../reports/ is the source of truth for facts. Content fixes need to go into every design.
- To submit: send the chosen design's poster.pdf, renamed group#.pdf.
- Pull before you push.

## Rules we already decided (tell your agent to keep these)
- 36in x 24in, one page.
- Design changes only. Do not change the content or invent numbers.
- No "source unknown" wording.
- Dive White only: navy plus one ocean blue; pink only on the Listen box; gold only for the outlier.
- The gold shrimp goes with the outlier (the Wave designs also have one jumping in the header). No creatures scattered for decoration.
- No connector lines between sections.
- Keep it clean, so it does not look AI-generated.
- Keep the footer credit for the Krillion pixel art.

Known weak spot: the two heatmaps in section 03 look squashed.
