"""Krillion White Tide Final: Roomy with the report's full title, and "What we learned" in place of Ethics."""
from themes.krillion_white_tide_roomy import theme as roomy

# the subtitle goes under the title
CSS = '''
.head{display:flex;flex-direction:column}
h1{order:-1;margin:0 0 2px}
.eye{margin-bottom:16px}
/* keep the first bullet clear of the blue band */
#b9 .eth{margin-top:10px;gap:2px 56px}
#b9 .eth li{line-height:1.16}
/* smaller listen box, still pinned to the right edge */
.listen{transform:scale(.85);transform-origin:right center}
'''

theme = dict(
    roomy,
    text=dict(
        roomy['text'],
        TITLE='The Secret Rhythm of the Ocean: Finding Recurring Patterns in Atlantic Soundscapes',
        EYEBROW='FINDING RECURRING PATTERNS IN ATLANTIC SOUNDSCAPES',
        H9='WHAT WE LEARNED',
        ETHICS=['<strong>How you compare days changes the answer.</strong> With and without loudness, we got the same closest match for only 21.3% of days.',
                '<strong>Go back to the audio.</strong> A second site 25 km away heard a matching tone, so it wasn&rsquo;t just one recorder.',
                '<strong>Unusual days stayed unusual.</strong> Using only earlier recordings, the rankings mostly held.'],
    ),
    layout=dict(roomy['layout'], css=roomy['layout']['css'] + CSS),
)
