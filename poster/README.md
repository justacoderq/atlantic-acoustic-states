# Posters

## Krillion Deep Tide
`themes/krillion_deep_tide.py`

![Krillion Deep Tide](previews/krillion_deep_tide.png)

## Krillion White Tide
`themes/krillion_white_tide.py`

![Krillion White Tide](previews/krillion_white_tide.png)

## Krillion Deep Tide Dive
`themes/krillion_deep_tide_dive.py`

![Krillion Deep Tide Dive](previews/krillion_deep_tide_dive.png)

## Krillion White Tide Dive
`themes/krillion_white_tide_dive.py`

![Krillion White Tide Dive](previews/krillion_white_tide_dive.png)

## Working on a design (point your agent at this folder)

```sh
sh poster/make.sh krillion_deep_tide   # one design
sh poster/make.sh all             # every design
```

Output goes to `build/<name>/poster.pdf` and `preview.png` (gitignored).

| To change | Edit |
|---|---|
| Words and numbers (every design) | `content.py` |
| One design's colors, header art, small CSS tweaks | `themes/<name>.py` |
| Styling shared by a layout | `layouts/wave.css`, `layouts/wave_dive.css`, `layouts/dive.css`, `layouts/base.css` |
| Box positions and page structure | `build.py` |
| Header art | `sky.py` |
| Charts | `plots.py` |

- Needs python3 with numpy and pillow, chromium (or CHROME=...), ImageMagick, curl and poppler.
- The Krillion art downloads on the first build (fetch_assets.sh).
- Charts are cached in `charts/`, so the existing designs build without matplotlib. New chart colors, sizes or
  labels redraw them automatically, which needs matplotlib; commit the new `charts/` folder.
- After editing the drawing code in plots.py, delete `charts/` and run `make.sh all`.
- The plotted numbers are in `assets/chart_data.npz`. Re-extract them only if the analysis changes
  (needs pandas): `REPO=path/to/repo python3 poster/plots.py data`
- build/ is generated. Do not hand-edit it.
- The report in ../reports/ is the source of truth for facts.
- To submit: send the chosen design's poster.pdf, renamed group#.pdf.
- Pull before you push.

## Make a new design

1. `cp poster/themes/krillion_deep_tide.py poster/themes/my_design.py`
2. Change its colors. `layout` is `wave`, `wave_dive` (wave styling, dive box shapes) or `dive`; `sky` is `day` or
   `harbor`. For a `dive` design, copy `krillion_dive.py` instead, since it uses a few different color names.
3. `sh poster/make.sh my_design` and look at `poster/build/my_design/preview.png`.

For a variation on an existing design, import it and override only what differs, as
`themes/krillion_deep_tide_dive.py` does. To show it here, copy its preview.png to `previews/my_design.png` and add
a heading above.

## Rules we already decided (tell your agent to keep these)
- 36in x 24in, one page.
- Design changes only. Do not change the content or invent numbers.
- No "source unknown" wording.
- Dive White only: navy plus one ocean blue; pink only on the Listen box; gold only for the outlier.
- The gold shrimp goes with the outlier (the Tide designs also have one jumping in the header). No creatures scattered for decoration.
- No connector lines between sections.
- Keep it clean, so it does not look AI-generated.
- Keep the footer credit for the Krillion pixel art.

Known weak spot: the two heatmaps in section 03 look squashed.

## Previous iterations

### Krillion Dive White
`themes/krillion_dive_white.py`

![Krillion Dive White](previews/krillion_dive_white.png)

### Krillion Dive
`themes/krillion_dive.py`

![Krillion Dive](previews/krillion_dive.png)
