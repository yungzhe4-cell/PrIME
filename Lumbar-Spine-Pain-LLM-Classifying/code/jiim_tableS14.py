"""Online Resource 1, Table S14: Cohen kappa between each reader or model and the treating spine specialist's documented, imaging-informed diagnosis
(pain generator, level, side). Not a like-for-like comparison: the treating specialists also had MRI. The treating specialist's labels are read from the clinical readouts workbook
(LUMBAR_LLM_READER3, columns 'Pain Generator (specialist)', 'Level (specialist)', 'Side (specialist)' of the
'Clinician MR/QA' block). Writes output/supplement/tableS14_values.csv when run from the repository root."""
import os
import re
from pathlib import Path
import pandas as pd
import jiim_scoring as J

READOUTS = os.environ.get('LUMBAR_LLM_READER3', 'data/reader3_clinical_readouts.xlsx')
acc, first, sets, G = J.load()
d = pd.read_excel(READOUTS, 'Clinical Readouts ', header=None)
assert str(d.iat[1, 47]) == 'SPINE MD' and str(d.iat[1, 49]).startswith('Pain Generator (specialist)')
b = d.iloc[2:]
T = pd.DataFrame({'ACC': b[0].values, 'PG': b[49].values, 'LEVEL': b[50].values, 'SIDE': b[51].values})
T = T[T.ACC.astype(str).str.match(r'^E\d+')].drop_duplicates('ACC').set_index('ACC').loc[acc]


def level_treating(x):
    # L5 spondylolysis ("L5" or "L5 (if pars defect)") is kept as its own level, as in Table 1
    return 'L5' if re.fullmatch(r'L5( \(if pars defect\))?', J.s(x)) else J.level(x)


REF = {'PG': T.PG.map(J.pg).values, 'LEVEL': T.LEVEL.map(level_treating).values, 'SIDE': T.SIDE.map(J.side).values}
rows = [dict(row=lab, strategy='', **{f: J.kappa(first[r][f].values, REF[f]) for f in REF})
        for lab, r in (('Reader 1', 'YC'), ('Reader 2', 'FR'))]
for st in J.STRATS:
    for m in J.MODELS:
        g = G[(m, st)]
        rows.append(dict(row=m, strategy=st, **{f: J.kappa(g[J.SRC[f]].map(J.FN[f]).values, REF[f]) for f in REF}))
TABLE_S14 = pd.DataFrame(rows)
if __name__ == '__main__':
    Path('output/supplement').mkdir(parents=True, exist_ok=True)
    TABLE_S14.to_csv('output/supplement/tableS14_values.csv', index=False)
    print(TABLE_S14.round(2).to_string())
