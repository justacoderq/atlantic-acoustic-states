"""Every word and number on the poster. The report in ../reports/ is the source of truth.

Inline HTML is fine. Classes such as "c", "p", "v", "lead" and "rare" are colored by style.css.
"""

TITLE = 'The Secret Rhythm of the Ocean'  # browser/PDF title
HEADLINE = 'The Secret Rhythm<br>of the Ocean'
EYEBROW = 'WHAT DOES A DAY IN THE ATLANTIC SOUND LIKE?'
AUTHORS = 'Prachi Aswani<span>|</span>Jacob Erard<span>|</span>Parker Suzuki<i>University of Utah &bull; Data Mining</i>'

LISTEN_TITLE = 'LISTEN TO<br>THE RHYTHM'
LISTEN_TEXT = 'Can you identify the sound?<br>Hear both recordings with us.'

# section titles
H1 = 'PROBLEM &amp; RESEARCH QUESTIONS'
H2 = 'DATA &amp; STUDY LOCATION'
H3 = 'TWO DAYS, DIFFERENT SOUNDS'
H4 = 'METHODS: DISTANCE &amp; k-NN'
H5 = 'RESULTS: WHICH DAYS MATCH?'
H6 = 'DAILY RHYTHM: 13:00 VS 18:00 UTC'
H7 = 'OUTLIER INVESTIGATION'
H8 = 'HOW RARE WAS<br>OCTOBER 2?'
H9 = 'ETHICS'

# 01
INTRO = 'Ocean sound is a mixture of wind, vessels, animals and other sources. We ask:'
QUESTIONS = ['Which days sound alike?',
             'Does the definition of similarity change the answer?',
             'Can we investigate an unusual day in the original audio?']

# 02: (label, value, highlighted)
FACTS = [('Place', 'Stellwagen Bank', False), ('Source', 'NOAA SanctSound', False), ('Years', '2018&ndash;2021', False),
         ('Hourly records', '26,873', True), ('Bands/hour', '33', False), ('Complete days', '1,101', True)]
MAP_ALT = 'Stellwagen Bank map'
MAP_CREDIT = 'Map: NOAA'
DATA_NOTE = 'NOAA map. Main analysis: site SB01; selected follow-up: SB02. Weather, vessel and animal detections provide context.'

# 03
HEAT_TEXT = 'Each day is a <strong>24 &times; 33 matrix</strong>. These days have similar mean band levels but different frequency patterns.'
HEAT_ALT = 'Two daily heatmaps'
HEAT_NOTE = 'Each column is an hour, each row a frequency band. Both days share the same color scale; warm colors show higher measured levels.'

# 04
METHOD_TEXT = 'Transform each day in three ways, then compare the resulting 792 values.'
FLOW_IN = ['daily', 'matrix']
FLOW_WAYS = ['level', 'shape', 'daily timing']
FLOW_OUT = ['distance', '+ neighbors']
METHOD_NOTE = '<strong class="c">Level</strong> keeps sound-level differences. <strong class="p">Shape</strong> removes an hourly offset to compare relative bands. <strong class="v">Daily timing</strong> compares changes within each day.'

# 05: bar lengths are drawn from these percentages
MATCH_TEXT = 'We find each day&rsquo;s nearest neighbor using RMS Euclidean distance. Neighbors are at least 14 days apart.'
MATCHES = [('Level vs. shape', 21.3), ('Level vs. daily timing', 23.0), ('Shape vs. daily timing', 10.6)]
MATCH_AXIS = 'Days with the same nearest neighbor (%)'
STAT = '21.3%'
STAT_TEXT = 'of days share the same nearest neighbor under level and shape distances.'
MOTIFS = '<strong>Motifs:</strong> closest pairs. <strong>Outliers:</strong> days far from their ten nearest neighbors.'

# 06
VESSEL_NOTE = ''  # optional line above the chart
VESSEL_ALT = 'Vessel minutes by hour, weekdays and weekends'

# 07
STORY_LEAD = 'One mystery, two hydrophones.'
STORY_1 = 'The most unusual shape-only day was October 2, 2020. A 400 Hz-band contrast raised a question: sound in the water or a recorder artifact?'
STORY_2 = 'On October 2, both sites also recorded similar tones: about 432 Hz at SB01 and 431 Hz at SB02. This supports a shared sound in the water for those events.'
TONE = '402 Hz'
TONE_SUB = 'TWO SITES<br>ONE TONE<span>Separate event: March 10, 2021</span>'
SITES = ('SB01', 'SB02')
SPEC_X = 'Frequency (Hz)'
SPEC_Y = ('Level relative to', 'each clip&#8217;s peak (dB)')
SPEC_NOTE = 'Two simultaneous 60-second recordings, March 10, 2021, 09:19:42 UTC. Both sites peak near 402 Hz.<br>Curves are normalized separately; heights do not compare absolute levels.'

# 08
RARE_TEXT = 'Its strongest hourly 400 Hz-band contrast ranked <strong class="rare">6th of 1,101 days</strong>.'
RARE_ALT = 'Daily rank of 400 Hz contrast'
RARE_NOTE = 'Contrast = 400 Hz band minus the mean of the neighboring 315 and 500 Hz bands. This is a post-hoc descriptive rank, not a source identification. October 2&rsquo;s deployment was unverified: quality review was incomplete.'

# 09
ETHICS = ['<strong>A pattern is not a confirmed event.</strong> An unusual day does not tell us whether a whale, vessel, weather or equipment caused it.',
          '<strong>No detection is not no animal.</strong> Detection rates are not animal counts.',
          '<strong>No boats are identified.</strong> Vessel minutes should not be used to accuse anyone.']

FOOTER = '<strong>ACKNOWLEDGMENTS &amp; SOURCES</strong> &nbsp; National Oceanic and Atmospheric Administration, U.S. Department of Commerce, and the U.S. Navy: SanctSound recordings and NOAA Stellwagen map. Raw audio: doi.org/10.25921/saca-sp25. Map: stellwagen.noaa.gov/pgallery/maps.html. NOAA data attribution does not imply endorsement. Pixel art from the game Krillion (krillion.io); it is illustrative, not an identification of the sound.'

# Text drawn inside the chart images. Changing any of it redraws the charts (needs matplotlib).
CHART = dict(
    heat_titles=('May 11, 2019', 'October 30, 2021'),
    heat_means=('83.2', '83.4'),  # checked against the data
    heat_mean_label='mean band level: {} dB',
    heat_x='Hour (UTC)', heat_y='Frequency (Hz)', heat_bar='Band level\n(dB re 1 µPa)',
    weekdays='Weekdays', weekends='Weekends',
    weekday_peak='weekday peak 13:00', weekend_peak='weekend peak 18:00',
    vessel_x='Hour of day (UTC)', vessel_y='Mean detected\nvessel min / hour',
    rare_mark='OCT 2 · #6 of 1,101',
    rare_x='Daily rank (1 = strongest)', rare_y='400 Hz\ncontrast (dB)',
)
