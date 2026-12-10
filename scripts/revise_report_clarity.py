"""Make a reader-oriented revision of the final report, retaining its appendix."""
from pathlib import Path

source = Path('reports/FULL_FINAL_REPORT_JACOB_FIGURE.tex')
text = source.read_text(encoding='utf-8')

def section(start, end, replacement):
    global text
    a, b = text.index(start), text.index(end, text.index(start))
    text = text[:a] + replacement.strip() + '\n\n' + text[b:]

section(r'\section*{Abstract}', r'\section{Data and Preparation}', r'''
\section*{Abstract}
The ocean has a changing soundscape: wind, vessels, animals, and other sources contribute sounds at different frequencies and times. We ask which daily patterns recur at Stellwagen Bank and how the definition of similarity changes the answer. Using NOAA recordings from 2018--2021, we represent each of 1,101 complete days as a matrix of 24 hours by 33 frequency bands. We compare days by overall level, by relative frequency profile, and by the timing of changes within a day. Level and shape select the same closest day for 21.3\% of days, showing that a match depends on what the comparison preserves. Contextual data show daily changes in low-frequency sound and vessel detections, while animal detection rates also vary by time and background sound. These associations do not establish their causes. Our most unusual shape-only day, October 2, 2020, contains a strong 400 Hz-band contrast. Original recordings from a second site show similar tones at the same time for this event and another event, supporting a shared sound in the water; its source remains unknown. Past-only comparisons show that unusual-day rankings are generally stable when reference data are limited to earlier recordings.

\section{Introduction}
What does a day in the Atlantic Ocean sound like, and do some days sound alike? At Stellwagen Bank National Marine Sanctuary, underwater microphones called hydrophones record a mixture of wind, waves, vessels, marine animals, and other sounds [1, 2]. The mixture changes over hours and seasons. A loud day can resemble another loud day in overall level while having a very different balance of low and high frequencies. This makes the meaning of a \emph{similar day} an important data-mining choice.

We study recordings from NOAA's SanctSound monitoring site \texttt{SB01}. NOAA summarizes each hour using sound levels in 33 frequency bands, or ranges of pitch. Our basic object is one complete day, represented as a 24-hour by 33-band table. Each entry records the sound level for one band during one hour. A \emph{representation} is the version of that table used for comparison: one retains level, one emphasizes the relative balance between frequencies, and one emphasizes when levels change during the day. A \emph{distance} measures how different two such tables are; a smaller distance means a closer match under the chosen representation.

We use these distances to find repeated-looking day pairs, neighborhoods of similar days, and unusual days. We then compare the patterns with weather, vessel and animal-detection records and inspect selected original audio. This sequence lets us ask not only what patterns the algorithm finds, but also whether they persist under a different definition of similarity, can be reproduced without later data, and have a plausible interpretation. We first explain the data and comparison methods, then follow the evidence from recurring days to daily timing and finally to an unusual sound checked at a second site.
''')

section(r'\subsection{Three competing daily representations}', r'\section{Results:', r'''
\subsection{Three ways to compare days}
Let $L_d(h,f)$ be the recorded level on day $d$, at hour $h$ and frequency band $f$. Standardization means subtracting a band's mean and dividing by its standard deviation, so that bands with naturally larger variation do not automatically dominate the distance. We construct three versions of each 24 by 33 table:
\begin{enumerate}[leftmargin=*,itemsep=2pt]
\item Level-sensitive: Standardize each band across all observed hours. This retains differences in recorded level and its variation through the day.
\item Shape-only: Subtract the average of the 33 band levels within each hour, then standardize each residual band. This removes a uniform level shift across bands and emphasizes their relative profile.
\item Diurnal-Evolution: For each day and band, subtract that band's daily mean, then standardize the resulting deviations. This emphasizes the timing of increases and decreases within the day. It removes a constant daily baseline, not every effect of weather or season.
\end{enumerate}
We flatten each transformed table in time-frequency order into 792 numbers. For two vectors $u$ and $v$, their root-mean-square (RMS) Euclidean distance is
\[d(u,v)=\sqrt{\frac{1}{792}\sum_{i=1}^{792}(u_i-v_i)^2}.\]
It is the typical size of their differences across entries; after standardization it has no physical unit. We also compare shape using cosine distance and principal component analysis (PCA), a method that compresses variation into fewer coordinates. The latter retains 90\% of daily variance in 76 components. Weather, vessel and animal data are not inputs to these distances.

\subsection{From distances to patterns}
We compare days at least 14 calendar days apart, reducing matches between adjacent days in the same weather system. A \emph{motif} is a particularly close pair of days. An \emph{isolation score} is the average distance from a day to its ten closest eligible days; a larger score means that the day has fewer close matches. A mutual ten-nearest-neighbor graph joins two days only when each selects the other among its ten closest eligible days. Connected components are groups linked by paths in this graph; a singleton has no mutual edge.

For context we also tested clustering baselines: PCA followed by K-means, a Gaussian mixture model, and DBSCAN [5]. We explored Chronos-Bolt-Tiny [6], a pretrained time-series model, on a simplified daily input. Details and unsuccessful or inconclusive experiments are retained in the appendix.
''')

section('Comparing the representations across all 1,101 days', r'\reportfigure{five_way_neighbor_agreement.png}', r'''For each day, we asked whether two representations selected the same closest eligible day (Figure 1). Level-sensitive and Shape-only agreed for 21.3\% of the 1,101 days. Diurnal-Evolution agreed with Shape-only for 10.6\% and with Level-sensitive for 23.0\%. These percentages describe agreement, not which representation is correct. Changing the minimum separation between days from 7 to 60 days gave level--shape agreement of 21.1\%--22.5\%. Despite different closest matches, their isolation rankings remained more similar: the rank correlation for ten-neighbor isolation was 0.845--0.852. Thus the choice of comparison can change a specific match without completely changing which days appear unusual.''')

text = text.replace('nearly identical broadband levels (83.2 vs. 83.4 dB)', 'nearly identical mean stored band levels (83.2 vs. 83.4 dB)')
text = text.replace('despite a 3.9 dB loudness difference (92.0 vs. 88.2 dB, over 2.4\\ensuremath{\\times} acoustic power)', 'despite a difference of about 3.9 dB in their mean stored band levels (92.0 vs. 88.2 dB)')
text = text.replace('nearly equal broadband volume (\\textasciitilde{}83.3 dB)', 'nearly equal mean band levels (\\textasciitilde{}83.3 dB)')
text = text.replace('separated by 3.9 dB in loudness', 'separated by about 3.9 dB in mean band level')

section(r'\subsection{Daytime vessels versus nocturnal wildlife}', r'\subsection{The Spring 2020', r'''
\subsection{A daily pattern in sound and detections}
We next examined how sound and the external detection records vary over a typical day. A daily swing is the difference between the highest and lowest hourly averages in a 24-hour profile. Across the dataset, the wind-speed profile has a 0.67 m/s swing; the 200 Hz band varies by 5.14 dB on average, or 10.2 dB in summer. This comparison suggests that the daily 200 Hz pattern is not simply a copy of the average wind-speed cycle; it does not remove weather effects from individual hours.

\reportfigure{ocean_shift_change_clock.png}{Daily patterns in sound, wind, and detections. (A) Average summer hourly profiles of wind and the 200 Hz band. (B) Average vessel-detection duration by hour on weekdays and weekends, and hourly dolphin-detection rates. (C) Dolphin-detection rates by time of day and 4 kHz sound-level quartile; Q1 and Q4 are the lowest and highest quarters of observed 4 kHz levels. Detection rates are not direct measures of animal abundance.}

Vessel-detection duration and 200 Hz sound peak around 13:00--15:00 UTC on weekdays and around 18:00 UTC on weekends. Dolphin detections are more frequent at 04:00 UTC than at 17:00 UTC (24.8\% versus 13.5\% of hours); cod detections also vary by hour. These patterns are consistent with changing activity and acoustic conditions but cannot identify the source of the 200 Hz sound or establish animal behavior. For example, quieter conditions may make calls easier to detect, a problem called \emph{acoustic masking}. When hours are grouped by 4 kHz sound level, dolphin detections remain more frequent at night than by day in the lowest-sound group (33.7\% versus 19.9\%), and nighttime detections are lower in the highest-sound group (9.1\%). Differences in season, coverage, behavior and detection performance remain possible explanations.
''')

section(r'\subsection{The Spring 2020 shipping-wind tradeoff}', r'\subsection{Four anomaly', r'''
\subsection{A spring comparison across years}
We compared March--May in 2019, 2020 and 2021 to see whether vessel detections and frequency bands changed together (Figure 4). Mean vessel-detection duration was 27.6 minutes per hour in 2019, 22.3 in 2020 and 32.7 in 2021. Weekend values in 2020 were 27\% lower than in 2019 and 40\% lower than in 2021. The 63 Hz band also declined by approximately 1.9 dB from 2019 to 2020. Meanwhile the mean of the stored band levels changed little (84.30 to 84.37 dB), and average wind was higher in 2020 (6.62 versus 5.99 m/s). Greater wind and lower vessel detections could contribute to the differing band patterns, but these observational comparisons cannot isolate their effects or attribute the changes to COVID-19 restrictions.

\reportfigure{covid_spring_paradox.png}{Spring (March--May) vessel-detection duration, 63 Hz levels, wind, and 4 kHz levels across 2019--2021. These descriptive comparisons do not establish why the values changed.}
''')

text = text.replace('In a deployment-month-centered linear model on 949 days, Shape-only isolation is strongly linked to calm weather (wind -0.717 [-0.828, -0.596], waves +0.118 [-0.029, +0.254], ships -0.109 [-0.197, -0.014]).', 'A model comparing days within deployment-month groups found that higher Shape-only isolation was associated with lower wind speed. Its standardized wind coefficient was -0.717 (deployment-bootstrap 95\\% interval [-0.828, -0.596]); this is an association, not evidence that calm wind caused a particular anomaly.')
text = text.replace('zero-ship hours', 'hours with no detected vessel event')
text = text.replace('Targeted raw-audio checks on October 2, 2020 clarify the source of that day\'s ranking.', 'We inspected original recordings to understand the unusual day more closely; these checks do not identify the source of the sound.')
text = text.replace('recomputing 1-minute band levels that matched the hourly product closely (MAD 0.42--0.79 dB, $r = 0.990\\text{--}0.998$)', 'recomputing 1-minute band levels that matched the hourly product closely (mean absolute difference 0.42--0.79 dB, correlation $r = 0.990\\text{--}0.998$)')
text = text.replace('its PSD peaks', 'its power spectral density (PSD), a measure of signal power by frequency, peaks')
text = text.replace('consistent with hydrodynamic flow/mooring strum or electronics', 'which could have several causes, including flow around equipment or electronics')
text = text.replace('a 400 Hz narrowband spike (>5 dB over 315/500 Hz)', 'a 400 Hz-band contrast above 5 dB, calculated as the 400 Hz band level minus the mean of the neighboring 315 and 500 Hz levels')
text = text.replace('with 88\\% (37/42 at >4 dB) occurring at night or dawn and 0\\% cod overlap.', 'with 37 of the 42 hours above 4 dB occurring at night or dawn; cod detections did not overlap those hours.')
text = text.replace('To verify that unusual days are not artifacts of future reference data or global scaling,', 'To check whether unusual-day rankings depend on later reference data or global scaling,')
text = text.replace('Explicit matrix representations on complete 24-hour objects separated weather from human and biological cycles, and past-only validation confirmed that isolation rankings were not driven by hindsight leakage.', 'The daily representations highlighted different similarities, while contextual data helped us interpret some patterns. Past-only validation showed that isolation rankings were generally stable without later reference days; it did not identify the causes of unusual sounds.')
text = text.replace('our masking analysis shows that detection rates drop 3.7\\ensuremath{\\times} during loud 4 kHz hours', 'our stratified analysis found lower nighttime detection rates in the highest 4 kHz sound-level group')
text = text.replace('explicitly separating masking from behavior', 'acknowledging that masking and behavior are not fully separated')

section(r'\section{Conclusion}', r'\label{lastmainpage}', r'''
\section{Conclusion}
We began by asking whether days in the Atlantic soundscape repeat and what makes two days similar. The answer depends on the representation: level-sensitive and shape-only comparisons selected the same closest day for 21.3\% of days. Daily sound and detection profiles revealed patterns worth investigating, while comparisons across years showed that individual frequency bands can change even when the mean of recorded band levels changes little. These relationships are descriptive and do not establish causes.

The October 2 investigation illustrates why the next step matters. An algorithm identified an unusual day; the original audio and a second site helped narrow the interpretation of one sound, but did not name its source. Taken together, the project shows how explicit distances, contextual data, past-only checks and listening to original recordings can turn an archive of measurements into testable questions about the ocean.
''')

text = text.replace('AIS / \\texttt{ship\\_minutes}: Automatic Identification System (AIS) vessel transits converted into minutes per hour ($0$--$60$) with a detected vessel; measures presence duration rather than unique vessel count.', '\\texttt{ship\\_minutes}: Duration per hour ($0$--$60$) of vessel events identified by an acoustic detector. It is not a vessel count or an independent AIS track.')
text = text.replace('AIS \\texttt{ship\\_minutes}', 'acoustically detected \\texttt{ship\\_minutes}')
text = text.replace('11/11 AIS ship confirmation', '11/11 vessel-detector matches')
text = text.replace('11/11 vessel-detector matches', '11/11 matches with the vessel labels used in this analysis; independent AIS validation is needed')
text = text.replace('confirms zero DC bias (\\texttt{-0.000298})', 'shows a small mean digital offset (\\texttt{-0.000298})')
text = text.replace('consistent with flow/mooring strum or high-gain electronics', 'which has several possible explanations, including flow or electronics')
text = text.replace('cod detections did not overlap those hours.', 'no cod detections overlapped those hours in the available detection product; missing coverage limits this comparison.')
text = text.replace('Calm-Day Vessel Blasts', 'Calm-Day High-Frequency Increases')
text = text.replace('raw broadband Euclidean distance', 'Euclidean distance on the same 24 mean-band-level values')
text = text.replace('15:00\\,UTC peak and wider weekend swings across all three sites', '15:00\\,UTC peak and wider weekend swings across all three sites in these descriptive profiles')
text = text.replace('ocean_shift_change_clock.png', 'clear_daily_patterns.png')
text = text.replace('covid_spring_paradox.png', 'clear_spring_comparison.png')
text = text.replace('Specific verified pairs illustrate why this disagreement is informative (Figure 2).', 'Examples from deployments marked Good illustrate the disagreement (Figure 2). Spectral slope summarizes how mean level changes with the logarithm of frequency: a negative slope weights lower bands more heavily, while a positive slope weights higher bands more heavily.')
text = text.replace('isolates calm-day outliers', 'compares calm-day outliers')
text = text.replace('past-only validation confirmed', 'past-only validation showed')
text = text.replace('Across 1,039 complete non-edge days, rank-1 nearest-neighbor agreement', 'Across 1,101 complete days, rank-1 nearest-neighbor agreement')
text = text.replace('88.2 dB)', '88.2 dB)')
text = text.replace('top isolated days across Shape-only and Diurnal-Evolution separates calm-day outliers into four distinct phenomena', 'top isolated days across Shape-only and Diurnal-Evolution reveals four illustrative sound patterns')
text = text.replace('Each transformed day is flattened in time--frequency order.', 'Each transformed day is flattened in time--frequency order. For comparison, Diurnal-Evolution subtracts each band\'s daily mean before standardizing the resulting deviations.')
text = text.replace('A \u201csilhouette\u201d', 'A silhouette')
text = text.replace('On standardized hourly spectra, PCA retained four components', 'The silhouette score measures how well points fit their assigned cluster compared with other clusters; larger values indicate better separation. The Davies--Bouldin score compares within-cluster spread with separation, while the adjusted Rand index measures agreement between cluster assignments. On standardized hourly spectra, PCA retained four components')
text = text.replace('The latter PCA representation retained 76 components', 'The latter PCA representation retained 76 components')
text = text.replace('Cross-site mooring proof', 'Cross-site comparison')
text = text.replace('confirming multi-site signal on', 'showing concurrent band contrasts on')
text = text.replace('established seven concrete findings', 'produced seven exploratory observations')
text = text.replace('Vessel-driven 20\\,kHz energy:', '20\\,kHz energy and vessel detections:')
text = text.replace('indicating real nocturnal activity', 'which is consistent with nocturnal activity but does not establish it')
Path('reports/FULL_FINAL_REPORT_CLEAR.tex').write_text(text, encoding='utf-8')
print('Saved reports/FULL_FINAL_REPORT_CLEAR.tex')
