/*
  Lumbar spine pain classification with Snowflake Cortex AI_COMPLETE
  Reproduces the inference used in "Large Language Model Agreement With Spine Specialists in
  Classifying Lumbar Spine Pain From Patient-Reported Symptoms" (Journal of Imaging Informatics in Medicine).

  INPUT   A table of de-identified vignettes that you create yourself:
              VIGNETTES (CASE_ID VARCHAR, VIGNETTE VARCHAR)
          VIGNETTE holds the questionnaire, one item per line, in the form
              line number. question | answer
          (see examples/example_vignette.md). No patient identifiers should be in either column.
          The study built this text from its institutional questionnaire tables; that extraction query
          is site-specific and is not included.

  MODELS  mistral-7b, llama3-8b, mixtral-8x7b, llama3.1-70b, mistral-large2, llama3.1-405b, openai-gpt-4.1
          (availability depends on your Cortex region; several have since been deprecated).
  PROMPTS The 3 prompts in prompts/, verbatim. The vignette is appended after the final line
          "Patient Questionnaire:".
  SETTINGS temperature 0.0, top_p 1.0, guardrails off; max_tokens 150 (zero-shot, heuristic) or 500 (CoT);
          each case run once.

  COST    This issues (number of cases) x 7 models x 3 prompts calls. Run on a small sample first.

  OUTPUT  LLM_OUTPUTS: one row per case, model and prompt, with the raw output and the 5 fields split from it.
          Mapping of free text to the reference vocabulary is done afterwards in Python
          (code/jiim_scoring.py), not here.
*/

CREATE OR REPLACE TABLE LLM_OUTPUTS AS
WITH
MODELS AS (
    SELECT COLUMN1 AS MODEL_ID FROM VALUES
        ('mistral-7b'), ('llama3-8b'), ('mixtral-8x7b'), ('llama3.1-70b'),
        ('mistral-large2'), ('llama3.1-405b'), ('openai-gpt-4.1')
),
PROMPTS AS (
    SELECT 'zero-shot' AS PROMPT_STRATEGY, 150 AS MAX_TOKENS,
$$You are a spine specialist. Based on the patient questionnaire below,
identify the most likely primary pain generator and affected anatomy.

Return your assessment as a single pipe-delimited line in this format:

pain_generator|level|side|nerve|disc_or_bone_disease

Patient Questionnaire:
$$ AS PROMPT_TEXT
    UNION ALL
    SELECT 'cot' AS PROMPT_STRATEGY, 500 AS MAX_TOKENS,
$$You are a spine specialist. A patient has completed a symptom questionnaire.
Reason step by step through the clinical evidence before giving your answer.

REASONING STEPS — work through each in order:
Step 1 — Pain pattern: Is the pain radicular (radiates to leg/arm along a dermatome)
          or axial (confined to back/neck/buttock without distal radiation)?
Step 2 — Symptom behavior: What makes it worse or better? Note onset (acute vs chronic),
          posture dependence (sitting, standing, walking, extension, flexion),
          and any neurogenic claudication (walking-limited, relieved by sitting).
Step 3 — Anatomic level and side: Based on the pain distribution and any reported
          dermatomal pattern, infer the most likely spinal level (e.g. L4-L5, L5-S1)
          and laterality (Left / Right / Bilateral / Central / Unknown).
Step 4 — Nerve root: Identify the specific nerve root implicated. If radicular,
          apply the traversing vs exiting root rule:
            - Subarticular zone compresses the TRAVERSING root (root numbered
              for the level below, e.g. L5 at L4-L5).
            - Foramen compresses the EXITING root (root numbered for the level
              above, e.g. L4 at L4-L5).
          If axial or indeterminate, state Unknown.
Step 5 — Disc vs bone: Classify the structural pathology.
            - Acute or sudden onset favors Disc.
            - Chronic or gradual onset favors Bone.
            - Facet arthropathy and degenerative endplate disease → Bone.
            - Disc herniation with annular tear → Disc.
            - If indeterminate, state Unknown.
Step 6 — Pain generator: Based on the above reasoning, name the single most
          likely pain generator using your clinical judgment.

After completing all six steps, output your answer on a NEW LINE in EXACTLY
this format — the word ANSWER followed by a colon, then five pipe-delimited
fields with no spaces around the pipes:

ANSWER: <pain_generator>|<level>|<side>|<nerve>|<disc_or_bone_disease>

REASONING:
Patient Questionnaire:
$$ AS PROMPT_TEXT
    UNION ALL
    SELECT 'heuristic' AS PROMPT_STRATEGY, 150 AS MAX_TOKENS,
$$You are a spine expert. Analyze the patient questionnaire below and return
ONLY a pipe-delimited single line in this exact format with no extra text,
no explanations, no headers, no markdown, no preamble:

<pain_generator>|<level>|<side>|<nerve>|<disc_or_bone_disease>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PAIN GENERATOR — choose exactly ONE, copy label verbatim:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Facet arthropathy
   Zygapophyseal joint degeneration; axial dominant pain; no radiculopathy;
   worsened by extension or rotation; relieved by flexion.

2. Stenosis: foramen
   Neural foraminal narrowing; unilateral radiculopathy; positional leg pain;
   worsened by extension, relieved by flexion or sitting.

3. Stenosis: canal
   Central canal compromise; neurogenic claudication; bilateral or alternating
   leg symptoms; worsened with walking or standing, relieved by sitting or flexion.

4. Stenosis: subarticular zone
   Lateral recess narrowing; traversing nerve root compression; unilateral
   radiculopathy; positional component; may worsen with standing or walking.

5. Degenerative disc disease with bone marrow edema
   Modic type 1 or 2 endplate changes; axial loading pain; discogenic origin;
   chronic axial pain without radiculopathy; sitting-aggravated.

6. Disc herniation annular tear no stenosis
   Annular disruption or focal herniation without canal or foraminal compromise;
   chemical radiculitis possible; acute or sudden onset; pain with flexion or
   Valsalva; may have referred leg pain without true dermatomal radiculopathy.

7. Spondylolysis
   Pars interarticularis stress fracture or defect; activity-related low back
   pain; younger or athletic patients; extension-based mechanical pain; may
   progress to spondylolisthesis.

8. Nonstructural
   No identifiable structural spinal cause; consider psychosocial, referred
   visceral, myofascial, or functional pain; symptoms inconsistent with
   structural findings or disproportionate to imaging.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
FIELD RULES — apply to all remaining fields:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
level
  Spinal level(s) affected e.g. L4-L5, C5-C6, L5-S1.
  Use Unknown if not determinable.
  For Nonstructural or Spondylolysis without radiculopathy use N/A.

side
  Must be exactly one of: Left | Right | Bilateral | Central | Unknown | N/A

nerve
  Specific nerve root(s) e.g. L4, L5, S1.
  Use Unknown if not determinable.
  For Nonstructural or Spondylolysis without radiculopathy use N/A.
  For Stenosis: canal use Unknown.

disc_or_bone_disease
  Output exactly one of: Disc | Bone | Unknown — using these rules in order:
  OVERRIDE (apply first, regardless of onset):
    Facet arthropathy                            → always Bone
    Degenerative disc disease with bone marrow edema → always Bone
    Disc herniation annular tear no stenosis     → always Disc
    Spondylolysis                                → always Bone
    Nonstructural                                → always N/A
  ONSET RULE (apply when no override applies):
    Acute or sudden onset                        → Disc
    Chronic or gradual onset                     → Bone
    Onset not determinable                       → Unknown

ANATOMIC CONSISTENCY RULE — mandatory:
  At disc level La-Lb (e.g. L4-L5):
    Stenosis: foramen    compresses the EXITING root = La  (e.g. L4 at L4-L5)
    Stenosis: subarticular zone compresses the TRAVERSING root = Lb (e.g. L5 at L4-L5)
  nerve MUST match this rule. Never output a foramen row with the traversing root
  as nerve, or a subarticular row with the exiting root as nerve.

IMPORTANT: Output ONLY the five pipe-delimited values on one line.
Nothing before or after. Any extra text breaks parsing.

Patient Questionnaire:
$$ AS PROMPT_TEXT
),
CALLS AS (
    SELECT
         v.CASE_ID
        ,m.MODEL_ID
        ,p.PROMPT_STRATEGY
        ,p.MAX_TOKENS
        ,AI_COMPLETE(
            m.MODEL_ID,
            CONCAT(p.PROMPT_TEXT, v.VIGNETTE),
            OBJECT_CONSTRUCT('temperature', 0.0, 'top_p', 1.0, 'max_tokens', p.MAX_TOKENS, 'guardrails', FALSE)
         ) AS LLM_RAW_OUTPUT
    FROM VIGNETTES v
    CROSS JOIN MODELS m
    CROSS JOIN PROMPTS p
),
ANSWER_LINES AS (
    SELECT
         *
        -- CoT: the text after "ANSWER:" on that line; otherwise (and as a fallback) the first line with 4 pipes
        ,COALESCE(
            IFF(PROMPT_STRATEGY = 'cot',
                TRIM(REGEXP_SUBSTR(LLM_RAW_OUTPUT, 'ANSWER:\\s*([^\\n]+)', 1, 1, 'e')),
                NULL),
            REGEXP_SUBSTR(LLM_RAW_OUTPUT, '[^\\n]*\\|[^\\n]*\\|[^\\n]*\\|[^\\n]*\\|[^\\n]*'),
            LLM_RAW_OUTPUT
         ) AS ANSWER_LINE
        ,IFF(PROMPT_STRATEGY = 'cot', LLM_RAW_OUTPUT LIKE '%ANSWER:%', NULL) AS COT_ANSWER_LINE_PRESENT
    FROM CALLS
)
SELECT
     CASE_ID
    ,MODEL_ID
    ,PROMPT_STRATEGY
    ,MAX_TOKENS
    ,LLM_RAW_OUTPUT
    ,ANSWER_LINE
    ,COT_ANSWER_LINE_PRESENT
    ,TRIM(SPLIT_PART(ANSWER_LINE, '|', 1)) AS PAIN_GENERATOR
    ,TRIM(SPLIT_PART(ANSWER_LINE, '|', 2)) AS LEVEL
    ,TRIM(SPLIT_PART(ANSWER_LINE, '|', 3)) AS SIDE
    ,TRIM(SPLIT_PART(ANSWER_LINE, '|', 4)) AS NERVE
    ,TRIM(SPLIT_PART(ANSWER_LINE, '|', 5)) AS DISC_OR_BONE_DISEASE
FROM ANSWER_LINES;
