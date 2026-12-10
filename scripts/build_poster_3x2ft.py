"""Generate a dark-ocean museum-grade 3 x 2 ft (36 x 24 in) Type-B poster built around
a bioluminescent underwater soundscape centerpiece, a dark-mode 24-hour Polar Ocean
Shift-Change Clock, custom infographics, and high-contrast scientific visuals.

Run: python -m scripts.build_poster_3x2ft
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = ROOT / 'reports' / 'final_figures'
TAB_DIR = ROOT / 'results' / 'wow_discoveries' / 'tables'
ASSET_DIR = ROOT / 'reports' / 'poster_assets'
OUT_PDF = ROOT / 'reports' / 'poster_draft_3x2ft.pdf'
OUT_PNG = ROOT / 'reports' / 'poster_draft_preview.png'


def build_dark_polar_clock(out_path: Path) -> None:
    """Bioluminescent dark-mode 24h Polar Ocean Shift-Change Clock."""
    df_wk = pd.read_csv(TAB_DIR / 'diurnal_weekday_weekend.csv')
    df_hr = pd.read_csv(TAB_DIR / 'diurnal_clock_hourly.csv')

    hours = np.arange(24)
    theta = 2.0 * np.pi * hours / 24.0
    theta_c = np.append(theta, theta[0])

    wkday_sh = df_wk[~df_wk['is_weekend']].sort_values('hour')['ship_mean'].values
    wkend_sh = df_wk[df_wk['is_weekend']].sort_values('hour')['ship_mean'].values
    dol = df_hr.sort_values('hour')['dolphins_pct'].values
    wind = df_hr.sort_values('hour')['WSPD'].values

    def scale(v, lo, hi):
        mn, mx = np.min(v), np.max(v)
        norm = (v - mn) / max(1e-9, mx - mn)
        out = lo + (hi - lo) * norm
        return np.append(out, out[0])

    r_dol = scale(dol, 0.30, 0.82)
    r_wkday = scale(wkday_sh, 0.42, 0.92)
    r_wkend = scale(wkend_sh, 0.42, 0.98)
    r_wind = np.full(25, 0.24) + 0.03 * (np.append(wind, wind[0]) - wind.mean())

    fig = plt.figure(figsize=(6.6, 5.4), dpi=220, facecolor='#081A33')
    ax = fig.add_subplot(111, polar=True, facecolor='#040E1D')
    ax.set_theta_zero_location('N')
    ax.set_theta_direction(-1)
    ax.spines['polar'].set_color('#38BDF8')
    ax.spines['polar'].set_linewidth(1.5)
    ax.grid(color='#1E3A5F', linestyle='-', linewidth=0.9)

    ax.axvspan(0, 2*np.pi*(7/24), color='#06B6D4', alpha=0.11)
    ax.axvspan(2*np.pi*(13/24), 2*np.pi*(20/24), color='#F59E0B', alpha=0.14)

    ax.fill(theta_c, r_dol, color='#2DD4BF', alpha=0.22)
    ax.plot(theta_c, r_dol, color='#2DD4BF', lw=3.0, label='Dolphins (Night peak 04Z = Midnight EDT)')
    ax.plot(theta_c, r_wkday, color='#60A5FA', lw=2.8, label='Weekday boats (Peak 13Z = 9 AM EDT)')
    ax.plot(theta_c, r_wkend, color='#FBBF24', lw=3.2, ls='--', label='Weekend boats (+5h shift to 18Z = 2 PM!)')
    ax.plot(theta_c, r_wind, color='#94A3B8', lw=2.0, ls=':', label='Wind speed (Virtually flat: 0.67 m/s swing)')

    ax.scatter([2*np.pi*(4/24)], [r_dol[4]], color='#2DD4BF', s=95, zorder=5, edgecolors='white')
    ax.scatter([2*np.pi*(13/24)], [r_wkday[13]], color='#60A5FA', s=85, zorder=5, edgecolors='white')
    ax.scatter([2*np.pi*(18/24)], [r_wkend[18]], color='#FBBF24', s=105, zorder=5, edgecolors='white')

    ax.set_xticks(np.linspace(0, 2*np.pi, 8, endpoint=False))
    ax.set_xticklabels(['00Z\n(8PM)', '03Z\n(11PM)', '06Z\n(2AM)', '09Z\n(5AM)',
                        '12Z\n(8AM)', '15Z\n(11AM)', '18Z\n(2PM)', '21Z\n(5PM)'],
                       fontsize=8.6, fontweight='bold', color='#E2E8F0')
    ax.set_yticks([])
    ax.set_ylim(0, 1.06)
    ax.set_title('24-Hour Shift-Change Clock (SB01; Weekend Shift Regional at SB02 & SB03)',
                 fontsize=10.5, fontweight='bold', color='#F8FAFC', pad=13)
    leg = ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.10), ncol=1, fontsize=8.4,
                    facecolor='#0B2242', edgecolor='#38BDF8', labelcolor='#F8FAFC')
    fig.savefig(out_path, bbox_inches='tight', facecolor='#081A33', dpi=220)
    plt.close(fig)


def build_dark_masking_chart(out_path: Path) -> None:
    """Dark-mode bar chart proving genuine nocturnal dolphin dominance (Q1) + 3.7x masking (Q4)."""
    df_m = pd.read_csv(TAB_DIR / 'dolphin_cod_masking.csv')
    dol = df_m[df_m['species'] == 'dolphins']
    qs = ['Q1 (Quietest)', 'Q2', 'Q3', 'Q4 (Loudest)']
    night = [dol[(dol['noise_quartile'] == q) & (dol['period'].str.startswith('Night'))]['detect_pct'].iloc[0] for q in qs]
    day = [dol[(dol['noise_quartile'] == q) & (dol['period'].str.startswith('Day'))]['detect_pct'].iloc[0] for q in qs]

    x = np.arange(len(qs))
    w = 0.35
    fig, ax = plt.subplots(figsize=(6.4, 2.55), dpi=220, facecolor='#081A33')
    ax.set_facecolor('#040E1D')
    b1 = ax.bar(x - w/2, night, width=w, color='#2DD4BF', label='Night (00–07 UTC)')
    b2 = ax.bar(x + w/2, day, width=w, color='#F59E0B', label='Day (13–20 UTC)')
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h + 0.8, f'{h:.1f}%',
                ha='center', va='bottom', fontsize=8.5, fontweight='bold', color='#F8FAFC')
    ax.set_xticks(x, ['Q1 Quietest', 'Q2', 'Q3', 'Q4 Loudest'], color='#E2E8F0', fontsize=9, fontweight='bold')
    ax.tick_params(axis='y', colors='#94A3B8', labelsize=8.5)
    ax.set_ylim(0, 40)
    ax.set_ylabel('Dolphin detection %', color='#E2E8F0', fontsize=9.2, fontweight='bold')
    ax.set_title('True Night Activity vs. 3.7× High-Noise Masking (4 kHz Quartiles)',
                 color='#F8FAFC', fontsize=10.5, fontweight='bold')
    ax.grid(axis='y', color='#1E3A5F', alpha=0.6)
    for sp in ['top', 'right']:
        ax.spines[sp].set_visible(False)
    for sp in ['bottom', 'left']:
        ax.spines[sp].set_color('#38BDF8')
    ax.legend(facecolor='#0B2242', edgecolor='#38BDF8', labelcolor='#F8FAFC', fontsize=8.5, loc='upper right')
    fig.savefig(out_path, bbox_inches='tight', facecolor='#081A33', dpi=220)
    plt.close(fig)


def add_dark_card(ax, x, y, w, h, title=None, edge='#38BDF8', face='#081A33',
                  title_bg='#0F2F56', title_color='#FFFFFF', radius=0.008, title_fs=15.8):
    box = FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0.002,rounding_size={radius}',
                         facecolor=face, edgecolor=edge, linewidth=2.0, zorder=1)
    ax.add_patch(box)
    if title:
        th = 0.040
        hdr = FancyBboxPatch((x, y + h - th), w, th, boxstyle=f'round,pad=0.002,rounding_size={radius}',
                             facecolor=title_bg, edgecolor=title_bg, linewidth=1.0, zorder=2)
        ax.add_patch(hdr)
        rect = plt.Rectangle((x - 0.002, y + h - th), w + 0.004, th * 0.45,
                             facecolor=title_bg, edgecolor='none', zorder=2)
        ax.add_patch(rect)
        ax.text(x + 0.011, y + h - th / 2, title, color=title_color, fontsize=title_fs,
                fontweight='bold', va='center', ha='left', zorder=3)
        return y + h - th
    return y + h


def place_image(ax, img_path, x, y, w, h, zorder=3):
    img = mpimg.imread(img_path)
    ih, iw = img.shape[:2]
    box_aspect = (w * 36.0) / (h * 24.0)
    img_aspect = iw / ih
    if img_aspect > box_aspect:
        draw_w = w
        draw_h = (w * 36.0 / img_aspect) / 24.0
    else:
        draw_h = h
        draw_w = (h * 24.0 * img_aspect) / 36.0
    ox = x + (w - draw_w) / 2.0
    oy = y + (h - draw_h) / 2.0
    ax.imshow(img, extent=[ox, ox + draw_w, oy, oy + draw_h],
              aspect='auto', zorder=zorder, interpolation='lanczos')


def build_poster():
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    dark_clock = ASSET_DIR / 'dark_polar_clock.png'
    dark_mask = ASSET_DIR / 'dark_masking_chart.png'
    prism_png = ASSET_DIR / 'three_lens_prism.png'
    hero_jpg = ASSET_DIR / 'ocean_acoustics_centerpiece.jpg'
    mooring_jpg = ASSET_DIR / 'stellwagen_mooring_art.jpg'

    build_dark_polar_clock(dark_clock)
    build_dark_masking_chart(dark_mask)

    fig = plt.figure(figsize=(36, 24), facecolor='#040E1D')
    ax = fig.add_axes([0, 0, 1, 1], facecolor='#040E1D')
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')

    # Subtle bathymetric / waveform background lines across full midnight-ocean canvas
    wx = np.linspace(0.0, 1.0, 400)
    for k, col, alp in [(0.872, '#38BDF8', 0.35), (0.068, '#2DD4BF', 0.35)]:
        wy = 0.003 * np.sin(2 * np.pi * wx * 24) * np.sin(np.pi * wx)
        ax.plot(wx, k + wy, color=col, lw=1.6, alpha=alp, zorder=1)

    # ---------------- HERO BANNER ----------------
    hdr = FancyBboxPatch((0.012, 0.880), 0.976, 0.106,
                         boxstyle='round,pad=0.002,rounding_size=0.010',
                         facecolor='#071B36', edgecolor='#38BDF8', linewidth=2.2, zorder=2)
    ax.add_patch(hdr)
    ax.text(0.024, 0.952,
            'The Secret Rhythm of the Ocean: Finding Recurring Patterns in Atlantic Soundscapes',
            color='#FFFFFF', fontsize=27.5, fontweight='bold', va='center', ha='left', zorder=3)
    ax.text(0.024, 0.905,
            'Prachi Aswani, Jacob Erard, & Parker Suzuki   |   CS 6/5140 / DS 4140: Data Mining   |   University of Utah (Fall 2026)',
            color='#93C5FD', fontsize=16, fontweight='bold', va='center', ha='left', zorder=3)

    # Interactive Headphones CTA Badge
    cta = FancyBboxPatch((0.778, 0.893), 0.198, 0.080,
                         boxstyle='round,pad=0.002,rounding_size=0.008',
                         facecolor='#F59E0B', edgecolor='#FEF3C7', linewidth=2.4, zorder=3)
    ax.add_patch(cta)
    ax.text(0.877, 0.948, 'PUT ON HEADPHONES!', color='#0F172A', fontsize=17.0,
            fontweight='bold', ha='center', va='center', zorder=4)
    ax.text(0.877, 0.912, 'Hear 402 Hz Spike vs.\n1,678 Hz Roar vs. Oct 2!',
            color='#0F172A', fontsize=11.6, fontweight='bold', ha='center', va='center', zorder=4)

    # ---------------- COLUMN 1 (LEFT): PROBLEM, LENSES, EQUAL-VOLUME PROOF ----------------
    top1a = add_dark_card(ax, 0.012, 0.654, 0.305, 0.212,
                          title='1. PROBLEM & DATA: Beyond "Wind Makes Sound"',
                          title_bg='#0E3460', edge='#38BDF8')
    if mooring_jpg.exists():
        # Rounded white backdrop behind clean white-bg circular ocean cutaway
        mb = FancyBboxPatch((0.197, 0.663), 0.114, 0.156, boxstyle='round,pad=0.002,rounding_size=0.007',
                            facecolor='#FFFFFF', edgecolor='#38BDF8', lw=1.4, zorder=2)
        ax.add_patch(mb)
        place_image(ax, mooring_jpg, 0.199, 0.665, 0.110, 0.152, zorder=3)
    ax.text(0.022, top1a - 0.014,
            '• Trap: Raw ocean decibels only\n  find storms, burying boats & whales.\n'
            '• Data: NOAA SanctSound SB01:\n  26,873 hrs × 33 bands (13 Hz–20 kHz)\n  -> 1,101 complete 24×33 day matrices.\n'
            '• Ships, weather & whales HELD OUT.',
            color='#F8FAFC', fontsize=12.4, fontweight='bold', va='top', ha='left', linespacing=1.40, zorder=4)

    top1b = add_dark_card(ax, 0.012, 0.376, 0.305, 0.265,
                          title='2. KEY IDEA & TECHNIQUES: 3 Acoustic Lenses',
                          title_bg='#1D4ED8', edge='#60A5FA')
    wb = FancyBboxPatch((0.020, 0.432), 0.289, 0.160, boxstyle='round,pad=0.002,rounding_size=0.006',
                        facecolor='#FFFFFF', edgecolor='none', zorder=2)
    ax.add_patch(wb)
    place_image(ax, prism_png, 0.022, 0.434, 0.285, 0.156, zorder=3)
    ax.text(0.022, 0.424,
            'Techniques: RMS Euclidean & Cosine (≥14d sep.), PCA (76 comps),\n'
            'K-means/GMM/DBSCAN/Chronos baselines, LODO ML (0.9995 AUROC).',
            color='#E2E8F0', fontsize=12.2, fontweight='bold', va='top', ha='left', zorder=3)

    top1c = add_dark_card(ax, 0.012, 0.072, 0.305, 0.292,
                          title='3. PROOF: Same Volume (83 dB) ≠ Same Ocean!',
                          title_bg='#B45309', edge='#FBBF24')
    wb2 = FancyBboxPatch((0.020, 0.118), 0.289, 0.200, boxstyle='round,pad=0.002,rounding_size=0.006',
                         facecolor='#FFFFFF', edgecolor='none', zorder=2)
    ax.add_patch(wb2)
    place_image(ax, FIG_DIR / 'equal_volume_opposites_and_twins.png', 0.022, 0.120, 0.285, 0.196, zorder=3)
    ax.text(0.022, 0.110,
            'Equal ~83.3 dB volume hides inverted spectra (-1.18 vs +4.17).\n'
            'Past-only validation confirms rank stability (Spearman 0.96–1.00).',
            color='#F8FAFC', fontsize=11.9, fontweight='bold', va='top', ha='left', zorder=3)

    # ---------------- COLUMN 2 (CENTER): EXTRAORDINARY VISUAL SHOWSTOPPER ----------------
    # Hero Centerpiece Artwork Frame
    if hero_jpg.exists():
        h_box = FancyBboxPatch((0.328, 0.578), 0.344, 0.288,
                               boxstyle='round,pad=0.002,rounding_size=0.009',
                               facecolor='#040E1D', edgecolor='#2DD4BF', linewidth=2.6, zorder=2)
        ax.add_patch(h_box)
        h_img = mpimg.imread(hero_jpg)
        ax.imshow(h_img, extent=[0.330, 0.670, 0.618, 0.864], aspect='auto', zorder=3, interpolation='lanczos')
        # Sleek caption bar integrated at bottom of artwork frame
        cbar = plt.Rectangle((0.330, 0.580), 0.340, 0.042, facecolor='#06162D', edgecolor='none', alpha=0.95, zorder=4)
        ax.add_patch(cbar)
        ax.text(0.500, 0.601,
                'THE ATLANTIC WORKS IN SHIFTS:  DAYTIME BOATS (+10.2 dB)  vs.  MIDNIGHT DOLPHINS & WHALES',
                color='#2DD4BF', fontsize=12.6, fontweight='bold', ha='center', va='center', zorder=5)

    # Dark-Mode Polar Ocean Clock right below Hero Artwork
    top2b = add_dark_card(ax, 0.328, 0.252, 0.344, 0.314,
                          title='4. DISCOVERY 1: 24-Hour Polar Ocean Shift-Change Clock',
                          title_bg='#0F766E', edge='#2DD4BF')
    place_image(ax, dark_clock, 0.336, 0.260, 0.328, 0.262, zorder=3)

    # Dark-Mode Masking Chart below Polar Clock
    top2c = add_dark_card(ax, 0.328, 0.072, 0.344, 0.168,
                          title='5. BIOLOGICAL MASKING: Loud Noise Hides 3.7× More Dolphins',
                          title_bg='#0E3460', edge='#38BDF8')
    place_image(ax, dark_mask, 0.336, 0.077, 0.328, 0.120, zorder=3)

    # ---------------- COLUMN 3 (RIGHT): COVID PARADOX & 4 ANOMALY DETECTIVES ----------------
    top3a = add_dark_card(ax, 0.683, 0.514, 0.305, 0.352,
                          title='6. DISCOVERY 2: Pandemic Quiet-Ocean Paradox',
                          title_bg='#0369A1', edge='#38BDF8')
    wb3 = FancyBboxPatch((0.691, 0.574), 0.289, 0.244, boxstyle='round,pad=0.002,rounding_size=0.006',
                         facecolor='#FFFFFF', edgecolor='none', zorder=2)
    ax.add_patch(wb3)
    place_image(ax, FIG_DIR / 'covid_spring_paradox.png', 0.693, 0.576, 0.285, 0.240, zorder=3)
    ax.text(0.692, 0.566,
            'Spring 2020 weekend ships fell -27% (-40% vs 2021) & 63 Hz dropped 1.9 dB,\n'
            'YET total dB stayed flat because windier 2020 weather raised 4 kHz noise!',
            color='#F8FAFC', fontsize=12.4, fontweight='bold', va='top', ha='left', linespacing=1.32, zorder=3)

    top3b = add_dark_card(ax, 0.683, 0.072, 0.305, 0.430,
                          title='7. DISCOVERY 3: Four Anomalies + Audio Forensics',
                          title_bg='#991B1B', edge='#F87171')
    wb4 = FancyBboxPatch((0.691, 0.174), 0.289, 0.282, boxstyle='round,pad=0.002,rounding_size=0.006',
                         facecolor='#FFFFFF', edgecolor='none', zorder=2)
    ax.add_patch(wb4)
    place_image(ax, FIG_DIR / 'four_anomaly_archetypes.png', 0.693, 0.176, 0.285, 0.278, zorder=3)
    ax.text(0.692, 0.165,
            '• Calm 20 kHz Blasts: 64/64 match AIS ships (99.95% LODO AUROC).\n'
            '• 2021-03-10 (Good): Sustained 402 Hz (+19 dB) hit SB01 & SB02 together!\n'
            '• 2019-02-04 (Good): Steady 1,678 Hz roar in calm wind (zero DC offset).\n'
            '• Oct 2, 2020 (Unverified): 6 Hz mooring strum + 387 Hz 558× burst.',
            color='#F8FAFC', fontsize=11.8, fontweight='bold', va='top', ha='left', linespacing=1.32, zorder=3)

    # ---------------- FOOTER ----------------
    ftr = FancyBboxPatch((0.012, 0.014), 0.976, 0.046,
                         boxstyle='round,pad=0.002,rounding_size=0.007',
                         facecolor='#071B36', edgecolor='#38BDF8', linewidth=1.6, zorder=2)
    ax.add_patch(ftr)
    ax.text(0.024, 0.044,
            'WHAT WE LEARNED & ETHICS:  (1) Zero animal detections ≠ animal absence (3.7× noise masking);  '
            '(2) Never overclaim Unverified anomalies like Oct 2 SB01_12;  '
            '(3) Failed baselines kept transparent (DBSCAN, Chronos).',
            color='#F8FAFC', fontsize=12.1, fontweight='bold', va='center', ha='left', zorder=3)
    ax.text(0.024, 0.023,
            'Sources: NOAA SanctSound SB01/SB02/SB03 & NDBC Buoys 44013/44098  |  '
            'Raw FLAC Audio + Cross-Site Verified  |  Generative AI used with instructor approval & fully verified.',
            color='#93C5FD', fontsize=11.0, va='center', ha='left', zorder=3)

    fig.savefig(OUT_PDF, format='pdf', dpi=150)
    fig.savefig(OUT_PNG, format='png', dpi=150)
    plt.close(fig)
    print(f'Saved Dark-Ocean Museum 3x2ft Poster: {OUT_PDF} and {OUT_PNG}')


if __name__ == '__main__':
    build_poster()
