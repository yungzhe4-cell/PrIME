# LLM Classification of Lumbar Spine Pain From Questionnaire-Derived Vignettes

Prompts and an example vignette for the study *Large Language Model Agreement With Spine Specialists in Classifying Lumbar Spine Pain From Patient-Reported Symptoms* (Journal of Imaging Informatics in Medicine, under review).

Seven large language models classified 240 de-identified vignettes, derived from a pre-MRI lumbar spine symptom questionnaire, into 5 fields: pain generator, level, side, nerve root, and disc versus bone involvement. Each model was tested with 3 prompts of increasing constraint.

## Contents

| File | Description |
|---|---|
| [`prompts/zero_shot.txt`](prompts/zero_shot.txt) | Zero-shot prompt: role and output format only; no labels, rules, or examples |
| [`prompts/chain_of_thought.txt`](prompts/chain_of_thought.txt) | Chain-of-thought prompt: 6 reasoning steps; closed options for side and disc/bone; "Unknown" nerve root for axial or indeterminate pain |
| [`prompts/heuristic.txt`](prompts/heuristic.txt) | Heuristic prompt: closed labels for every field, including 8 pain-generator labels with descriptions, disc/bone rules, and an anatomic consistency rule; no worked examples |
| [`examples/example_vignette.md`](examples/example_vignette.md) | Example vignette, model output, and the classification of each output field |

## How the prompts were used

- Each prompt ends with the line `Patient Questionnaire:`. The vignette was appended directly after it, one questionnaire item per line, in the form `line number. question | answer`.
- The prompt files reproduce the inference templates verbatim, including line breaks and indentation.
- The same prompt text was used for all 7 models within each strategy, and each case was run once.

## Labels listed in each prompt

| Field | Zero-shot | Chain-of-thought | Heuristic |
|---|---|---|---|
| Pain generator | None | None | Facet arthropathy; Stenosis: foramen; Stenosis: canal; Stenosis: subarticular zone; Degenerative disc disease with bone marrow edema; Disc herniation annular tear no stenosis; Spondylolysis; Nonstructural |
| Side | None | Left; Right; Bilateral; Central; Unknown | Left; Right; Bilateral; Central; Unknown; N/A |
| Level | None | Examples only (L4-L5, L5-S1) | Examples (L4-L5, C5-C6, L5-S1); Unknown; N/A |
| Nerve root | None | Named root; Unknown if axial or indeterminate | Named root; Unknown; N/A |
| Disc or bone disease | None | Disc; Bone; Unknown | Disc; Bone; Unknown |

The rules used to map free-text output to the reference vocabulary are given in Online Resource 1, Table S1, of the article.

## Inference settings

| Setting | Value |
|---|---|
| Platform | Snowflake Cortex `AI_COMPLETE`, institutional account, Azure East US 2 |
| Models | `mistral-7b`, `llama3-8b`, `mixtral-8x7b`, `llama3.1-70b`, `mistral-large2`, `llama3.1-405b`, `openai-gpt-4.1` |
| Temperature | 0.0 |
| top_p | 1.0 |
| Guardrails | Disabled |
| Maximum output tokens | Zero-shot, 150; chain-of-thought, 500; heuristic, 150 |

## Data

Patient-derived vignettes, reader labels, and model outputs are not included, in accordance with institutional policy.

## Citation

[Citation to be added on publication.]

## License

[Choose a license, for example CC BY 4.0 for the prompts and documentation.]

## Inference

[`inference/cortex_inference.sql`](inference/cortex_inference.sql) runs the 3 prompts on all 7 models in Snowflake Cortex (`AI_COMPLETE`) with the study settings, and splits each answer into the 5 fields. It reads a table of de-identified vignettes (`CASE_ID`, `VIGNETTE`) that you create; the site-specific query that built the vignettes from the institutional questionnaire tables is not included.

## Data

Patient-derived data (reader labels, model outputs linked to cases, age, sex) cannot be shared under institutional policy and are not in this repository. [`docs/data_dictionary.md`](docs/data_dictionary.md) describes the input files the code expects, so the analysis can be run on other data.

## Analysis code

The `code/` folder holds the scripts that produced every agreement value, table and figure in the article. They need Python 3.9 or later and the packages in `requirements.txt`.

| File | What it does |
|---|---|
| [`code/jiim_scoring.py`](code/jiim_scoring.py) | Maps reader and model answers to the reference vocabulary (Online Resource 1, Table S1) and computes Cohen κ, Krippendorff α with MASI distance, and any-match agreement |
| [`code/jiim_trend.py`](code/jiim_trend.py) | Strategy and model-size effects (Table S5), Gwet AC1 (Table S8), each model–field cell against the interreader κ with Holm adjustment (Table S10), and κ on valid outputs only (Table S11) |
| [`code/jiim_tableS6.py`](code/jiim_tableS6.py) | Agreement by age group and sex (Table S6) |
| [`code/jiim_tableS14.py`](code/jiim_tableS14.py) | Agreement of readers and models with the treating specialists' imaging-informed diagnoses (Table S14; not a like-for-like comparison) |
| [`code/jiim_figures.py`](code/jiim_figures.py) | Figures 2, 3 and 4 and Figure S1 |
| [`code/jiim_figS2.py`](code/jiim_figS2.py) | Figure S2 |
| [`code/run_all.py`](code/run_all.py) | Runs everything and writes tables and figures to `output/` |

```bash
pip install -r requirements.txt
LUMBAR_LLM_BENCHMARK=path/to/benchmark.xlsx \
LUMBAR_LLM_SURVEY=path/to/survey_responses.xlsx \
LUMBAR_LLM_READER3=path/to/reader3_readouts.xlsx \
LUMBAR_LLM_AGE_SEX=path/to/age_sex.xlsx \
python code/run_all.py
```

The input workbooks (reader labels and model outputs for the 240 cases) are patient-derived and cannot be shared under institutional policy, so they are not in this repository. The code documents exactly how every value was computed.

## Scoring rules

- **Labels.** Free-text answers are mapped to the reference vocabulary with the keyword rules in [`code/jiim_scoring.py`](code/jiim_scoring.py) (Online Resource 1, Table S1). The same rules are applied to readers and models. For chain-of-thought output, only the final answer line is parsed.
- **Not sure.** A model answer of "unknown," "none," or "not applicable" for level or nerve root, or a blank nerve root, means the model named no level or root. It is mapped to the readers' "not sure" category and counts as agreement when a reader also chose "not sure."
- **Invalid output.** Answers that cannot be mapped (template echo such as the field name "nerve", another field's content, thoracic or cervical structures, off-vocabulary terms, prose, or no answer) count as disagreement.
- **Alternates.** κ uses first-listed labels. α and any-match use full label sets; when a reader gives "not sure" together with a named alternate, "not sure" is dropped from that reader's set.
- **Uncertainty.** 95% CIs come from a case-level percentile bootstrap (10 000 resamples, seed 42) with the models held fixed.
