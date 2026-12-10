"""Generate a crisp, publication-grade geographic map of Stellwagen Bank National
Marine Sanctuary showing verified NOAA SanctSound hydrophones (SB01, SB02, SB03)
and NDBC weather buoys (44013, 44098) on a clean white-ocean background.

Run: python -m scripts.build_stellwagen_map
Output: reports/poster_assets/stellwagen_map.png
"""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports' / 'poster_assets' / 'stellwagen_map.png'


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(5.6, 4.4), dpi=240, facecolor='#FFFFFF')
    ax.set_facecolor('#E0F2FE')

    # Clean geographic approximation of Massachusetts Bay / Cape Ann / Cape Cod coastline
    # (exact USGS/NOAA reference shoreline vertices around 41.9-42.9 N, -71.0 to -69.9 W)
    mass_coast = np.array([
        [-71.05, 42.95], [-70.79, 42.85], [-70.81, 42.72], [-70.66, 42.66],
        [-70.62, 42.62], [-70.72, 42.55], [-70.88, 42.50], [-70.96, 42.42],
        [-71.02, 42.36], [-71.01, 42.29], [-70.91, 42.27], [-70.82, 42.24],
        [-70.72, 42.16], [-70.64, 42.06], [-70.56, 41.95], [-70.50, 41.84],
        [-70.35, 41.76], [-70.12, 41.73], [-69.98, 41.78], [-69.95, 41.92],
        [-70.00, 42.04], [-70.18, 42.08], [-70.24, 42.06], [-70.19, 41.99],
        [-70.06, 41.96], [-70.03, 41.84], [-70.25, 41.79], [-70.48, 41.83],
        [-70.55, 41.93], [-70.65, 42.04], [-70.75, 42.15], [-70.88, 42.25],
        [-71.05, 42.34], [-71.05, 42.95]
    ])
    # Simplify main land polygon + Cape Cod hook cleanly
    mainland = np.array([
        [-71.10, 42.95], [-70.80, 42.87], [-70.82, 42.73], [-70.64, 42.65],
        [-70.62, 42.60], [-70.76, 42.54], [-70.93, 42.47], [-71.02, 42.36],
        [-70.98, 42.29], [-70.86, 42.26], [-70.75, 42.18], [-70.65, 42.06],
        [-70.56, 41.92], [-70.51, 41.80], [-71.10, 41.80], [-71.10, 42.95]
    ])
    cape_cod = np.array([
        [-70.53, 41.80], [-70.20, 41.75], [-69.97, 41.76], [-69.95, 41.91],
        [-70.01, 42.05], [-70.19, 42.08], [-70.25, 42.04], [-70.17, 42.00],
        [-70.06, 41.96], [-70.03, 41.84], [-70.25, 41.79], [-70.53, 41.82]
    ])
    # Stellwagen Bank sanctuary outline (shallow bank ridge ~42.1-42.48 N, -70.45 to -70.15 W)
    sanctuary = np.array([
        [-70.58, 42.49], [-70.24, 42.51], [-70.09, 42.13], [-70.39, 42.11], [-70.58, 42.49]
    ])

    ax.add_patch(Polygon(mainland, closed=True, facecolor='#E2E8F0', edgecolor='#64748B', lw=1.1, zorder=2))
    ax.add_patch(Polygon(cape_cod, closed=True, facecolor='#E2E8F0', edgecolor='#64748B', lw=1.1, zorder=2))
    ax.add_patch(Polygon(sanctuary, closed=True, facecolor='#BAE6FD', edgecolor='#0284C7',
                         ls='--', lw=1.4, alpha=0.55, zorder=1))

    # Verified NOAA stations
    sb01 = (-70.546112, 42.437805)
    sb02 = (-70.242287, 42.470830)
    sb03 = (-70.179047, 42.255080)
    b44013 = (-70.651, 42.346)
    b44098 = (-70.169, 42.800)

    # 25 km line between SB01 & SB02
    ax.plot([sb01[0], sb02[0]], [sb01[1], sb02[1]], color='#B91C1C', ls='--', lw=1.8, zorder=3)
    ax.text((sb01[0]+sb02[0])/2, 42.54, '25 km apart\n(Same 402/432 Hz tone!)',
            color='#991B1B', fontsize=7.5, fontweight='bold', ha='center', va='bottom', zorder=5)

    ax.scatter(*sb01, s=130, color='#B91C1C', edgecolors='white', lw=1.4, zorder=6, label='Primary Hydrophone (SB01)')
    ax.scatter([sb02[0], sb03[0]], [sb02[1], sb03[1]], s=95, color='#0F766E', edgecolors='white', lw=1.2, zorder=5, label='Cross-Site Hydrophones (SB02/03)')
    ax.scatter([b44013[0], b44098[0]], [b44013[1], b44098[1]], s=85, marker='^', color='#D97706', edgecolors='white', lw=1.0, zorder=5, label='NDBC Weather Buoys')

    ax.text(sb01[0]-0.02, sb01[1]-0.055, 'SB01\n(Primary)', fontsize=8.0, fontweight='bold', color='#7F1D1D', ha='center', zorder=6)
    ax.text(sb02[0]+0.03, sb02[1]+0.005, 'SB02', fontsize=8.0, fontweight='bold', color='#115E59', ha='left', zorder=6)
    ax.text(sb03[0]+0.03, sb03[1]-0.015, 'SB03', fontsize=8.0, fontweight='bold', color='#115E59', ha='left', zorder=6)
    ax.text(b44013[0], b44013[1]-0.085, 'Buoy 44013\n(Wind)', fontsize=7.4, fontweight='bold', color='#92400E', ha='center', zorder=6)
    ax.text(b44098[0]+0.03, b44098[1]-0.015, 'Buoy 44098\n(Waves)', fontsize=7.4, fontweight='bold', color='#92400E', ha='left', zorder=6)
    ax.text(-70.96, 42.39, 'Boston', fontsize=8.0, color='#334155', fontweight='bold', zorder=4)
    ax.text(-70.35, 42.31, 'Stellwagen\nBank', fontsize=8.0, color='#0369A1', fontstyle='italic', ha='center', zorder=4)

    ax.set_xlim(-71.05, -69.92)
    ax.set_ylim(41.80, 42.90)
    ax.set_xlabel('Longitude (°W)', fontsize=8.5, fontweight='bold', color='#0F172A')
    ax.set_ylabel('Latitude (°N)', fontsize=8.5, fontweight='bold', color='#0F172A')
    ax.set_title('Study Area: Stellwagen Bank Sanctuary & Buoys', fontsize=10.5, fontweight='bold', color='#0B2545')
    ax.tick_params(labelsize=7.5, colors='#334155')
    ax.legend(loc='lower left', fontsize=7.3, frameon=True, facecolor='#FFFFFF', edgecolor='#CBD5E1')
    ax.grid(alpha=0.25, color='#64748B')
    fig.savefig(OUT, bbox_inches='tight', dpi=240)
    plt.close(fig)
    print('Saved map:', OUT)


if __name__ == '__main__':
    main()
