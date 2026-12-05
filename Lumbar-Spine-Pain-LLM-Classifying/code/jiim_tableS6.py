"""Online Resource 1, Table S6: exact agreement on first-listed labels by age group and sex.
Readers: Reader 1 vs Reader 2 agreement, chi-square test. Models: case-level proportion of matches averaged over the
21 model-strategy conditions and both readers, Kruskal-Wallis test. Holm adjustment across the 5 fields.
Age and sex (EHR) are read from LUMBAR_LLM_AGE_SEX (columns ACCESSION, GENDER [1 = female, 2 = male], AGE_AT_EXAM)."""
import os
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, kruskal
import jiim_scoring as J

AGE_SEX = os.environ.get('LUMBAR_LLM_AGE_SEX', 'data/age_sex.xlsx')
acc, first, sets, G = J.load()
X = pd.read_excel(AGE_SEX).drop_duplicates('ACCESSION').set_index('ACCESSION').reindex(acc)
age = X.AGE_AT_EXAM.values
group = np.where(age < 50, '<50 y', np.where(age <= 70, '50–70 y', '>70 y'))
sex = np.where(X.GENDER.values == 1, 'Female', 'Male')


def holm(p):
    p = np.asarray(p, float); m = len(p); o = np.argsort(p); a = np.empty(m); run = 0
    for r, i in enumerate(o):
        run = max(run, (m - r) * p[i]); a[i] = min(1, run)
    return a


rows = []
for f in J.F:
    readers = first['YC'][f].values == first['FR'][f].values
    models = np.mean([G[(m, st)][J.SRC[f]].map(J.FN[f]).values == first[r][f].values
                      for m in J.MODELS for st in J.STRATS for r in ('YC', 'FR')], axis=0)
    for var, labels in (('age', group), ('sex', sex)):
        levels = ['<50 y', '50–70 y', '>70 y'] if var == 'age' else ['Female', 'Male']
        p_r = chi2_contingency(pd.crosstab(labels, readers))[1]
        p_m = kruskal(*[models[labels == g] for g in levels]).pvalue
        for g in levels:
            k = labels == g
            rows.append(dict(field=J.FLAB[f], variable=var, subgroup=g, n=int(k.sum()), readers_pct=100 * readers[k].mean(),
                             models_pct=100 * models[k].mean(), p_readers=p_r, p_models=p_m))
TABLE_S6 = pd.DataFrame(rows)
for var in ('age', 'sex'):
    for col in ('p_readers', 'p_models'):
        k = TABLE_S6.variable == var
        per_field = TABLE_S6[k].groupby('field', sort=False)[col].first()
        adj = dict(zip(per_field.index, holm(per_field.values)))
        TABLE_S6.loc[k, col + '_holm'] = TABLE_S6.loc[k, 'field'].map(adj)
if __name__ == '__main__':
    Path('output/supplement').mkdir(parents=True, exist_ok=True)
    TABLE_S6.to_csv('output/supplement/tableS6_values.csv', index=False)
    print(TABLE_S6.round(3).to_string())
