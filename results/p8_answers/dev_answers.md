# P8 check on development queries

## EMPEROR-Preserved primary outcome hazard ratio
*D01 · expected `answer`*

**template** · decision **answer** · support 1.0 · rounds [(5, 1, 0)] · 0.00 s · prompt tokens None · output tokens None

> EMPEROR-Preserved (NCT03057951): cv death or hhf, hazard ratio 0.79 (0.69 to 0.9), p 0.0003 [S1]. Not found: Known corpus gap: EMPEROR-Preserved: the FDA review exists (NDA 204629 SUPPL-33, approved 02/24/2022) and was downloaded, but its text layer is not machine-readable (text quality 0.03 with both pypdf and pdfminer.six; the fonts carry no Unicode mapping). It would need OCR, so it is excluded and documented instead of indexed as gibberish.

- OK  [factual] EMPEROR-Preserved (NCT03057951): cv death or hhf, hazard ratio 0.79 (0.69 to 0.9), p 0.0003 [S1].
- OK  [absence] Not found: Known corpus gap: EMPEROR-Preserved: the FDA review exists (NDA 204629 SUPPL-33, approved 02/24/2022) and was downloaded, but its text layer is not machine-rea
- OK  [connective] It would need OCR, so it is excluded and documented instead of indexed as gibberish.

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.61 s · prompt tokens 1069 · output tokens 9

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [connective] [Empregoliflozin]

## does the drug help people whose heart still pumps normally
*D02 · expected `answer`*

**template** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.00 s · prompt tokens None · output tokens None

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The sources do not contain this information.

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.13 s · prompt tokens 501 · output tokens 9

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The sources do not contain this information.

## which trials tested dapagliflozin
*D03 · expected `answer`*

**template** · decision **answer** · support 1.0 · rounds [(5, 1, 0)] · 0.00 s · prompt tokens None · output tokens None

> dapagliflozin -tested_in-> NCT03036124 [S4]. dapagliflozin -tested_in-> NCT03619213 [S5]. dapagliflozin -tested_in-> NCT03877224 [S6]. dapagliflozin -tested_in-> NCT03877237 [S7]. dapagliflozin -tested_in-> NCT04564742 [S8]. Not found: Known corpus gap: DAPA-MI: no open-access publication linked from the registry (deliberate gap).

- OK  [factual] dapagliflozin -tested_in-> NCT03036124 [S4]. dapagliflozin -tested_in-> NCT03619213 [S5]. dapagliflozin -tested_in-> NCT03877224 [S6]. dapagliflozin -tested_in-> NCT03877
- OK  [absence] Not found: Known corpus gap: DAPA-MI: no open-access publication linked from the registry (deliberate gap).

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.58 s · prompt tokens 1016 · output tokens 42

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [connective] [SA1] [SA2] [SA3] [SA4] [SA5] [SA6] [SA7] [SA8] [SA9] [SA10]

## change in 6-minute walk distance at 12 weeks
*D04 · expected `answer`*

**template** · decision **answer** · support 1.0 · rounds [(5, 6, 0)] · 0.00 s · prompt tokens None · output tokens None

> EMPERIAL-Preserved (NCT03448406): six min walk, median difference hl estimate 4 (-5 to 13), p 0.3660 [S1]. EMPERIAL-Preserved (NCT03448406): six min walk, median difference hl estimate 3 (-4 to 11), p 0.3657 [S2]. EMPERIAL-Reduced (NCT03448419): six min walk, median difference hl estimate -4 (-16 to 6), p 0.4236 [S3]. EMPERIAL-Reduced (NCT03448419): six min walk, median difference hl estimate 0 (-9 to 9), p 0.9830 [S4]. EMPERIAL-Preserved (NCT03448406): median difference hl estimate 3 (-4 to 11), p 0.3657 (different time point) [S2]. EMPERIAL-Reduced (NCT03448419): median difference hl estimate 0 (-9 to 9), p 0.9830 (different time point) [S4].

- OK  [factual] EMPERIAL-Preserved (NCT03448406): six min walk, median difference hl estimate 4 (-5 to 13), p 0.3660 [S1].
- OK  [factual] EMPERIAL-Preserved (NCT03448406): six min walk, median difference hl estimate 3 (-4 to 11), p 0.3657 [S2].
- OK  [factual] EMPERIAL-Reduced (NCT03448419): six min walk, median difference hl estimate -4 (-16 to 6), p 0.4236 [S3].
- OK  [factual] EMPERIAL-Reduced (NCT03448419): six min walk, median difference hl estimate 0 (-9 to 9), p 0.9830 [S4].
- OK  [factual] EMPERIAL-Preserved (NCT03448406): median difference hl estimate 3 (-4 to 11), p 0.3657 (different time point) [S2].
- OK  [factual] EMPERIAL-Reduced (NCT03448419): median difference hl estimate 0 (-9 to 9), p 0.9830 (different time point) [S4].

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.19 s · prompt tokens 1412 · output tokens 13

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] [SNP] The sources do not contain this information.

## compare DAPA-HF and DELIVER on cardiovascular death
*D05 · expected `partial_missing`*

**template** · decision **partial** · support 1.0 · rounds [(5, 1, 1)] · 0.00 s · prompt tokens None · output tokens None

> DELIVER (NCT03619213): cv death, hazard ratio 0.88 (0.74 to 1.05), p 0.1678 [S1]. Not found: No extracted result for DAPA-HF (NCT03036124) on cv_death.

- OK  [factual] DELIVER (NCT03619213): cv death, hazard ratio 0.88 (0.74 to 1.05), p 0.1678 [S1].
- OK  [absence] Not found: No extracted result for DAPA-HF (NCT03036124) on cv_death.

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 1)] · 1.15 s · prompt tokens 951 · output tokens 71

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] [DELIVER] - cv_death: 0.88 (0.74 to 1.05), p = 0.1678 [DAPA-HF] - cv_death: 0.88 (0.74 to 1.05), p = 0.1678  ← no valid citation; number(s) not in the cited source: 0.88, 0.74, 1.05, 0.1678, 0.88, 0.74, 1.05, 0.1678; trial not in the cited source: NCT03036124, NCT03619213

## How many participants were randomised in NCT03036124?
*D06 · expected `answer`*

**template** · decision **answer** · support 1.0 · rounds [(5, 4, 0)] · 0.00 s · prompt tokens None · output tokens None

> DAPA-HF (NCT03036124): all cause death, hazard ratio 0.83 (0.71 to 0.97), p 0.0217 [S1]. DAPA-HF (NCT03036124): cv death or hhf, hazard ratio 0.75 (0.65 to 0.85), p <0.0001 [S2]. DAPA-HF (NCT03036124): cv death or worsening hf, hazard ratio 0.74 (0.65 to 0.85), p <0.0001 [S3]. DAPA-HF (NCT03036124): egfr, hazard ratio 0.71 (0.44 to 1.16), p 0.1681 [S4].

- OK  [factual] DAPA-HF (NCT03036124): all cause death, hazard ratio 0.83 (0.71 to 0.97), p 0.0217 [S1].
- OK  [factual] DAPA-HF (NCT03036124): cv death or hhf, hazard ratio 0.75 (0.65 to 0.85), p <0.0001 [S2].
- OK  [factual] DAPA-HF (NCT03036124): cv death or worsening hf, hazard ratio 0.74 (0.65 to 0.85), p <0.0001 [S3].
- OK  [factual] DAPA-HF (NCT03036124): egfr, hazard ratio 0.71 (0.44 to 1.16), p 0.1681 [S4].

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 0.25 s · prompt tokens 1082 · output tokens 18

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] [SN: 2373, SN: 2371]  ← no valid citation; number(s) not in the cited source: 2373, 2371

## EMPULSE NT-proBNP change at day 30
*D07 · expected `answer`*

**template** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 0.00 s · prompt tokens None · output tokens None

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] EMPULSE (NCT04157751): nt probnp, adjusted geometric mean ratio 0.9 (0.82 to 0.98), p 0.0176 [S1].  ← NLI: the cited source contradicts the claim (p=0.75)

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.13 s · prompt tokens 724 · output tokens 9

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [connective] [Empagliflozin]

## Are higher endothelin-1 levels bad news for HFrEF patients in DAPA-HF?
*D08 · expected `answer`*

**template** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.00 s · prompt tokens None · output tokens None

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The sources do not contain this information.

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.13 s · prompt tokens 551 · output tokens 9

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The sources do not contain this information.

## Which trials reached primary completion in 2020?
*D09 · expected `answer`*

**template** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.00 s · prompt tokens None · output tokens None

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The sources do not contain this information.

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 0.20 s · prompt tokens 611 · output tokens 14

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] [No trial reached primary completion in 2020.]  ← no valid citation; number(s) not in the cited source: 2020

## Which trials were sponsored by AstraZeneca?
*D10 · expected `answer`*

**template** · decision **answer** · support 1.0 · rounds [(5, 5, 0)] · 0.00 s · prompt tokens None · output tokens None

> NCT03036124 -sponsored_by-> AstraZeneca [S4]. NCT03619213 -sponsored_by-> AstraZeneca [S5]. NCT03877224 -sponsored_by-> AstraZeneca [S6]. NCT03877237 -sponsored_by-> AstraZeneca [S7]. NCT04564742 -sponsored_by-> AstraZeneca [S8]. Not found: Known corpus gap: DAPA-MI: no open-access publication linked from the registry (deliberate gap).

- OK  [factual] NCT03036124 -sponsored_by-> AstraZeneca [S4].
- OK  [factual] NCT03619213 -sponsored_by-> AstraZeneca [S5].
- OK  [factual] NCT03877224 -sponsored_by-> AstraZeneca [S6].
- OK  [factual] NCT03877237 -sponsored_by-> AstraZeneca [S7].
- OK  [factual] NCT04564742 -sponsored_by-> AstraZeneca [S8].
- OK  [absence] Not found: Known corpus gap: DAPA-MI: no open-access publication linked from the registry (deliberate gap).

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 1.22 s · prompt tokens 662 · output tokens 89

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] [DAPA-HF] - Sponsored by AstraZeneca [NCT03036124] - Sponsored by AstraZeneca [NCT03619213] - Sponsored by AstraZeneca [NCT03877224] - Sponsored by AstraZeneca [NCT038772  ← no valid citation; trial not in the cited source: NCT03036124, NCT03619213, NCT03877224, NCT03877237

## Compare first HHF hazard ratios between EMPEROR-Reduced and EMPEROR-Preserved
*D11 · expected `answer`*

**template** · decision **answer** · support 1.0 · rounds [(5, 2, 0)] · 0.00 s · prompt tokens None · output tokens None

> EMPEROR-Preserved (NCT03057951): hhf, hazard ratio 0.71 (0.6 to 0.83), p <0.0001 [S1]. EMPEROR-Reduced (NCT03057977): hhf, hazard ratio 0.69 (0.59 to 0.81), p <0.0001 [S2]. Not found: Known corpus gap: EMPEROR-Preserved: the FDA review exists (NDA 204629 SUPPL-33, approved 02/24/2022) and was downloaded, but its text layer is not machine-readable (text quality 0.03 with both pypdf and pdfminer.six; the fonts carry no Unicode mapping). It would need OCR, so it is excluded and documented instead of indexed as gibberish. Not found: Known corpus gap: EMPEROR-Reduced: FDA approved the HFrEF indication as NDA 204629 SUPPL-26 (Efficacy-New Indication, 08/18/2021), but Drugs@FDA lists no review document for that supplement (checked 2026-12-13), so there is no FDA review in the corpus.

- OK  [factual] EMPEROR-Preserved (NCT03057951): hhf, hazard ratio 0.71 (0.6 to 0.83), p <0.0001 [S1].
- OK  [factual] EMPEROR-Reduced (NCT03057977): hhf, hazard ratio 0.69 (0.59 to 0.81), p <0.0001 [S2].
- OK  [absence] Not found: Known corpus gap: EMPEROR-Preserved: the FDA review exists (NDA 204629 SUPPL-33, approved 02/24/2022) and was downloaded, but its text layer is not machine-rea
- OK  [connective] It would need OCR, so it is excluded and documented instead of indexed as gibberish.
- OK  [absence] Not found: Known corpus gap: EMPEROR-Reduced: FDA approved the HFrEF indication as NDA 204629 SUPPL-26 (Efficacy-New Indication, 08/18/2021), but Drugs@FDA lists no revie

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 1.30 s · prompt tokens 1190 · output tokens 94

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] [Empregolide Reduced (NCT03057951)] [Empregolide Preserved (NCT03057977)] The results show that EMPEROR-Reduced has a significantly lower hazard ratio compared to EMPEROR  ← no valid citation; trial not in the cited source: NCT03057951, NCT03057977
- NO  [factual] This suggests that EMPEROR-Reduced may be more effective in managing HF patients.  ← no valid citation; trial not in the cited source: NCT03057977

## DAPA-HF reports 0.74 and 0.75 for its composite endpoints. Contradiction?
*D12 · expected `flag_terminology`*

**template** · decision **partial** · support 0.71 · rounds [(5, 5, 0)] · 0.00 s · prompt tokens None · output tokens None

> DAPA-HF (NCT03036124): cv death or hhf, hazard ratio 0.75 (0.65 to 0.85), p <0.0001 [S2]. DAPA-HF (NCT03036124): cv death or worsening hf, hazard ratio 0.74 (0.65 to 0.85), p <0.0001 [S3]. DAPA-HF (NCT03036124): total hhf and cv death, rate ratio 0.75 (0.65 to 0.88), p 0.0002 [S4]. DAPA-HF (NCT03036124): hazard ratio 0.9 (0.74 to 1.09) (different population / subgroup / analysis set) [S5]. DAPA-HF (NCT03036124): hazard ratio 0.63 (0.52 to 0.75) (different population / subgroup / analysis set) [S5].

- NO  [factual] DAPA-HF (NCT03036124): cv death, hazard ratio 0.85 (0.74 to 0.96) (sensitivity analysis) [S1].  ← number(s) not in the cited source: 0.96
- OK  [factual] DAPA-HF (NCT03036124): cv death or hhf, hazard ratio 0.75 (0.65 to 0.85), p <0.0001 [S2].
- OK  [factual] DAPA-HF (NCT03036124): cv death or worsening hf, hazard ratio 0.74 (0.65 to 0.85), p <0.0001 [S3].
- OK  [factual] DAPA-HF (NCT03036124): total hhf and cv death, rate ratio 0.75 (0.65 to 0.88), p 0.0002 [S4].
- NO  [factual] DAPA-HF (NCT03036124): hazard ratio 0.72 (0.63 to 0.83) (different population / subgroup / analysis set) [S1].  ← number(s) not in the cited source: 0.72, 0.63, 0.83
- OK  [factual] DAPA-HF (NCT03036124): hazard ratio 0.9 (0.74 to 1.09) (different population / subgroup / analysis set) [S5].
- OK  [factual] DAPA-HF (NCT03036124): hazard ratio 0.63 (0.52 to 0.75) (different population / subgroup / analysis set) [S5].

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.14 s · prompt tokens 1583 · output tokens 9

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The sources do not contain this information.

## What was the effect of empagliflozin on stroke in EMPEROR-Preserved?
*D13 · expected `partial_missing`*

**template** · decision **abstain** · support None · rounds [(5, 0, 1)] · 0.00 s · prompt tokens None · output tokens None

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The sources do not contain this information.
- OK  [absence] Not found: No extracted result for EMPEROR-Preserved (NCT03057951) on stroke.
- OK  [absence] Not found: Known corpus gap: EMPEROR-Preserved: the FDA review exists (NDA 204629 SUPPL-33, approved 02/24/2022) and was downloaded, but its text layer is not machine-rea
- OK  [connective] It would need OCR, so it is excluded and documented instead of indexed as gibberish.

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 1)] · 0.11 s · prompt tokens 848 · output tokens 8

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] [EMPEROR-Preserved]  ← no valid citation; trial not in the cited source: NCT03057951

## How many DAPA-HF patients were iron deficient?
*D14 · expected `answer`*

**template** · decision **answer** · support 1.0 · rounds [(5, 3, 0)] · 0.00 s · prompt tokens None · output tokens None

> DAPA-HF (NCT03036124): cv death or worsening hf, hazard ratio 0.74 (0.65 to 0.85) [S1]. DAPA-HF (NCT03036124): hazard ratio 0.74 (0.58 to 0.92) (different population / subgroup / analysis set) [S2]. DAPA-HF (NCT03036124): hazard ratio 0.81 (0.63 to 1.03), p 0.59 (different population / subgroup / analysis set) [S1].

- OK  [factual] DAPA-HF (NCT03036124): cv death or worsening hf, hazard ratio 0.74 (0.65 to 0.85) [S1].
- OK  [factual] DAPA-HF (NCT03036124): hazard ratio 0.74 (0.58 to 0.92) (different population / subgroup / analysis set) [S2].
- OK  [factual] DAPA-HF (NCT03036124): hazard ratio 0.81 (0.63 to 1.03), p 0.59 (different population / subgroup / analysis set) [S1].

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 0.39 s · prompt tokens 1170 · output tokens 28

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] [SNAP] The DAPA-HF study included 1,000 patients with heart failure who were iron-deficient.  ← no valid citation; number(s) not in the cited source: 1; trial not in the cited source: NCT03036124

## Did empagliflozin cause more serious side effects than placebo in patients hospitalised for heart failure?
*D15 · expected `answer`*

**template** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.00 s · prompt tokens None · output tokens None

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The sources do not contain this information.

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.06 s · prompt tokens 779 · output tokens 4

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [connective] [No]

## the DELIVER hazard ratio one
*app query*

**template** · decision **answer** · support 1.0 · rounds [(5, 9, 0)] · 0.00 s · prompt tokens None · output tokens None

> DELIVER (NCT03619213): all cause death, hazard ratio 0.94 (0.83 to 1.07), p 0.3425 [S1]. DELIVER (NCT03619213): cv death, hazard ratio 0.88 (0.74 to 1.05), p 0.1678 [S2]. DELIVER (NCT03619213): cv death or worsening hf, hazard ratio 0.82 (0.73 to 0.92), p 0.0008 [S3]. DELIVER (NCT03619213): total hhf and cv death, rate ratio 0.77 (0.67 to 0.89), p 0.0003 [S4]. DELIVER (NCT03619213): worsening hf, hazard ratio 0.84 (0.61 to 1.14) (subgroup analysis) [S5]. DELIVER (NCT03619213): hazard ratio 0.62 (0.41 to 0.96) (different population / subgroup / analysis set) [S5]. DELIVER (NCT03619213): hazard ratio 0.83 (0.73 to 0.95), p 0.0085 (different population / subgroup / analysis set) [S6]. DELIVER (NCT03619213): hazard ratio 0.74 (0.56 to 0.97) (different population / subgroup / analysis set) [S5]. DELIVER (NCT03619213): rate ratio 0.68 (0.5 to 0.94) (different population / subgroup / analysis set) [S5].

- OK  [factual] DELIVER (NCT03619213): all cause death, hazard ratio 0.94 (0.83 to 1.07), p 0.3425 [S1].
- OK  [factual] DELIVER (NCT03619213): cv death, hazard ratio 0.88 (0.74 to 1.05), p 0.1678 [S2].
- OK  [factual] DELIVER (NCT03619213): cv death or worsening hf, hazard ratio 0.82 (0.73 to 0.92), p 0.0008 [S3].
- OK  [factual] DELIVER (NCT03619213): total hhf and cv death, rate ratio 0.77 (0.67 to 0.89), p 0.0003 [S4].
- OK  [factual] DELIVER (NCT03619213): worsening hf, hazard ratio 0.84 (0.61 to 1.14) (subgroup analysis) [S5].
- OK  [factual] DELIVER (NCT03619213): hazard ratio 0.62 (0.41 to 0.96) (different population / subgroup / analysis set) [S5].
- OK  [factual] DELIVER (NCT03619213): hazard ratio 0.83 (0.73 to 0.95), p 0.0085 (different population / subgroup / analysis set) [S6].
- OK  [factual] DELIVER (NCT03619213): hazard ratio 0.74 (0.56 to 0.97) (different population / subgroup / analysis set) [S5].
- OK  [factual] DELIVER (NCT03619213): rate ratio 0.68 (0.5 to 0.94) (different population / subgroup / analysis set) [S5].

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.14 s · prompt tokens 1820 · output tokens 9

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The sources do not contain this information.

## which trials used a win ratio
*app query*

**template** · decision **answer** · support 1.0 · rounds [(5, 7, 0)] · 0.00 s · prompt tokens None · output tokens None

> DELIVER (NCT03619213): clinical benefit, win ratio 1.11 (1.03 to 1.21) [S1]. EMPULSE (NCT04157751): clinical benefit, win ratio 1.36 (1.09 to 1.68), p 0.0027 [S2]. DAPA-MI (NCT04564742): clinical benefit, win ratio 1.34 (1.2 to 1.5), p <0.001 [S3]. EMPULSE (NCT04157751): win ratio 1.36 (1.09 to 1.68), p 0.0054 (same estimate, reported differently) [S4]. NCT03619213 -reports_effect_on-> clinical_benefit [S7]. NCT04157751 -reports_effect_on-> clinical_benefit [S8]. NCT04564742 -reports_effect_on-> clinical_benefit [S9]. Not found: Known corpus gap: DAPA-MI: no open-access publication linked from the registry (deliberate gap).

- OK  [factual] DELIVER (NCT03619213): clinical benefit, win ratio 1.11 (1.03 to 1.21) [S1].
- OK  [factual] EMPULSE (NCT04157751): clinical benefit, win ratio 1.36 (1.09 to 1.68), p 0.0027 [S2].
- OK  [factual] DAPA-MI (NCT04564742): clinical benefit, win ratio 1.34 (1.2 to 1.5), p <0.001 [S3].
- OK  [factual] EMPULSE (NCT04157751): win ratio 1.36 (1.09 to 1.68), p 0.0054 (same estimate, reported differently) [S4].
- OK  [factual] NCT03619213 -reports_effect_on-> clinical_benefit [S7].
- OK  [factual] NCT04157751 -reports_effect_on-> clinical_benefit [S8].
- OK  [factual] NCT04564742 -reports_effect_on-> clinical_benefit [S9].
- OK  [absence] Not found: Known corpus gap: DAPA-MI: no open-access publication linked from the registry (deliberate gap).

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.09 s · prompt tokens 1537 · output tokens 6

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [connective] [Win Ratio Analysis]

