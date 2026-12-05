# Example Vignette and Model Output

This example shows a questionnaire-derived vignette, the output of Mistral-Large2 under the zero-shot prompt ([`prompts/zero_shot.txt`](../prompts/zero_shot.txt)), and the classification each output field received in the analysis.

## Vignette

| # | Questionnaire item | Patient answer |
|---|---|---|
| 1 | How would you describe your most worrisome symptom? | Electrical shooting pain |
| 2 | How would you rate your symptoms? | Severe |
| 3 | How long ago did your symptoms start? | More than 1 year ago |
| 4 | How fast did your symptoms develop? | Gradually |
| 5 | When do your symptoms bother you the most? | Every day when awake |
| 6 | How much do your symptoms affect your daily activities? | Moderately |
| 7 | What worsens your symptoms most quickly? | Standing/twisting |
| 8 | What improves your symptoms most quickly? | Lying down |
| 9 | Where are your symptoms located? | Back & buttock |
| 10 | Where in your back? | Mostly middle |
| 11 | Where is your buttock? | Equally right & left |

The model received the vignette as one line per item, appended directly after the prompt's final line (`Patient Questionnaire:`):

```text
1. How would you describe your most worrisome symptom? | Electrical shooting pain
2. How would you rate your symptoms? | Severe
3. How long ago did your symptoms start? | More than 1 year ago
4. How fast did your symptoms develop? | Gradually
5. When do your symptoms bother you the most? | Every day when awake
6. How much do your symptoms affect your daily activities? | Moderately
7. What worsens your symptoms most quickly? | Standing/twisting
8. What improves your symptoms most quickly? | Lying down
9. Where are your symptoms located? | Back & buttock
10. Where in your back? | Mostly middle
11. Where is your buttock? | Equally right & left
```

## Model output and classification

| Field | Mistral-Large2 output (zero-shot prompt) | Classification in the analysis |
|---|---|---|
| Pain generator | `pain_generator` | Template echo (format failure); disagreement with both readers |
| Level | `lumbar` | Off-vocabulary (a region, not a level); disagreement with both readers |
| Side | `bilateral` | Mapped to midline/bilateral; agreement with both readers |
| Nerve root | `nerve` | Template echo (format failure); disagreement with both readers |
| Disc or bone disease | `disc` | Agreement with one reader |

## Notes

- `pain_generator` and `nerve` repeat field names from the prompt's output format. These are format failures rather than fabricated clinical content.
- `lumbar` names a spinal region rather than a level and was classified as off-vocabulary.
- All 3 were retained as disagreement in the agreement analyses rather than excluded.
- Side was stated in the questionnaire ("Equally right & left"), so the side answer reflects extraction from the vignette rather than clinical inference.
