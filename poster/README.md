# Poster

![Krillion White Tide Blue](previews/krillion_white_tide_blue.png)

## Krillion White Tide Clear

Same as Blue, but section 03 has plainer wording, no caption and taller heatmaps. Its overrides are in
`themes/krillion_white_tide_clear.py`. Build with `sh poster/make.sh krillion_white_tide_clear`.

![Krillion White Tide Clear](previews/krillion_white_tide_clear.png)

## Krillion White Tide Roomy

Clear's look in three columns with a one-line title, so every figure is large. Sections 06 and 08 also have new
wording. Layout and text overrides are in `themes/krillion_white_tide_roomy.py`. Build with
`sh poster/make.sh krillion_white_tide_roomy`.

![Krillion White Tide Roomy](previews/krillion_white_tide_roomy.png)

## Krillion White Tide Final
`themes/krillion_white_tide_final.py`

![Krillion White Tide Final](previews/krillion_white_tide_final.png)

## Edit text

All words and numbers are in `content.py`. Changing text inside a chart (`CHART`) redraws the charts, which
needs matplotlib; commit the new `charts/` folder.

Colors are in `themes/krillion_white_tide_blue.py`, styling in `style.css`, positions in `build.py`,
header art in `sky.py`, charts in `plots.py`.

## Build

```sh
sh poster/make.sh krillion_white_tide_blue
```

Output: `poster/build/krillion_white_tide_blue/poster.pdf` and `preview.png`. To submit, rename the PDF to
group#.pdf. After a visible change, copy preview.png to `previews/krillion_white_tide_blue.png`.

- Needs python3 with numpy and pillow, chromium (or CHROME=...), ImageMagick, curl and poppler.
- The Krillion art downloads on the first build. Never commit it: this repo is public.
- After editing the drawing code in `plots.py`, delete `charts/` and rebuild.
- Chart numbers are in `assets/chart_data.npz`. If the analysis changes (needs pandas):
  `REPO=path/to/repo python3 poster/plots.py data`

## Design rules

- 36in x 24in, one page.
- Design changes do not change content. Never invent numbers; `../reports/` is the source of truth.
- No "source unknown" wording.
- Section 07 has no box. It sits on the dark water, with gold for the outlier.
- The only creatures are the two gold shrimp (outlier and header splash).
- No connector lines between sections.
- Keep it clean, so it does not look AI-generated.
- Keep the footer credit for the Krillion pixel art.

Known weak spot: the two heatmaps in section 03 look squashed.

## Credits

Prachi Aswani, Jacob Erard, Parker Suzuki (University of Utah, Data Mining).
Data and map: NOAA SanctSound and Stellwagen Bank National Marine Sanctuary.
Pixel art: the game [Krillion](https://krillion.io).
