"""Online Resource 1 Tables S5 (strategy and size effects), S8 (Gwet AC1), S10 (each cell vs interreader κ)
and S11 (κ on valid outputs only), and the values behind Figure S2. Uses jiim_scoring.py."""
import itertools
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
import jiim_scoring as J

B = 10000
ACTIVE = {'mistral-7b': 7, 'llama3-8b': 8, 'mixtral-8x7b': 13, 'llama3.1-70b': 70, 'mistral-large2': 123, 'llama3.1-405b': 405}
FAMILY = {'mistral-7b': 'Mistral', 'mixtral-8x7b': 'Mistral', 'mistral-large2': 'Mistral',
          'llama3-8b': 'Llama', 'llama3.1-70b': 'Llama', 'llama3.1-405b': 'Llama'}
OW = list(ACTIVE)
TIERS = {'Small': ['mistral-7b', 'llama3-8b', 'mixtral-8x7b'], 'Medium': ['llama3.1-70b', 'mistral-large2'],
         'Large': ['llama3.1-405b', 'openai-gpt-4.1']}

acc, first, sets, G = J.load()
n = len(acc)
IDX = np.random.default_rng(42).integers(0, n, size=(B, n))
W = np.stack([np.bincount(r, minlength=n) for r in IDX]).astype(float)


def onehot(x, cats):
    i = {c: j for j, c in enumerate(cats)}
    O = np.zeros((len(x), len(cats)))
    O[np.arange(len(x)), [i[v] for v in x]] = 1
    return O


def boot_kappa(a, b):
    """point estimate and B bootstrap replicates of Cohen kappa (same resamples for every call)."""
    a, b = list(a), list(b)
    cats = sorted(set(a) | set(b))
    A, Bm = onehot(a, cats), onehot(b, cats)
    po = W @ (A * Bm).sum(1) / n
    pe = ((W @ A / n) * (W @ Bm / n)).sum(1)
    with np.errstate(invalid='ignore', divide='ignore'):
        rep = (po - pe) / (1 - pe)
    return J.kappa(a, b), rep


def ac1(a, b):
    a, b = np.asarray(a, dtype=object), np.asarray(b, dtype=object)
    cats = sorted(set(a) | set(b)); K = len(cats)
    pa = np.mean(a == b)
    pi = np.array([(np.mean(a == c) + np.mean(b == c)) / 2 for c in cats])
    pe = (pi * (1 - pi)).sum() / (K - 1) if K > 1 else 0
    return (pa - pe) / (1 - pe)


def holm(p):
    p = np.asarray(p, float); m = len(p); o = np.argsort(p); adj = np.empty(m); run = 0
    for r, i in enumerate(o):
        run = max(run, (m - r) * p[i]); adj[i] = min(1.0, run)
    return adj


def pboot(rep):
    rep = rep[~np.isnan(rep)]
    return min(1.0, 2 * min((rep <= 0).mean(), (rep >= 0).mean()))


def ci(rep):
    return np.nanpercentile(rep, [2.5, 97.5])


# ---------------- kappa (mean of the two readers) for every model x strategy x field, with replicates
K, KR = {}, {}
for m in J.MODELS:
    for st in J.STRATS:
        g = G[(m, st)]
        for f in J.F:
            x = g[J.SRC[f]].map(J.FN[f]).values
            k1, r1 = boot_kappa(x, first['YC'][f].values)
            k2, r2 = boot_kappa(x, first['FR'][f].values)
            K[(m, st, f)] = (k1 + k2) / 2
            KR[(m, st, f)] = (r1 + r2) / 2
IR, IRR = {}, {}
for f in J.F:
    IR[f], IRR[f] = boot_kappa(first['YC'][f].values, first['FR'][f].values)

# ---------------- Table S5
rows = []
for contrast in ('cot', 'heuristic'):
    est = {f: np.mean([K[(m, contrast, f)] - K[(m, 'zero-shot', f)] for m in J.MODELS]) for f in J.F}
    rep = {f: np.mean([KR[(m, contrast, f)] - KR[(m, 'zero-shot', f)] for m in J.MODELS], axis=0) for f in J.F}
    ph = holm([pboot(rep[f]) for f in J.F])
    for i, f in enumerate(J.F):
        lo, hi = ci(rep[f])
        rows.append(dict(row=f'{contrast} minus zero-shot', field=f, est=est[f], lo=lo, hi=hi, p_holm=ph[i],
                         improved=sum(K[(m, contrast, f)] > K[(m, 'zero-shot', f)] for m in J.MODELS)))

x = np.log10([ACTIVE[m] for m in OW])
fam = np.array([1.0 if FAMILY[m] == 'Mistral' else 0.0 for m in OW])


def slopes(y):
    """y: (6,) or (6, B). returns within-family (family fixed effect), Llama, Mistral, pooled slopes."""
    y = np.asarray(y)
    X_fe = np.column_stack([np.ones(6), fam, x])
    X_p = np.column_stack([np.ones(6), x])
    out = {}
    out['within'] = np.linalg.lstsq(X_fe, y, rcond=None)[0][2]
    out['pooled'] = np.linalg.lstsq(X_p, y, rcond=None)[0][1]
    for name, msk in (('Llama', fam == 0), ('Mistral', fam == 1)):
        Xf = np.column_stack([np.ones(msk.sum()), x[msk]])
        out[name] = np.linalg.lstsq(Xf, y[msk], rcond=None)[0][1]
    return out


def perm_p(xv, yv):
    r0 = spearmanr(xv, yv).statistic
    rs = [spearmanr(xv, [yv[i] for i in p]).statistic for p in itertools.permutations(range(len(yv)))]
    return r0, np.mean(np.abs(rs) >= abs(r0) - 1e-12)


ph_within = []
tmp = []
for f in J.F:
    y = np.array([np.mean([K[(m, st, f)] for st in J.STRATS]) for m in OW])
    yr = np.array([np.mean([KR[(m, st, f)] for st in J.STRATS], axis=0) for m in OW])
    est, rep = slopes(y), slopes(yr)
    rho, p = perm_p([ACTIVE[m] for m in OW], y)
    tmp.append((f, est, rep, rho, p))
    ph_within.append(pboot(rep['within']))
ph_within = holm(ph_within)
for i, (f, est, rep, rho, p) in enumerate(tmp):
    for k in ('within', 'Llama', 'Mistral', 'pooled'):
        lo, hi = ci(rep[k])
        rows.append(dict(row=f'slope {k}', field=f, est=est[k], lo=lo, hi=hi, p_holm=ph_within[i] if k == 'within' else np.nan))
    rows.append(dict(row='spearman', field=f, est=rho, p_exact=p))

tier = {}
for t, ms in TIERS.items():
    for f in J.F:
        est = np.mean([np.mean([K[(m, st, f)] for st in J.STRATS]) for m in ms]) - IR[f]
        rep = np.mean([np.mean([KR[(m, st, f)] for st in J.STRATS], axis=0) for m in ms], axis=0) - IRR[f]
        tier[(t, f)] = (est, rep)
ph_large = holm([pboot(tier[('Large', f)][1]) for f in J.F])
for t in TIERS:
    for i, f in enumerate(J.F):
        est, rep = tier[(t, f)]
        lo, hi = ci(rep)
        rows.append(dict(row=f'tier {t}', field=f, est=est, lo=lo, hi=hi, p_holm=ph_large[i] if t == 'Large' else np.nan))
S5 = pd.DataFrame(rows)

# ---------------- Figure S2 values
S2fig = pd.DataFrame([dict(model=m, strategy=st, field=f, dkappa=K[(m, st, f)] - K[(m, 'zero-shot', f)])
                      for st in ('cot', 'heuristic') for m in J.MODELS for f in J.F])

# ---------------- Table S8 (Gwet AC1)
rng2 = np.random.default_rng(42)
IDX2 = rng2.integers(0, n, size=(2000, n))
rows8 = []
for f in J.F:
    a, b = first['YC'][f].values, first['FR'][f].values
    ir = ac1(a, b); rep = [ac1(a[i], b[i]) for i in IDX2]
    cond = {(m, st): np.mean([ac1(G[(m, st)][J.SRC[f]].map(J.FN[f]).values, first[r][f].values) for r in ('YC', 'FR')])
            for m in J.MODELS for st in J.STRATS}
    kk = [K[(m, st, f)] for (m, st) in cond]
    rows8.append(dict(field=f, interreader_kappa=IR[f], interreader_ac1=ir, ac1_lo=np.percentile(rep, 2.5), ac1_hi=np.percentile(rep, 97.5),
                      n_kappa_ge=sum(K[(m, st, f)] >= IR[f] for (m, st) in cond), n_ac1_ge=sum(v >= ir for v in cond.values()),
                      best_ac1=max(cond.values()), rho_kappa_ac1=spearmanr(kk, list(cond.values())).statistic))
S8 = pd.DataFrame(rows8)

# ---------------- Table S10: each cell vs interreader kappa (paired bootstrap, Holm over 105)
rows10 = []
for st in J.STRATS:
    for m in J.MODELS:
        for f in J.F:
            g = G[(m, st)]; xv = g[J.SRC[f]].map(J.FN[f]).values
            k1, k2 = J.kappa(xv, first['YC'][f].values), J.kappa(xv, first['FR'][f].values)
            d = KR[(m, st, f)] - IRR[f]
            lo, hi = ci(d)
            rows10.append(dict(model=m, strategy=st, field=f, kappa=K[(m, st, f)], delta=K[(m, st, f)] - IR[f], lo=lo, hi=hi,
                               p=pboot(d), at_or_above=K[(m, st, f)] >= IR[f], both_readers=(k1 >= IR[f]) and (k2 >= IR[f])))
S10 = pd.DataFrame(rows10); S10['p_holm'] = holm(S10.p.values)

# ---------------- Table S11: kappa on valid outputs only
VALID = {'PG': {'SUB', 'FOR', 'CAN', 'SPONDY', 'FACET', 'DDD', 'HERN'}, 'SIDE': {'R', 'L', 'MID'},
         'LEVEL': {'L1-2', 'L2-3', 'L3-4', 'L4-5', 'L5-S1', 'NS'}, 'NR': {'L1', 'L2', 'L3', 'L4', 'L5', 'S1', 'S2', 'NS'},
         'DB': {'DISC', 'BONE', 'DOB'}}
rows11 = []
for st in J.STRATS:
    for m in J.MODELS:
        for f in J.F:
            xv = G[(m, st)][J.SRC[f]].map(J.FN[f]).values
            v = np.isin(xv, list(VALID[f]))
            nv = int(v.sum())
            if nv >= 10:
                kv = np.mean([J.kappa(xv[v], first[r][f].values[v]) for r in ('YC', 'FR')])
                ir = J.kappa(first['YC'][f].values[v], first['FR'][f].values[v])
            else:
                kv = ir = np.nan
            rows11.append(dict(model=m, strategy=st, field=f, n_valid=nv, kappa_all=K[(m, st, f)], kappa_valid=kv, interreader_same_cases=ir))
S11 = pd.DataFrame(rows11)
