"""Regenerate the agreement analyses, supplementary tables and figures.

usage (from the repository root):
    LUMBAR_LLM_BENCHMARK=path/to/benchmark.xlsx \
    LUMBAR_LLM_SURVEY=path/to/survey_responses.xlsx \
    LUMBAR_LLM_READER3=path/to/reader3_readouts.xlsx \
    LUMBAR_LLM_AGE_SEX=path/to/age_sex.xlsx \
    python code/run_all.py

Writes CSV tables to output/supplement/ and figures (300-dpi TIFF and PNG) to output/figures/ and output/supplement/.
The input workbooks are patient-derived and are not distributed with this repository.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = Path('output')
(OUT / 'supplement').mkdir(parents=True, exist_ok=True)
(OUT / 'figures').mkdir(parents=True, exist_ok=True)

# Tables S5, S8, S10, S11 and the values behind Figure S2
ns = {'__name__': 'jiim_trend'}
exec((HERE / 'jiim_trend.py').read_text(encoding='utf-8'), ns)
for name, df in (('tableS5_values', ns['S5']), ('tableS8_values', ns['S8']), ('tableS10_values', ns['S10']),
                 ('tableS11_values', ns['S11']), ('figS2_values', ns['S2fig'])):
    df.to_csv(OUT / 'supplement' / f'{name}.csv', index=False)

# Table S6 (agreement by age group and sex)
ns6 = {'__name__': 'jiim_tableS6'}
exec((HERE / 'jiim_tableS6.py').read_text(encoding='utf-8'), ns6)
ns6['TABLE_S6'].to_csv(OUT / 'supplement' / 'tableS6_values.csv', index=False)

# Table S14 (agreement with the treating specialists' imaging-informed diagnoses)
ns14 = {'__name__': 'jiim_tableS14'}
exec((HERE / 'jiim_tableS14.py').read_text(encoding='utf-8'), ns14)
ns14['TABLE_S14'].to_csv(OUT / 'supplement' / 'tableS14_values.csv', index=False)

# Figure S2 (reads output/supplement/figS2_values.csv)
os.chdir(OUT)
exec((HERE / 'jiim_figS2.py').read_text(encoding='utf-8'), {'__name__': 'jiim_figS2'})

# Figures 2, 3, 4 and S1 and the values behind them
os.chdir('figures')
exec((HERE / 'jiim_figures.py').read_text(encoding='utf-8'), {'__name__': 'jiim_figures'})
print('done: tables in output/supplement, figures in output/figures and output/supplement')
