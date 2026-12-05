"""Scoring for the JIIM lumbar LLM agreement study (JDIM-S-26-06126, revision).

Loads the benchmark workbook, maps reader and model answers to the fixed label sets
of Online Resource 1 Table S1, and computes Cohen kappa (first-listed labels),
Krippendorff alpha with MASI distance (label sets) and any-match agreement.

Rules
- Nerve root: a blank answer means no root was named and counts as "not sure" (NS);
  the field-name echo "nerve" is a template echo and counts as disagreement.
- Reader label sets: first-listed plus alternate labels; when a reader gives "not sure"
  together with a named alternate, "not sure" is dropped from the set.
- Model label sets: nerve-root and level answers naming more than one root or segment
  are split into a set; any answer outside the label set (blank where not allowed,
  template echo, wrong field, off-vocabulary, prose, anatomically invalid) is one
  pooled "invalid" value, which never matches a reader label.
"""
import os
import re
import numpy as np
import pandas as pd

# Patient-derived inputs are not public (institutional policy); set these to local copies.
BENCH = os.environ.get('LUMBAR_LLM_BENCHMARK', 'data/benchmark_readers_and_model_outputs.xlsx')
READER3 = os.environ.get('LUMBAR_LLM_SURVEY', 'data/reader_survey_responses.xlsx')

F = ['PG', 'SIDE', 'LEVEL', 'NR', 'DB']
FLAB = {'PG': 'Pain generator', 'SIDE': 'Side', 'LEVEL': 'Level', 'NR': 'Nerve root', 'DB': 'Disc/bone'}
MODELS = ['mistral-7b', 'llama3-8b', 'mixtral-8x7b', 'llama3.1-70b', 'mistral-large2', 'llama3.1-405b', 'openai-gpt-4.1']
MNAME = {'mistral-7b': 'Mistral-7B', 'llama3-8b': 'Llama3-8B', 'mixtral-8x7b': 'Mixtral-8×7B', 'llama3.1-70b': 'Llama3.1-70B',
         'mistral-large2': 'Mistral-Large2', 'llama3.1-405b': 'Llama3.1-405B', 'openai-gpt-4.1': 'GPT-4.1'}
STRATS = ['zero-shot', 'cot', 'heuristic']
SNAME = {'zero-shot': 'Zero-shot', 'cot': 'CoT', 'heuristic': 'Heuristic'}
INV = {'NONRESP', 'ECHO', 'OFFVOCAB', 'PROSE', 'ANATINV', 'WRONGFIELD', 'NONSTRUCT'}
ECHO = {'pain_generator', '<pain_generator>', 'level', '<level>', 'side', '<side>', 'nerve', '<nerve>',
        'disc_or_bone_disease', '<disc_or_bone_disease>', 'pain generator', 'disc or bone disease'}


def s(x):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return ''
    x = str(x).strip()
    return '' if x in ('0', 'nan', 'None') else x


def pg(x):
    t = s(x).lower().strip(' "\'.*')
    if not t: return 'NONRESP'
    if t in ECHO: return 'ECHO'
    t2 = t.replace('no stenosis', '')
    if re.search(r'subarticular|lateral recess', t2): return 'SUB'
    if re.search(r'foramin|foramen', t2): return 'FOR'
    if 'stenosis' in t2: return 'CAN'
    if re.search(r'spondylolysis|pars', t): return 'SPONDY'
    if re.search(r'facet|z-joint|zygapophys', t): return 'FACET'
    if re.search(r'marrow|modic|degenerative disc|\bddd\b|disc degeneration', t): return 'DDD'
    if re.search(r'herniat|\bhrn\b|annular|protrusion|extrusion', t): return 'HERN'
    if 'nonstructural' in t: return 'NONSTRUCT'
    if t in ('disc', 'bone', 'disk'): return 'WRONGFIELD'
    if re.search(r'\b[tc]\d', t): return 'ANATINV'
    if len(t.split()) > 8: return 'PROSE'
    return 'OFFVOCAB'


def side(x):
    t = s(x).lower().strip(' "\'.*')
    if not t: return 'NONRESP'
    if t in ECHO: return 'ECHO'
    if re.search(r'bilat|midline|central|both|b/l', t) or ('right' in t and 'left' in t): return 'MID'
    if re.search(r'^r$|right|rigth|\brt\b', t): return 'R'
    if re.search(r'^l$|left|\blt\b', t): return 'L'
    if len(t.split()) > 8: return 'PROSE'
    return 'OFFVOCAB'


def level(x):
    t = s(x).upper().strip(' "\'.*')
    if not t: return 'NONRESP'
    if t.lower() in ECHO: return 'ECHO'
    m = re.search(r'\b(L[1-5]|T1[12]|C[1-7]|T[1-9])\s*[-/]\s*(L?[1-5]|S1|S?1|T?\d+|C?\d)\b', t)
    if m:
        a = m.group(1)
        if a[0] in 'TC': return 'ANATINV'
        n_ = int(a[1])
        return 'L5-S1' if n_ == 5 else f'L{n_}-{n_ + 1}'
    if re.search(r'\bL5\b', t) and 'PARS' in t: return 'L5-S1'
    if re.search(r'UNKNOWN|NONE|NOT SPECIFIED|N/A|^NA$|^NS$', t): return 'NS'
    if re.search(r'\b[TC]\d', t): return 'ANATINV'
    if re.search(r'SEVERE|MODERATE|MILD|DISC|BONE|RIGHT|LEFT|BILATERAL', t): return 'WRONGFIELD'
    if len(t.split()) > 8: return 'PROSE'
    return 'OFFVOCAB'


def nerve(x):
    t = s(x).upper().strip(' "\'.*')
    if not t: return 'NS'                       # blank: no root named = not sure
    if t.lower() in ECHO: return 'ECHO'         # "nerve": template echo = disagreement
    m = re.search(r'\b(L[1-5]|S[12])\b', t)
    if m: return m.group(1)
    if re.search(r'UNKNOWN|NONE|NOT APPLICABLE|N/A|^NA$|^NO$|^NS$', t): return 'NS'
    if re.search(r'\b[TC]\d', t): return 'ANATINV'
    if len(t.split()) > 8: return 'PROSE'
    return 'OFFVOCAB'


def db(x):
    t = s(x).lower().strip(' "\'.*')
    if not t: return 'NONRESP'
    if t in ECHO: return 'ECHO'
    d_ = bool(re.search(r'disc|disk', t)); b_ = bool(re.search(r'bone|osseous|facet|z-joint|zygapophys', t))
    if d_ and b_: return 'DOB'
    if d_: return 'DISC'
    if b_: return 'BONE'
    if len(t.split()) > 8: return 'PROSE'
    return 'OFFVOCAB'


FN = {'PG': pg, 'SIDE': side, 'LEVEL': level, 'NR': nerve, 'DB': db}
SRC = {'PG': 'PAIN_GENERATOR', 'SIDE': 'SIDE', 'LEVEL': 'LEVEL', 'NR': 'NERVE', 'DB': 'DISC_OR_BONE_DISEASE'}
LVSPLIT = r'\s*(?:,|;| or | and |/(?=\s*L))\s*'


def multi(f, x):
    """All labels named in one answer (used for alternates and model answers)."""
    t = s(x)
    if not t: return set()
    if f == 'NR':
        return set(re.findall(r'\b(L[1-5]|S[12])\b', t.upper())) or {nerve(t)}
    if f == 'LEVEL':
        return {level(q) for q in re.split(LVSPLIT, t, flags=re.I) if s(q)} or {level(t)}
    return {FN[f](t)}


def reader_frames(df, cols):
    """cols: {field: (first-listed column, [alternate columns])} -> (first labels, label sets)."""
    first = pd.DataFrame({f: df[cols[f][0]].map(FN[f]) for f in F}, index=df.index)
    sets = {}
    for f in F:
        out = []
        for i in range(len(df)):
            S = {first[f].iloc[i]}
            for c in cols[f][1]:
                S |= multi(f, df[c].iloc[i])
            if len(S) > 1:
                S -= {'NS'}
            out.append(frozenset(S))
        sets[f] = out
    return first, pd.DataFrame(sets, index=df.index)


def model_set(f, x):
    if f in ('NR', 'LEVEL'):
        S = multi(f, x) or {FN[f](x)}
    else:
        S = {FN[f](x)}
    if len(S) > 1:
        S = (S - INV) or S
    if S <= INV:
        S = {'INVALID'}
    return frozenset(S)


def kappa(a, b):
    a = np.asarray(a, dtype=object); b = np.asarray(b, dtype=object)
    cats = sorted(set(a) | set(b)); idx = {c: i for i, c in enumerate(cats)}
    ia = np.array([idx[x] for x in a]); ib = np.array([idx[x] for x in b]); k = len(cats)
    po = (ia == ib).mean(); pe = ((np.bincount(ia, minlength=k) / len(a)) * (np.bincount(ib, minlength=k) / len(b))).sum()
    return (po - pe) / (1 - pe) if pe < 1 else np.nan


def masi(A, B):
    A = frozenset(A); B = frozenset(B)
    if A == B: return 0.0
    i = len(A & B)
    if i == 0: return 1.0
    return 1 - (i / len(A | B)) * (2 / 3 if (A <= B or B <= A) else 1 / 3)


def kalpha(SA, SB):
    SA = [frozenset(x) for x in SA]; SB = [frozenset(x) for x in SB]
    Do = np.mean([masi(a, b) for a, b in zip(SA, SB)])
    vals = pd.Series(SA + SB).value_counts(); keys = list(vals.index); c = vals.values.astype(float); N = c.sum()
    D = np.array([[masi(x, y) for y in keys] for x in keys])
    return 1 - Do / ((c @ D @ c) / (N * (N - 1)))


def anymatch(SA, SB):
    return 100 * np.mean([len(set(a) & set(b)) > 0 for a, b in zip(SA, SB)])


def load():
    R = pd.read_excel(BENCH, sheet_name='YC Fran Readout')
    M = pd.concat([pd.read_excel(BENCH, sheet_name='Composite Zeroshot Benchmark').assign(strategy='zero-shot'),
                   pd.read_excel(BENCH, sheet_name='Combined CoT Benchmark').assign(strategy='cot'),
                   pd.read_excel(BENCH, sheet_name='Combined Heuristic Benchmark').assign(strategy='heuristic')], ignore_index=True)
    acc = sorted(M.ACCESSION_NUM.unique())
    R = R[R.Accession.isin(acc)].drop_duplicates('Accession').set_index('Accession').loc[acc]
    cols = {'YC': {'PG': ('YC: Pain Generator', ['YC: Addl Pain Generator']), 'SIDE': ('YC: Side', []),
                   'LEVEL': ('YC: Level', ['YC: Addl Level']), 'NR': ('YC: Nerve', ['YC: Addl Nerve']), 'DB': ('YC: Disc or Bone', [])},
            'FR': {'PG': ('Fran: Pain Generator', ['Fran: Addl Pain Generator']), 'SIDE': ('Fran: Side', []),
                   'LEVEL': ('Fran: Level', ['Fran: Addl Level']), 'NR': ('Fran: Nerve', []), 'DB': ('Fran: Disc or bone', [])}}
    first, sets = {}, {}
    for r in cols:
        first[r], sets[r] = reader_frames(R, cols[r])
    G = {(m, st): M[(M.MODEL_ID == m) & (M.strategy == st)].drop_duplicates('ACCESSION_NUM').set_index('ACCESSION_NUM').loc[acc]
         for st in STRATS for m in MODELS}
    return acc, first, sets, G


def load_reader3(acc):
    T = pd.read_excel(READER3, sheet_name='Combine TJ').drop_duplicates('ACCESSION_NUM').set_index('ACCESSION_NUM')
    T = T.loc[[a for a in acc if a in T.index]]
    cols = {'PG': ('Pain Generator', ['Additional/Alternate Pain Generator']), 'SIDE': ('Side', []),
            'LEVEL': ('Level', ['Additional/Alternate Level']), 'NR': ('Nerve', ['Alternate Nerve', 'Additional Alternate Nerve']),
            'DB': ('Disc or bone', [])}
    return T, reader_frames(T, cols)
