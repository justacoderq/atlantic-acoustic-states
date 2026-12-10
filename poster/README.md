# Poster (point your agent at this folder)

![current poster](current.png)

There is also a dark version in designs/krillion_dive/ (same content and build steps; run its own make.sh).
Content fixes need to go into both.

The poster is designs/krillion_dive_white/. Edit build.py (all layout, text and styling), then run
`sh designs/krillion_dive_white/make.sh` and look at preview.png.

- plots.py redraws the charts (needs numpy, pandas, matplotlib and REPO=path/to/atlantic-acoustic-states).
- The chart images are included. The Krillion art downloads on the first build (fetch_assets.sh).
- poster.html and poster.pdf are generated. Do not hand-edit them.
- The report in ../reports/ is the source of truth for facts.
- To submit: send designs/krillion_dive_white/poster.pdf, renamed group#.pdf.

## Rules we already decided (tell your agent to keep these)
- 36in x 24in, one page.
- Design changes only. Do not change the content or invent numbers.
- No "source unknown" wording.
- White body, colorful header. Navy plus one ocean blue; pink only on the Listen box; gold only for
  the outlier (07, 402 Hz, October 2).
- The gold shrimp appears only with the outlier. No creatures scattered for decoration.
- No connector lines between sections.
- Keep it clean, so it does not look AI-generated.
- Keep the footer credit for the Krillion pixel art.

Known weak spot: the two heatmaps in section 03 look squashed.
