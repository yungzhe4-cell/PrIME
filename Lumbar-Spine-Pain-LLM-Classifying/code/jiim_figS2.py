"""Online Resource 1 Figure S2: change in kappa relative to zero-shot prompting. Reads supplement/figS2_values.csv
(written by jiim_trend.py)."""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

MODELS = ['mistral-7b', 'llama3-8b', 'mixtral-8x7b', 'llama3.1-70b', 'mistral-large2', 'llama3.1-405b', 'openai-gpt-4.1']
SMALL = {'mistral-7b', 'llama3-8b', 'mixtral-8x7b'}
F = ['PG', 'SIDE', 'LEVEL', 'NR', 'DB']
FLAB = {'PG': 'Pain generator', 'SIDE': 'Side', 'LEVEL': 'Level', 'NR': 'Nerve root', 'DB': 'Disc/bone'}
COL = {'cot': '#37a985', 'heuristic': '#c1914e'}
LIGHT = {'cot': '#c9e8dc', 'heuristic': '#ecdcc6'}
MUTED, INK = '#5f5f5b', '#1f1f1d'

V = pd.read_csv('supplement/figS2_values.csv')
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.labelsize': 9, 'xtick.labelsize': 8, 'ytick.labelsize': 8,
                     'axes.edgecolor': '#8a8a86', 'legend.frameon': False, 'savefig.dpi': 300})
# Methods: FigS2.tiff
# 1. kappa for each model and strategy is the mean of kappa with Reader 1 and with Reader 2 on first-listed labels (n = 240).
# 2. Each dot is one model's change in kappa from zero-shot to CoT or heuristic prompting; bars are the mean over the 7 models.
# 3. Numbers above each group: models whose kappa rose; nerve root scored with blank = not sure and "nerve" = disagreement.
fig, ax = plt.subplots(figsize=(7.5, 3.2))
fig.subplots_adjust(left=0.08, right=0.99, top=0.74, bottom=0.2)
for i, f in enumerate(F):
    for k, st in enumerate(('cot', 'heuristic')):
        c = i + (k - 0.5) * 0.36
        d = V[(V.field == f) & (V.strategy == st)].set_index('model').loc[MODELS].dkappa.values
        ax.bar(c, d.mean(), width=0.3, color=LIGHT[st], zorder=1)
        xs = c + np.linspace(-0.11, 0.11, 7)
        for xx, yy, m in zip(xs, d, MODELS):
            ax.scatter([xx], [yy], s=26, facecolor='white' if m in SMALL else COL[st], edgecolor=COL[st], linewidth=1.3, zorder=3)
        ax.text(c, 1.02, f'{int((d > 0).sum())}/7', transform=ax.get_xaxis_transform(), ha='center', va='bottom',
                fontsize=8, fontweight='bold', color=COL[st])
ax.text(-0.75, 1.02, 'Improved:', transform=ax.get_xaxis_transform(), ha='left', va='bottom', fontsize=7, color=MUTED)
ax.axhline(0, color=INK, lw=1.1, zorder=2)
ax.set_xticks(range(5)); ax.set_xticklabels([FLAB[f] for f in F]); ax.tick_params(axis='x', length=0)
ax.set_xlim(-0.75, 4.6); ax.set_ylim(-0.72, 0.66)
ax.set_yticks(np.arange(-0.6, 0.61, 0.2)); ax.set_yticklabels([f'{t:.1f}'.replace('-', '−') for t in np.arange(-0.6, 0.61, 0.2)])
ax.set_ylabel('Δκ vs zero-shot')
ax.yaxis.grid(True, color='#e8e7e3', lw=0.6); ax.set_axisbelow(True)
for s in ('top', 'right'):
    ax.spines[s].set_visible(False)
h = [Patch(facecolor=LIGHT['cot'], edgecolor=COL['cot'], label='CoT (bar = mean)'),
     Patch(facecolor=LIGHT['heuristic'], edgecolor=COL['heuristic'], label='Heuristic (bar = mean)'),
     Line2D([], [], ls='', marker='o', markerfacecolor='white', markeredgecolor=MUTED, markeredgewidth=1.3, markersize=6, label='Open marker = ≤13B active')]
fig.legend(handles=h, loc='upper right', ncol=3, bbox_to_anchor=(0.995, 1.0))
fig.text(0.08, 0.86, 'Change in agreement with readers relative to zero-shot prompting', fontweight='bold', fontsize=9)
fig.text(0.08, 0.01, 'Each dot = one model, ordered by size within each group. Δκ = κ(strategy) − κ(zero-shot), κ = mean agreement with '
         'Reader 1 and Reader 2.', fontsize=7, color=MUTED)
fig.savefig('supplement/FigS2.png'); fig.savefig('supplement/FigS2.tiff', pil_kwargs={'compression': 'tiff_lzw'})
F_S2 = fig
