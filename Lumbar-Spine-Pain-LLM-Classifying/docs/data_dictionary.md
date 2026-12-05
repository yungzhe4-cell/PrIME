# Input files expected by the analysis code

The study data are patient-derived and are not distributed. To run `code/run_all.py` on your own data, provide files with the layout below and point the environment variables to them.

## `LUMBAR_LLM_BENCHMARK` — reader labels and model outputs (one workbook)

**Sheet `YC Fran Readout`**: one row per case.

| Column | Content |
|---|---|
| `Accession` | Case identifier (any unique ID; matched to `ACCESSION_NUM` below) |
| `YC: Pain Generator`, `YC: Addl Pain Generator` | Reader 1 first-listed and alternate pain generator |
| `YC: Level`, `YC: Addl Level` | Reader 1 first-listed and alternate level (e.g., `L4-5`, `NS`) |
| `YC: Side` | Reader 1 side (`Right`, `Left`, `Midline`, `Bilateral`, `Midline/Bilateral`) |
| `YC: Nerve`, `YC: Addl Nerve` | Reader 1 nerve root and alternate (`L5`, `S1`, …, `NS`; blank = not sure) |
| `YC: Disc or Bone` | Reader 1 disc/bone designation |
| `Fran: …` | The same fields for Reader 2 (`Fran: Pain Generator`, `Fran: Addl Pain Generator`, `Fran: Level`, `Fran: Addl Level`, `Fran: Side`, `Fran: Nerve`, `Fran: Disc or bone`) |

**Sheets `Composite Zeroshot Benchmark`, `Combined CoT Benchmark`, `Combined Heuristic Benchmark`**: one row per case and model, as written by `inference/cortex_inference.sql` (one sheet per prompt).

| Column | Content |
|---|---|
| `ACCESSION_NUM` | Case identifier |
| `MODEL_ID` | Cortex model name (e.g., `llama3.1-405b`) |
| `PAIN_GENERATOR`, `LEVEL`, `SIDE`, `NERVE`, `DISC_OR_BONE_DISEASE` | The 5 fields split from the model's answer line |
| `LLM_RAW_OUTPUT` | Full model output |

## `LUMBAR_LLM_SURVEY` — survey workbook

Used only to locate Reader 3's cases. Sheet `Combine TJ` with column `ACCESSION_NUM`.

## `LUMBAR_LLM_READER3` — clinical readouts workbook

Sheet `Clinical Readouts ` (header in rows 1–2, data from row 3). Column A holds the case identifier. The analysis reads:

- Reader 3's questionnaire-only labels ("Radiologist Question only" block): columns 83–87 (pain generator, level, side, nerve root, disc or bone). Alternates are written in the same cell, separated by "or".
- The treating specialist's documented diagnosis ("Clinician MR/QA" block): columns 50–52 (pain generator, level, side). Used only for Table S14.

## `LUMBAR_LLM_AGE_SEX` — demographics

| Column | Content |
|---|---|
| `ACCESSION` | Case identifier |
| `GENDER` | 1 = female, 2 = male |
| `AGE_AT_EXAM` | Age in years |
