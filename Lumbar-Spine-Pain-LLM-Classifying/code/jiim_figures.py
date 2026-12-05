"""Figures 2, 3 and 4 and Online Resource 1 Figure S1 for the JIIM lumbar LLM agreement study.

Run from the folder holding jiim_scoring.py. Inputs: the benchmark workbook (model outputs,
Readers 1 and 2) and the Reader 3 workbook (questionnaire-only reads of one specialist),
paths in jiim_scoring.py and READER3_CR below. Writes Fig2.tiff, Fig3.tiff, Fig4.tiff, FigS1.tiff
(300 dpi) and the values behind them as CSV.
"""
import os
import re
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from scipy.stats import spearmanr
import jiim_scoring as J

READER3_CR = os.environ.get('LUMBAR_LLM_READER3', 'data/reader3_clinical_readouts.xlsx')
SCOL = {'zero-shot': '#4b79b7', 'cot': '#37a985', 'heuristic': '#c1914e'}
BAND, INK, MUTED = '#d9d8d4', '#1f1f1d', '#5f5f5b'
SMALL = {'mistral-7b', 'llama3-8b', 'mixtral-8x7b'}               # <=13B active parameters
ACTIVE = {'mistral-7b': 7, 'llama3-8b': 8, 'mixtral-8x7b': 13, 'llama3.1-70b': 70, 'mistral-large2': 123, 'llama3.1-405b': 405}
FTICK = {'PG': 'Pain\ngenerator', 'SIDE': 'Side', 'LEVEL': 'Level', 'NR': 'Nerve\nroot', 'DB': 'Disc/\nbone'}
B = 10000
FTICK2 = {'PG': 'Pain\ngen.', 'SIDE': 'Side', 'LEVEL': 'Level', 'NR': 'Nerve\nroot', 'DB': 'Disc/\nbone'}
rng = np.random.default_rng(42)


# ----------------------------------------------------------------- data
acc, first, sets, G = J.load()
keys = [(m, st) for st in J.STRATS for m in J.MODELS]
rows = []
for k in keys:
    g = G[k]
    for f in J.F:
        fl = g[J.SRC[f]].map(J.FN[f]).values
        ms = [J.model_set(f, x) for x in g[J.SRC[f]]]
        k1, k2 = J.kappa(fl, first['YC'][f].values), J.kappa(fl, first['FR'][f].values)
        rows.append(dict(model=k[0], strategy=k[1], field=f, kappa=(k1 + k2) / 2, kappa_R1=k1, kappa_R2=k2,
                         alpha=np.mean([J.kalpha(ms, list(sets[r][f])) for r in ('YC', 'FR')]),
                         anymatch=np.mean([J.anymatch(ms, list(sets[r][f])) for r in ('YC', 'FR')])))
CM = pd.DataFrame(rows)

IDX = rng.integers(0, 240, size=(B, 240))
READ = {}
CONST = {}
for f in J.F:
    a, b = first['YC'][f].values, first['FR'][f].values
    SA, SB = list(sets['YC'][f]), list(sets['FR'][f])
    kb = [J.kappa(a[i], b[i]) for i in IDX]
    ab = [J.kalpha([SA[j] for j in i], [SB[j] for j in i]) for i in IDX]
    mb = [J.anymatch([SA[j] for j in i], [SB[j] for j in i]) for i in IDX]
    READ[f] = {'kappa': (J.kappa(a, b), *np.percentile(kb, [2.5, 97.5])),
               'alpha': (J.kalpha(SA, SB), *np.percentile(ab, [2.5, 97.5])),
               'anymatch': (J.anymatch(SA, SB), *np.percentile(mb, [2.5, 97.5]))}
    labs = set().union(*SA, *SB)                     # best single constant answer ("not sure" allowed)
    CONST[f] = max(100 * np.mean([np.mean([L in S for S in sets[r][f]]) for r in ('YC', 'FR')]) for L in labs)

# Reader 3: one specialist's questionnaire-only reads ("or" = first-listed plus alternate)
d = pd.read_excel(READER3_CR, 'Clinical Readouts ', header=None)
assert str(d.iat[1, 81]).strip() == 'Radiologist Question only'
body = d.iloc[2:]
r3 = pd.DataFrame({'ACC': body[0].values, 'PG': body[82].values, 'LEVEL': body[83].values,
                   'SIDE': body[84].values, 'NR': body[85].values, 'DB': body[86].values})
r3 = r3[r3.ACC.astype(str).str.match(r'^E\d+')].drop_duplicates('ACC').set_index('ACC')
r3 = r3.loc[[a for a in acc if a in r3.index]]
r3 = r3[r3[J.F].map(lambda v: bool(J.s(v))).any(axis=1)]
R3 = []
for f in J.F:
    fl, S3, keep = [], [], []
    for a in r3.index:
        parts = [p.strip() for p in re.split(r'\s+or\s+', J.s(r3.loc[a, f]), flags=re.I) if p.strip()]
        c0 = J.FN[f](parts[0] if parts else '')
        S = {c0}
        for p in parts[1:]:
            S |= J.multi(f, p)
        if len(S) > 1:
            S -= {'NS'}
        if c0 != 'NONRESP':
            fl.append(c0); S3.append(frozenset(S)); keep.append(acc.index(a))
    for r, lab in (('YC', 'Reader 1 vs Reader 3'), ('FR', 'Reader 2 vs Reader 3')):
        R3.append(dict(row=lab, field=f, n=len(fl), kappa=J.kappa(first[r][f].values[keep], fl),
                       alpha=J.kalpha(list(sets[r][f].iloc[keep]), S3), anymatch=J.anymatch(list(sets[r][f].iloc[keep]), S3)))
R3 = pd.DataFrame(R3)

CM.round(4).to_csv('fig_values_model_cells.csv', index=False)
pd.DataFrame([dict(field=f, metric=m, value=v[0], lo=v[1], hi=v[2]) for f in J.F for m, v in READ[f].items()]
             ).round(4).to_csv('fig_values_readers.csv', index=False)
R3.round(4).to_csv('fig_values_reader3.csv', index=False)
print('readers:', {f: {m: round(v[0], 3) for m, v in READ[f].items()} for f in J.F})
print('constant answer any-match:', {f: round(v, 1) for f, v in CONST.items()})


# ----------------------------------------------------------------- style
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.titlesize': 9, 'axes.labelsize': 9,
                     'xtick.labelsize': 8, 'ytick.labelsize': 8, 'legend.fontsize': 8, 'axes.edgecolor': '#8a8a86',
                     'axes.linewidth': 0.8, 'xtick.color': '#3d3d3a', 'ytick.color': '#3d3d3a', 'text.color': INK,
                     'axes.labelcolor': INK, 'legend.frameon': False, 'savefig.dpi': 300})


def marker(ax, x, y, m, st, size=34, mk='o', z=3):
    open_ = m in SMALL
    ax.scatter([x], [y], s=size, marker=mk, facecolor='white' if open_ else SCOL[st],
               edgecolor=SCOL[st], linewidth=1.4, zorder=z)


def open_spines(ax):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)


# ----------------------------------------------------------------- Figure 2
# Methods: Fig2.tiff
# 1. Each dot is one model under one prompting strategy: its agreement with Reader 1 and with Reader 2, averaged.
# 2. A: Cohen kappa on first-listed labels; B: Krippendorff alpha with MASI distance on label sets; C: share of cases where the label sets share any label.
# 3. Model answers outside the label set count as disagreement; a blank nerve root counts as not sure and the echo "nerve" as disagreement.
# 4. Black line: Reader 1 vs Reader 2; gray band: its 95% CI from 10 000 case-level bootstrap resamples.
# 5. Red dashed line (C): any-match of the best single constant answer for every case.
fig, axes = plt.subplots(1, 3, figsize=(7.5, 3.8), gridspec_kw={'wspace': 0.22, 'left': 0.065, 'right': 0.995, 'top': 0.78, 'bottom': 0.24})
offs = {st: (i - 1) * 0.27 for i, st in enumerate(J.STRATS)}
mo = {m: (j - 3) * 0.032 for j, m in enumerate(J.MODELS)}
for ax, (met, title) in zip(axes, [('kappa', 'A  Cohen\'s κ'), ('alpha', 'B  Krippendorff\'s α (MASI)'), ('anymatch', 'C  Any-match (%)')]):
    for i, f in enumerate(J.F):
        v, lo, hi = READ[f][met]
        ax.add_patch(Rectangle((i - 0.45, lo), 0.9, hi - lo, color=BAND, lw=0, zorder=1))
        ax.plot([i - 0.45, i + 0.45], [v, v], color='black', lw=1.6, zorder=2)
        if met == 'anymatch':
            ax.plot([i - 0.45, i + 0.45], [CONST[f]] * 2, color='#b2182b', lw=1.1, ls=(0, (3, 2)), zorder=2)
        for st in J.STRATS:
            for m in J.MODELS:
                y = CM[(CM.model == m) & (CM.strategy == st) & (CM.field == f)][met].iloc[0]
                marker(ax, i + offs[st] + mo[m], y, m, st, size=26)
    ax.set_xticks(range(5)); ax.set_xticklabels([FTICK2[f] for f in J.F], fontsize=7); ax.tick_params(axis='x', length=0)
    ax.set_xlim(-0.55, 4.55)
    if met == 'anymatch':
        ax.set_ylim(0, 102); ax.set_yticks([0, 25, 50, 75, 100])
    else:
        ax.set_ylim(-0.62, 1.03); ax.set_yticks(np.arange(-0.6, 1.01, 0.2)); ax.set_yticklabels([f'{t:.1f}'.replace('-', '−') for t in np.arange(-0.6, 1.01, 0.2)])
        ax.axhline(0, color='#8a8a86', lw=0.8, zorder=0)
    ax.yaxis.grid(True, color='#e8e7e3', lw=0.6); ax.set_axisbelow(True)
    ax.set_title(title, loc='left', fontweight='bold')
    open_spines(ax)
h = [Line2D([], [], marker='o', ls='', color=SCOL[s], markersize=6, label=J.SNAME[s]) for s in J.STRATS]
h += [Line2D([], [], marker='o', ls='', markerfacecolor='white', markeredgecolor=MUTED, markeredgewidth=1.4, markersize=6, label='Open marker = ≤13B active'),
      Line2D([], [], color='black', lw=1.6, label='Reader 1 vs Reader 2'), Patch(color=BAND, label='Reader 95% CI'),
      Line2D([], [], color='#b2182b', lw=1.1, ls=(0, (3, 2)), label='Constant answer (C only)')]
fig.legend(handles=h, loc='upper left', ncol=4, bbox_to_anchor=(0.06, 1.0), handletextpad=0.4, columnspacing=1.2)
fig.text(0.065, 0.01, 'Each dot = one model under one prompting strategy, ordered left→right by size (Mistral-7B, Llama3-8B, Mixtral-8×7B,\n'
         'Llama3.1-70B, Mistral-Large2, Llama3.1-405B, GPT-4.1); value = mean agreement with Reader 1 and Reader 2 (n = 240).',
         fontsize=7, color=MUTED)
fig.savefig('Fig2.png'); fig.savefig('Fig2.tiff', pil_kwargs={'compression': 'tiff_lzw'})
F2 = fig

# ----------------------------------------------------------------- Figure 3
# Methods: Fig3.tiff
# 1. Radius is Cohen kappa between the model and each reader on first-listed labels, averaged over Readers 1 and 2 (n = 240).
# 2. One polygon per prompting strategy; negative kappa is drawn at 0.
# 3. Gray dashed polygon: kappa between Reader 1 and Reader 2 for each field.
fig = plt.figure(figsize=(7.5, 6.0))
ang = np.linspace(0, 2 * np.pi, 6)[:-1] + np.pi / 2
order = ['PG', 'SIDE', 'LEVEL', 'NR', 'DB']
ang = np.mod(np.pi / 2 - np.arange(5) * 2 * np.pi / 5, 2 * np.pi)
TITLE3 = {'mixtral-8x7b': 'Mixtral-8×7B\n(13B active)', 'mistral-large2': 'Mistral-Large2\n(123B)'}
for i, m in enumerate(J.MODELS):
    ax = fig.add_subplot(2, 4, i + 1, projection='polar')
    ax.set_xlim(0, 2 * np.pi)
    ring = [READ[f]['kappa'][0] for f in order]
    A = np.r_[ang, ang[0]]
    ax.fill(A, ring + ring[:1], color='#e8e7e3', zorder=1)
    ax.plot(A, ring + ring[:1], color='black', lw=1.2, ls=(0, (3, 2)), zorder=2)
    for st in J.STRATS:
        v = [max(0, CM[(CM.model == m) & (CM.strategy == st) & (CM.field == f)].kappa.iloc[0]) for f in order]
        ax.plot(A, v + v[:1], color=SCOL[st], lw=1.8, zorder=3)
        ax.scatter(ang, v, s=14, color=SCOL[st], edgecolor='white', linewidth=0.6, zorder=4)
    ax.set_ylim(0, 1); ax.set_yticks([0.25, 0.5, 0.75, 1.0]); ax.set_yticklabels(['', '0.5', '', '1.0'], fontsize=7, color=MUTED)
    ax.set_rlabel_position(270)
    ax.set_xticks(ang); ax.set_xticklabels([FTICK[f] for f in order], fontsize=8)
    ax.tick_params(axis='x', pad=-1)
    ax.grid(color='#dcdcd8', lw=0.6); ax.spines['polar'].set_color('#b3b3b0')
    ax.set_title(TITLE3.get(m, J.MNAME[m]), fontweight='bold', pad=22)
h = [Line2D([], [], color=SCOL[s], lw=1.8, marker='o', markersize=4, label=J.SNAME[s]) for s in J.STRATS]
h += [Patch(facecolor='#e8e7e3', edgecolor='black', ls='--', label='Reader 1 vs Reader 2\n(inter-reader ceiling)')]
fig.legend(handles=h, loc='center', bbox_to_anchor=(0.86, 0.3))
fig.subplots_adjust(left=0.06, right=0.97, top=0.82, bottom=0.1, wspace=0.62, hspace=0.85)
fig.suptitle('Agreement With Specialist Readers by Model, Prompting Strategy, and Field (Cohen\'s κ)', x=0.03, y=0.985, ha='left', fontweight='bold', fontsize=9)
fig.text(0.03, 0.005, 'Radius = Cohen κ (rings at 0.25, 0.5, 0.75, 1.0; 0.5 and 1.0 labeled), mean of model vs Reader 1 and model vs Reader 2 (n = 240);\n'
         'negative values plotted at 0. Gray polygon = κ between Reader 1 and Reader 2 for each field (inter-reader ceiling).', fontsize=7, color=MUTED)
fig.savefig('Fig3.png'); fig.savefig('Fig3.tiff', pil_kwargs={'compression': 'tiff_lzw'})
F3 = fig

# ----------------------------------------------------------------- Figure 4
# Methods: Fig4.tiff
# 1. Cohen kappa (mean vs Readers 1 and 2, first-listed labels, n = 240) for each model and prompting strategy.
# 2. Open-weight models ordered by active parameter count (Mixtral-8x7B at 13B active); GPT-4.1, size undisclosed, shown apart.
# 3. rho: Spearman correlation of kappa with active parameter count across the 6 open-weight models, per strategy.
# 4. Black line and gray band: Reader 1 vs Reader 2 kappa with its bootstrap 95% CI.
fig, axs = plt.subplots(2, 3, figsize=(7.5, 6.0), gridspec_kw={'wspace': 0.12, 'hspace': 0.85, 'left': 0.09, 'right': 0.99, 'top': 0.92, 'bottom': 0.19})
OW = J.MODELS[:6]
xs = {m: i for i, m in enumerate(OW)}; xg = 7
RHO = {}
for n_, f in enumerate(J.F):
    ax = axs.flat[n_]
    v, lo, hi = READ[f]['kappa']
    ax.axhspan(lo, hi, color=BAND, lw=0, zorder=0); ax.axhline(v, color='black', lw=1.4, zorder=1)
    ax.axvline(6.3, color='#b3b3b0', lw=0.8, ls=':', zorder=0)
    for st in J.STRATS:
        y = [CM[(CM.model == m) & (CM.strategy == st) & (CM.field == f)].kappa.iloc[0] for m in OW]
        ax.plot(range(6), y, color=SCOL[st], lw=1.8, zorder=2)
        for m, yy in zip(OW, y):
            marker(ax, xs[m], yy, m, st, size=34)
        g = CM[(CM.model == 'openai-gpt-4.1') & (CM.strategy == st) & (CM.field == f)].kappa.iloc[0]
        ax.scatter([xg], [g], marker='D', s=26, color=SCOL[st], zorder=3, edgecolor='white', linewidth=0.5)
        RHO[(f, st)] = spearmanr([ACTIVE[m] for m in OW], y).statistic
    ax.set_xticks(list(range(6)) + [xg]); ax.set_xticklabels([J.MNAME[m] for m in OW] + ['GPT-4.1'], rotation=40, ha='right', rotation_mode='anchor', fontsize=7)
    ax.set_xlim(-0.5, 7.6); ax.set_ylim(-0.1, 1.02); ax.set_yticks(np.arange(0, 1.01, 0.2))
    ax.yaxis.grid(True, color='#e8e7e3', lw=0.6); ax.set_axisbelow(True)
    if n_ % 3:
        ax.set_yticklabels([])
    else:
        ax.set_ylabel('Cohen\'s κ (mean vs\nReaders 1 & 2)')
    open_spines(ax)
    ax.set_title(J.FLAB[f], fontweight='bold', loc='center', pad=24)
    ax.text(-0.5, 1.06, 'ρ', transform=ax.get_xaxis_transform(), fontsize=8, color=MUTED, va='bottom')
    for k_, st in enumerate(J.STRATS):
        ax.text(0.9 + 2.2 * k_, 1.06, f'{RHO[(f, st)]:.2f}'.replace('-', '−'), transform=ax.get_xaxis_transform(),
                color=SCOL[st], fontsize=8, fontweight='bold', ha='center', va='bottom')
axl = axs.flat[5]; axl.axis('off')
h = [Line2D([], [], color=SCOL[s], lw=1.8, marker='o', markersize=6, label=J.SNAME[s]) for s in J.STRATS]
h += [Line2D([], [], ls='', marker='o', markerfacecolor='white', markeredgecolor=MUTED, markeredgewidth=1.4, markersize=6, label='≤13B active parameters'),
      Line2D([], [], ls='', marker='D', color=MUTED, markersize=5, label='GPT-4.1 (size undisclosed)'),
      Line2D([], [], color='black', lw=1.4, label='Reader 1 vs Reader 2'), Patch(color=BAND, label='Reader 95% CI')]
axl.legend(handles=h, loc='center left', bbox_to_anchor=(0.0, 0.5))
fig.text(0.09, 0.005, 'Models ordered left to right by active parameter count (Mixtral-8×7B, 13B active). ρ = Spearman correlation\n'
         'of κ with parameter count across the 6 open-weight models, colored by strategy.', fontsize=7, color=MUTED)
fig.savefig('Fig4.png'); fig.savefig('Fig4.tiff', pil_kwargs={'compression': 'tiff_lzw'})
F4 = fig
pd.DataFrame([dict(field=J.FLAB[f], strategy=J.SNAME[s], rho=v) for (f, s), v in RHO.items()]).round(4).to_csv('fig_values_spearman.csv', index=False)

# ----------------------------------------------------------------- Figure S1
# Methods: FigS1.tiff
# 1. Reader rows: Reader 1 vs Reader 2 (n = 240) and each with Reader 3, one additional specialist (n = 59-61 by field).
# 2. Model rows: mean agreement with Reader 1 and Reader 2 (n = 240), by prompting strategy.
# 3. kappa on first-listed labels; alpha (MASI) and any-match on full label sets; invalid model answers count as disagreement.
# 4. Outlined cells: model value at or above Reader 1 vs Reader 2.
div = LinearSegmentedColormap.from_list('d', ['#b22a2a', '#e8a9a5', '#f2efea', '#9ec3ef', '#3f82d6', '#0f3f80'])
seq = LinearSegmentedColormap.from_list('s', ['#efefec', '#c9dcf2', '#6fa8e8', '#2a6fc4', '#0f3f80'])
NK = Normalize(-0.6, 1.0); NM = Normalize(0, 100)
rlabels = ['Reader 1 vs Reader 2', 'Reader 1 vs Reader 3', 'Reader 2 vs Reader 3']
fig = plt.figure(figsize=(7.5, 9.0))
gx = [0.185, 0.46, 0.735]; pw = 0.255; cw = pw / 5
ytop = 0.855; rh = 0.0262; gap = 0.022
ypos = {}
y = ytop
for lab in rlabels:
    ypos[('R', lab)] = y; y -= rh
for st in J.STRATS:
    y -= gap
    for m in J.MODELS:
        ypos[(st, m)] = y; y -= rh
ybottom = y
for pi, (met, title) in enumerate([('kappa', 'A  Cohen\'s κ'), ('alpha', 'B  Krippendorff\'s α (MASI)'), ('anymatch', 'C  Any-match (%)')]):
    cmap, nrm = (seq, NM) if met == 'anymatch' else (div, NK)
    x0 = gx[pi]
    fig.text(x0, ytop + 0.07, title, fontweight='bold', fontsize=9)
    for j, f in enumerate(J.F):
        fig.text(x0 + (j + 0.5) * cw, ytop + rh + 0.004, FTICK2[f], ha='center', va='bottom', fontsize=7)
    ref = {f: READ[f][met][0] for f in J.F}
    cells = []
    for lab in rlabels:
        for f in J.F:
            v = ref[f] if lab == rlabels[0] else R3[(R3.row == lab) & (R3.field == f)][met].iloc[0]
            cells.append((ypos[('R', lab)], f, v, False))
    for st in J.STRATS:
        for m in J.MODELS:
            for f in J.F:
                v = CM[(CM.model == m) & (CM.strategy == st) & (CM.field == f)][met].iloc[0]
                cells.append((ypos[(st, m)], f, v, v >= ref[f] - 1e-12))
    for yy, f, v, hit in cells:
        j = J.F.index(f)
        c = cmap(nrm(v))
        fig.patches.append(Rectangle((x0 + j * cw + 0.0015, yy + 0.0015), cw - 0.003, rh - 0.003, transform=fig.transFigure,
                                     facecolor=c, edgecolor='#1f1f1d' if hit else 'none', lw=1.6 if hit else 0))
        lum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
        txt = f'{v:.0f}' if met == 'anymatch' else f'{v:.2f}'.replace('-', '−')
        if txt in ('−0.00',):
            txt = '0.00'
        fig.text(x0 + (j + 0.5) * cw, yy + rh / 2, txt, ha='center', va='center', fontsize=7, color='white' if lum < 0.5 else INK)
    cax = fig.add_axes([x0 + 0.02, ybottom - 0.032, pw - 0.04, 0.008])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=nrm, cmap=cmap), cax=cax, orientation='horizontal')
    cb.set_ticks([0, 25, 50, 75, 100] if met == 'anymatch' else [-0.6, -0.3, 0, 0.5, 1.0])
    if met != 'anymatch':
        cb.set_ticklabels(['−0.6', '−0.3', '0', '0.5', '1.0'])
    cb.outline.set_visible(False); cax.tick_params(labelsize=7, length=2)
for lab in rlabels:
    fig.text(gx[0] - 0.01, ypos[('R', lab)] + rh / 2, lab, ha='right', va='center', fontsize=8, fontweight='bold' if lab == rlabels[0] else 'normal')
for st in J.STRATS:
    for m in J.MODELS:
        fig.text(gx[0] - 0.01, ypos[(st, m)] + rh / 2, J.MNAME[m], ha='right', va='center', fontsize=8)
    yt, yb = ypos[(st, J.MODELS[0])] + rh, ypos[(st, J.MODELS[-1])]
    fig.patches.append(Rectangle((0.008, yb + 0.002), 0.008, yt - yb - 0.004, transform=fig.transFigure, color=SCOL[st]))
    fig.text(0.024, (yt + yb) / 2, J.SNAME[st], rotation=90, va='center', ha='left', fontsize=8, fontweight='bold', color=SCOL[st])
fig.text(0.02, 0.982, 'Agreement Between LLM Outputs and Specialist Reference Labels, by Field', fontweight='bold', fontsize=9)
fig.text(0.02, 0.966, 'Model rows: mean agreement with Reader 1 and Reader 2 (n = 240). Outlined cells: model ≥ Reader 1 vs Reader 2.', fontsize=7, color=MUTED)
fig.text(0.02, ybottom - 0.085, 'κ: primary labels only. α (MASI): full label sets, partial credit for overlap. Any-match: % of cases where label sets share any label.\n'
         'Reader 3: one additional spine specialist (n = 59–61 by field). Off-vocabulary or missing answers count as disagreement.', fontsize=7, color=MUTED)
fig.savefig('FigS1.png', bbox_inches=None); fig.savefig('FigS1.tiff', bbox_inches=None, pil_kwargs={'compression': 'tiff_lzw'})
FS1 = fig
print('figures written')
