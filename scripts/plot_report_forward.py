"""Make a readable report figure from Jacob's forward-validation summary."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'reports' / 'final_figures'
df = pd.read_csv(BASE / 'results' / 'forward_validation' / 'split_summary.csv')
shape = df[df.representation == 'shape'].sort_values('cutoff')
level = df[df.representation == 'level'].sort_values('cutoff')
fig, ax = plt.subplots(figsize=(8, 4.8))
y = np.arange(len(shape))
ax.barh(y - 0.18, shape.spearman_current_vs_forward, height=0.35, label='Shape-only', color='#167f86')
ax.barh(y + 0.18, level.spearman_current_vs_forward, height=0.35, label='Level-sensitive', color='#5368a6')
for i, (_, row) in enumerate(shape.iterrows()):
    ax.text(row.spearman_current_vs_forward + .008, i-.18, f"{row.spearman_current_vs_forward:.3f}", va='center', fontsize=9)
for i, (_, row) in enumerate(level.iterrows()):
    ax.text(row.spearman_current_vs_forward + .008, i+.18, f"{row.spearman_current_vs_forward:.3f}", va='center', fontsize=9)
ax.set_yticks(y, [f"{row.cutoff}  (n={row.test_days})" for row in shape.itertuples()])
ax.invert_yaxis()
ax.set(xlim=(0, 1.12), xlabel='Spearman rank agreement', ylabel='Test period starts', title='Do unusual-day rankings hold without future data?')
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.19), ncol=2, frameon=False)
fig.tight_layout()
fig.savefig(BASE / 'forward_rank_agreement.png', dpi=200)
plt.close(fig)
