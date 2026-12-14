# P8 check on development queries

## EMPEROR-Preserved primary outcome hazard ratio
*D01 · expected `answer`*

**template** · decision **answer** · support 1.0 · rounds [(5, 1, 0)] · 0.00 s · prompt tokens None · output tokens None

> EMPEROR-Preserved (NCT03057951): cv death or hhf, hazard ratio 0.79 (0.69 to 0.9), p 0.0003 [S1]. Not found: Known corpus gap: EMPEROR-Preserved: the FDA review exists (NDA 204629 SUPPL-33, approved 02/24/2022) and was downloaded, but its text layer is not machine-readable (text quality 0.03 with both pypdf and pdfminer.six; the fonts carry no Unicode mapping). It would need OCR, so it is excluded and documented instead of indexed as gibberish.

- OK  [factual] EMPEROR-Preserved (NCT03057951): cv death or hhf, hazard ratio 0.79 (0.69 to 0.9), p 0.0003 [S1].  ← NLI warning: the cited source may contradict the claim (p=0.59)
- OK  [absence] Not found: Known corpus gap: EMPEROR-Preserved: the FDA review exists (NDA 204629 SUPPL-33, approved 02/24/2022) and was downloaded, but its text layer is not machine-rea
- OK  [connective] It would need OCR, so it is excluded and documented instead of indexed as gibberish.

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **answer** · support 1.0 · rounds [(5, 1, 0)] · 0.72 s · prompt tokens 1210 · output tokens 34

> The primary outcome hazard ratio for EMPEROR-Preserved was 0.79 (0.69 to 0.90) [S1].

- OK  [factual] The primary outcome hazard ratio for EMPEROR-Preserved was 0.79 (0.69 to 0.90) [S1].

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **answer** · support 1.0 · rounds [(5, 1, 0)] · 1.16 s · prompt tokens 1210 · output tokens 66

> In EMPEROR-Preserved, the hazard ratio for the primary outcome of time to first event of adjudicated cardiovascular death or heart failure hospitalization was 0.79 (95% CI 0.69 to 0.90), p = 0.0003 [S1].

- OK  [factual] In EMPEROR-Preserved, the hazard ratio for the primary outcome of time to first event of adjudicated cardiovascular death or heart failure hospitalization was 0.79 (95% C

## does the drug help people whose heart still pumps normally
*D02 · expected `answer`*

**template** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.00 s · prompt tokens None · output tokens None

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The sources do not contain this information.

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support None · rounds [(5, 0, 0), (10, 0, 0), (20, 0, 0)] · 0.48 s · prompt tokens 1529 · output tokens 34

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [connective] Yes, the drug empagliflozin appears to help people with heart failure who still pump normally, according to the results presented in the Deliver trial.

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **answer** · support 1.0 · rounds [(5, 0, 0), (10, 1, 0)] · 1.17 s · prompt tokens 1067 · output tokens 69

> Yes, the drug helped people whose heart still pumped normally. Specifically, the results showed that the drug reduced the risk of worsening heart failure events, cardiovascular death, and total worsening heart failure events among those with an EF consistently greater than 40%, suggesting potential benefits for patients with HFimpEF who are symptomatic. [S1]

- OK  [connective] Yes, the drug helped people whose heart still pumped normally.
- OK  [factual] Specifically, the results showed that the drug reduced the risk of worsening heart failure events, cardiovascular death, and total worsening heart failure events among th

## which trials tested dapagliflozin
*D03 · expected `answer`*

**template** · decision **answer** · support 1.0 · rounds [(5, 1, 0)] · 0.00 s · prompt tokens None · output tokens None

> dapagliflozin -tested_in-> NCT03036124 [S4]. dapagliflozin -tested_in-> NCT03619213 [S5]. dapagliflozin -tested_in-> NCT03877224 [S6]. dapagliflozin -tested_in-> NCT03877237 [S7]. dapagliflozin -tested_in-> NCT04564742 [S8]. Not found: Known corpus gap: DAPA-MI: no open-access publication linked from the registry (deliberate gap).

- OK  [factual] dapagliflozin -tested_in-> NCT03036124 [S4]. dapagliflozin -tested_in-> NCT03619213 [S5]. dapagliflozin -tested_in-> NCT03877224 [S6]. dapagliflozin -tested_in-> NCT03877
- OK  [absence] Not found: Known corpus gap: DAPA-MI: no open-access publication linked from the registry (deliberate gap).

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 1.87 s · prompt tokens 1157 · output tokens 135

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] The trials that tested dapagliflozin included: [NCT03036124](https://clinicaltrials.gov/ct2/show/NCT03036124), [NCT03619213](https://clinicaltrials.gov/ct2/show/NCT036192  ← no valid citation; trial not in the cited source: NCT03036124, NCT03619213, NCT03877224

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 1.34 s · prompt tokens 1157 · output tokens 78

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] dapagliflozin has been tested in multiple clinical trials, including those registered as NCT03036124, NCT03619213, NCT03877224, NCT03877237, and NCT04564742 [S8].  ← trial not in the cited source: NCT03036124, NCT03619213, NCT03877224, NCT03877237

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

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0), (10, 0, 0)] · 0.90 s · prompt tokens 1906 · output tokens 63

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] The change in 6-minute walking distance at 12 weeks was 20.0 (-2.0 to 42.0) meters, which corresponds to an increase of 3.2 meters compared to baseline, indicating a sign  ← no valid citation; number(s) not in the cited source: 6, 12, 20, -2, 42, 3.2, 12

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.20 s · prompt tokens 1466 · output tokens 9

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The sources do not contain this information.

## compare DAPA-HF and DELIVER on cardiovascular death
*D05 · expected `partial_missing`*

**template** · decision **partial** · support 1.0 · rounds [(5, 1, 1)] · 0.00 s · prompt tokens None · output tokens None

> DELIVER (NCT03619213): cv death, hazard ratio 0.88 (0.74 to 1.05), p 0.1678 [S1]. Not found: No extracted result for DAPA-HF (NCT03036124) on cv_death.

- OK  [factual] DELIVER (NCT03619213): cv death, hazard ratio 0.88 (0.74 to 1.05), p 0.1678 [S1].
- OK  [absence] Not found: No extracted result for DAPA-HF (NCT03036124) on cv_death.

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 1)] · 1.23 s · prompt tokens 1092 · output tokens 88

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] In DAPA-HF, the CV death component of the primary endpoint included death of undetermined cause, whereas in DELIVER, it excluded death of undetermined cause.  ← no valid citation; trial not in the cited source: NCT03036124, NCT03619213
- NO  [factual] The hazard ratio for cardiovascular death in DAPA-HF was 0.88 (0.74 to 1.05), while in DELIVER, it was 0.75 (0.65 to 0.85).  ← no valid citation; number(s) not in the cited source: 0.88, 0.74, 1.05, 0.75, 0.65, 0.85; trial not in the cited source: NCT03036124, NCT03619213

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **partial** · support 1.0 · rounds [(5, 1, 1)] · 0.81 s · prompt tokens 1092 · output tokens 47

> In DELIVER, the hazard ratio for cardiovascular death was 0.88 (95% CI 0.74 to 1.05), p = 0.1678 [S1].

- OK  [factual] In DELIVER, the hazard ratio for cardiovascular death was 0.88 (95% CI 0.74 to 1.05), p = 0.1678 [S1].

## How many participants were randomised in NCT03036124?
*D06 · expected `answer`*

**template** · decision **answer** · support 1.0 · rounds [(5, 4, 0)] · 0.00 s · prompt tokens None · output tokens None

> DAPA-HF (NCT03036124): all cause death, hazard ratio 0.83 (0.71 to 0.97), p 0.0217 [S1]. DAPA-HF (NCT03036124): cv death or hhf, hazard ratio 0.75 (0.65 to 0.85), p <0.0001 [S2]. DAPA-HF (NCT03036124): cv death or worsening hf, hazard ratio 0.74 (0.65 to 0.85), p <0.0001 [S3]. DAPA-HF (NCT03036124): egfr, hazard ratio 0.71 (0.44 to 1.16), p 0.1681 [S4].

- OK  [factual] DAPA-HF (NCT03036124): all cause death, hazard ratio 0.83 (0.71 to 0.97), p 0.0217 [S1].  ← NLI warning: the cited source may contradict the claim (p=0.70)
- OK  [factual] DAPA-HF (NCT03036124): cv death or hhf, hazard ratio 0.75 (0.65 to 0.85), p <0.0001 [S2].
- OK  [factual] DAPA-HF (NCT03036124): cv death or worsening hf, hazard ratio 0.74 (0.65 to 0.85), p <0.0001 [S3].  ← NLI warning: the cited source may contradict the claim (p=0.58)
- OK  [factual] DAPA-HF (NCT03036124): egfr, hazard ratio 0.71 (0.44 to 1.16), p 0.1681 [S4].

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 0.51 s · prompt tokens 1223 · output tokens 36

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] 2373 + 2371 = 4744 participants were randomised in NCT03036124 [S1].  ← number(s) not in the cited source: 4744

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **partial** · support 0.5 · rounds [(5, 1, 0)] · 0.90 s · prompt tokens 1223 · output tokens 52

> However, based on the results provided, approximately 2373 participants were included in the study. [S1]

- NO  [factual] The registry for NCT03036124 does not provide specific numbers on the total number of participants randomized.  ← no valid citation; trial not in the cited source: NCT03036124
- OK  [factual] However, based on the results provided, approximately 2373 participants were included in the study. [S1]

## EMPULSE NT-proBNP change at day 30
*D07 · expected `answer`*

**template** · decision **answer** · support 1.0 · rounds [(5, 1, 0)] · 0.00 s · prompt tokens None · output tokens None

> EMPULSE (NCT04157751): nt probnp, adjusted geometric mean ratio 0.9 (0.82 to 0.98), p 0.0176 [S1].

- OK  [factual] EMPULSE (NCT04157751): nt probnp, adjusted geometric mean ratio 0.9 (0.82 to 0.98), p 0.0176 [S1].  ← NLI warning: the cited source may contradict the claim (p=0.92)

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 1.05 s · prompt tokens 865 · output tokens 75

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] The HR for the change in KCCQ-TSS from baseline to day 90 in the empagliflozin group was 0.90 (95% CI 0.82 to 0.98).  ← no valid citation; number(s) not in the cited source: 90, 0.9, 0.82, 0.98
- NO  [factual] This indicates a significant improvement in KCCQ-TSS compared to the placebo group after 90 days of treatment.  ← no valid citation; number(s) not in the cited source: 90

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **partial** · support 0.5 · rounds [(5, 1, 0)] · 1.49 s · prompt tokens 865 · output tokens 88

> This indicates that patients receiving 10 mg of Empagliflozin had a lower NT-proBNP level compared to those on placebo at day 30. [S2]

- NO  [factual] In EMPULSE, the change in NT-proBNP concentration from baseline to day 30 was an adjusted geometric mean ratio of 0.90 (95% CI 0.82 to 0.98).  ← no valid citation; number(s) not in the cited source: 30, 0.9, 0.82, 0.98; trial not in the cited source: NCT04157751
- OK  [factual] This indicates that patients receiving 10 mg of Empagliflozin had a lower NT-proBNP level compared to those on placebo at day 30. [S2]

## Are higher endothelin-1 levels bad news for HFrEF patients in DAPA-HF?
*D08 · expected `answer`*

**template** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.00 s · prompt tokens None · output tokens None

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The sources do not contain this information.

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 0.38 s · prompt tokens 692 · output tokens 27

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] No, higher endothelin-1 levels were not considered a negative news item for HFrEF patients in DAPA-HF.  ← no valid citation; number(s) not in the cited source: 1; trial not in the cited source: NCT03036124

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **answer** · support 1.0 · rounds [(5, 2, 0)] · 1.44 s · prompt tokens 692 · output tokens 85

> Yes, higher baseline endothelin-1 concentration was independently associated with worse clinical outcomes and more rapid decline in kidney function in DAPA-HF [S2]. Additionally, the study noted that the benefit of dapagliflozin was consistent across the range of ET-1 concentrations measured, suggesting that lower ET-1 levels did not negate its benefits in HFrEF patients [S2]. [S2]

- OK  [factual] Yes, higher baseline endothelin-1 concentration was independently associated with worse clinical outcomes and more rapid decline in kidney function in DAPA-HF [S2].
- OK  [factual] Additionally, the study noted that the benefit of dapagliflozin was consistent across the range of ET-1 concentrations measured, suggesting that lower ET-1 levels did not

## Which trials reached primary completion in 2020?
*D09 · expected `answer`*

**template** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.00 s · prompt tokens None · output tokens None

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The sources do not contain this information.

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 0.49 s · prompt tokens 752 · output tokens 35

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] The trials reaching primary completion in 2020 were NCT03036124 and NCT00000000.  ← no valid citation; number(s) not in the cited source: 2020; trial not in the cited source: NCT00000000, NCT03036124

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **answer** · support 1.0 · rounds [(5, 1, 0)] · 0.59 s · prompt tokens 752 · output tokens 34

> The registry NCT03036124 reached its primary completion date in 2019-07-17 [S2].

- OK  [factual] The registry NCT03036124 reached its primary completion date in 2019-07-17 [S2].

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

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 0.87 s · prompt tokens 803 · output tokens 63

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] NCT03036124, NCT03619213, NCT03877224, NCT03877237, NCT04564742 are sponsored by AstraZeneca.  ← no valid citation; trial not in the cited source: NCT03036124, NCT03619213, NCT03877224, NCT03877237, NCT04564742

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 1.19 s · prompt tokens 803 · output tokens 69

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] The trials sponsored by AstraZeneca are listed as follows: [NCT03036124] [NCT03619213] [NCT03877224] [NCT03877237] [NCT04564742]  ← no valid citation; trial not in the cited source: NCT03036124, NCT03619213, NCT03877224, NCT03877237, NCT04564742

## Compare first HHF hazard ratios between EMPEROR-Reduced and EMPEROR-Preserved
*D11 · expected `answer`*

**template** · decision **answer** · support 1.0 · rounds [(5, 2, 0)] · 0.00 s · prompt tokens None · output tokens None

> EMPEROR-Preserved (NCT03057951): hhf, hazard ratio 0.71 (0.6 to 0.83), p <0.0001 [S1]. EMPEROR-Reduced (NCT03057977): hhf, hazard ratio 0.69 (0.59 to 0.81), p <0.0001 [S2]. Not found: Known corpus gap: EMPEROR-Preserved: the FDA review exists (NDA 204629 SUPPL-33, approved 02/24/2022) and was downloaded, but its text layer is not machine-readable (text quality 0.03 with both pypdf and pdfminer.six; the fonts carry no Unicode mapping). It would need OCR, so it is excluded and documented instead of indexed as gibberish. Not found: Known corpus gap: EMPEROR-Reduced: FDA approved the HFrEF indication as NDA 204629 SUPPL-26 (Efficacy-New Indication, 08/18/2021), but Drugs@FDA lists no review document for that supplement (checked 2026-12-13), so there is no FDA review in the corpus.

- OK  [factual] EMPEROR-Preserved (NCT03057951): hhf, hazard ratio 0.71 (0.6 to 0.83), p <0.0001 [S1].
- OK  [factual] EMPEROR-Reduced (NCT03057977): hhf, hazard ratio 0.69 (0.59 to 0.81), p <0.0001 [S2].
- OK  [absence] Not found: Known corpus gap: EMPEROR-Preserved: the FDA review exists (NDA 204629 SUPPL-33, approved 02/24/2022) and was downloaded, but its text layer is not machine-rea
- OK  [connective] It would need OCR, so it is excluded and documented instead of indexed as gibberish.
- OK  [absence] Not found: Known corpus gap: EMPEROR-Reduced: FDA approved the HFrEF indication as NDA 204629 SUPPL-26 (Efficacy-New Indication, 08/18/2021), but Drugs@FDA lists no revie

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 0.96 s · prompt tokens 1331 · output tokens 68

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] The hazard ratio for the primary outcome in EMPEROR-Reduced was 0.69 (0.59 to 0.81), indicating a lower hazard compared to EMPEROR-Preserved (0.71, 0.6 to 0.83) [S2][S3].  ← number(s) not in the cited source: 0.71, 0.6, 0.83

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **answer** · support 1.0 · rounds [(5, 2, 0)] · 2.30 s · prompt tokens 1331 · output tokens 135

> In EMPEROR-Preserved (NCT03057951), the hazard ratio for the occurrence of adjudicated hospitalizations due to heart failure (hhf) was 0.71 (95% CI 0.60 to 0.83), p <0.0001 [S1]. In EMPEROR-Reduced (NCT03057977), the corresponding hazard ratio was 0.69 (95% CI 0.59 to 0.81), p <0.0001 [S2]. [S1]

- OK  [factual] In EMPEROR-Preserved (NCT03057951), the hazard ratio for the occurrence of adjudicated hospitalizations due to heart failure (hhf) was 0.71 (95% CI 0.60 to 0.83), p <0.00
- OK  [factual] In EMPEROR-Reduced (NCT03057977), the corresponding hazard ratio was 0.69 (95% CI 0.59 to 0.81), p <0.0001 [S2]. [S1]  ← NLI warning: the cited source may contradict the claim (p=0.89)

## DAPA-HF reports 0.74 and 0.75 for its composite endpoints. Contradiction?
*D12 · expected `flag_terminology`*

**template** · decision **answer** · support 1.0 · rounds [(5, 7, 0)] · 0.00 s · prompt tokens None · output tokens None

> DAPA-HF (NCT03036124): cv death or hhf, hazard ratio 0.75 (0.65 to 0.85), p <0.0001 [S1]. DAPA-HF (NCT03036124): cv death or worsening hf, hazard ratio 0.74 (0.65 to 0.85), p <0.0001 [S2]. DAPA-HF (NCT03036124): total hhf and cv death, rate ratio 0.75 (0.65 to 0.88), p 0.0002 [S3]. DAPA-HF (NCT03036124): hazard ratio 0.72 (0.63 to 0.83) (different population / subgroup / analysis set) [S4]. DAPA-HF (NCT03036124): hazard ratio 0.85 (0.74 to 0.96) (different population / subgroup / analysis set) [S4]. DAPA-HF (NCT03036124): hazard ratio 0.9 (0.74 to 1.09) (different population / subgroup / analysis set) [S5]. DAPA-HF (NCT03036124): hazard ratio 0.63 (0.52 to 0.75) (different population / subgroup / analysis set) [S5].

- OK  [factual] DAPA-HF (NCT03036124): cv death or hhf, hazard ratio 0.75 (0.65 to 0.85), p <0.0001 [S1].
- OK  [factual] DAPA-HF (NCT03036124): cv death or worsening hf, hazard ratio 0.74 (0.65 to 0.85), p <0.0001 [S2].  ← NLI warning: the cited source may contradict the claim (p=0.58)
- OK  [factual] DAPA-HF (NCT03036124): total hhf and cv death, rate ratio 0.75 (0.65 to 0.88), p 0.0002 [S3].
- OK  [factual] DAPA-HF (NCT03036124): hazard ratio 0.72 (0.63 to 0.83) (different population / subgroup / analysis set) [S4].
- OK  [factual] DAPA-HF (NCT03036124): hazard ratio 0.85 (0.74 to 0.96) (different population / subgroup / analysis set) [S4].
- OK  [factual] DAPA-HF (NCT03036124): hazard ratio 0.9 (0.74 to 1.09) (different population / subgroup / analysis set) [S5].  ← NLI warning: the cited source may contradict the claim (p=0.67)
- OK  [factual] DAPA-HF (NCT03036124): hazard ratio 0.63 (0.52 to 0.75) (different population / subgroup / analysis set) [S5].  ← NLI warning: the cited source may contradict the claim (p=0.81)

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.14 s · prompt tokens 1730 · output tokens 9

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The sources do not contain this information.

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.20 s · prompt tokens 1730 · output tokens 9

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

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support None · rounds [(5, 0, 1)] · 0.37 s · prompt tokens 989 · output tokens 26

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The effect of empagliflozin on stroke in EMPEROR-Preserved was not reported in the available data.

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 1)] · 1.50 s · prompt tokens 989 · output tokens 88

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] The results indicate that there was no statistically significant difference in the occurrence of stroke between the empagliflozin group and the placebo group in EMPEROR-P  ← no valid citation; trial not in the cited source: NCT03057951
- NO  [factual] Specifically, the hazard ratio for the primary outcome was 0.98 (95% CI 0.75 to 1.29), indicating no increased risk of stroke associated with empagliflozin use. [S2]  ← number(s) not in the cited source: 0.98, 0.75, 1.29

## How many DAPA-HF patients were iron deficient?
*D14 · expected `answer`*

**template** · decision **answer** · support 1.0 · rounds [(5, 3, 0)] · 0.00 s · prompt tokens None · output tokens None

> DAPA-HF (NCT03036124): cv death or worsening hf, hazard ratio 0.74 (0.65 to 0.85) [S1]. DAPA-HF (NCT03036124): hazard ratio 0.74 (0.58 to 0.92) (different population / subgroup / analysis set) [S2]. DAPA-HF (NCT03036124): hazard ratio 0.81 (0.63 to 1.03), p 0.59 (different population / subgroup / analysis set) [S1].

- OK  [factual] DAPA-HF (NCT03036124): cv death or worsening hf, hazard ratio 0.74 (0.65 to 0.85) [S1].
- OK  [factual] DAPA-HF (NCT03036124): hazard ratio 0.74 (0.58 to 0.92) (different population / subgroup / analysis set) [S2].
- OK  [factual] DAPA-HF (NCT03036124): hazard ratio 0.81 (0.63 to 1.03), p 0.59 (different population / subgroup / analysis set) [S1].

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.13 s · prompt tokens 1311 · output tokens 9

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The sources do not contain this information.

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 1.76 s · prompt tokens 1311 · output tokens 102

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] Based on the provided notes, the study did not specify how many patients in the DAPA-HF trial were iron deficient.  ← no valid citation; trial not in the cited source: NCT03036124
- OK  [connective] However, it mentions that the results showed a consistent benefit of dapagliflozin across both iron-deficient and iron-replete patients, indicating that the majority of p
- OK  [connective] Therefore, while exact numbers are not given, it can be inferred that most patients likely met the criteria for inclusion based on the definitions used in the analysis.

## Did empagliflozin cause more serious side effects than placebo in patients hospitalised for heart failure?
*D15 · expected `answer`*

**template** · decision **abstain** · support None · rounds [(5, 0, 0)] · 0.00 s · prompt tokens None · output tokens None

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [absence] The sources do not contain this information.

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 0.75 s · prompt tokens 920 · output tokens 54

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] The registry NCT03057977 did not provide specific data on serious adverse events in patients hospitalized for heart failure.  ← no valid citation; trial not in the cited source: NCT03057977
- OK  [connective] Therefore, we cannot definitively state whether empagliflozin caused more serious side effects than placebo in these patients.

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 1.63 s · prompt tokens 920 · output tokens 95

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- OK  [connective] Yes, empagliflozin was associated with more serious adverse events compared to placebo in patients hospitalized for heart failure.
- NO  [factual] Specifically, the study found that 43.6% of empagliflozin-treated patients experienced serious adverse events, while only 32.3% of placebo-treated patients did so.  ← no valid citation; number(s) not in the cited source: 43.6, 32.3
- OK  [connective] This indicates that empagliflozin may be associated with an increased risk of serious adverse events in this population. [S3]

## the DELIVER hazard ratio one
*app query*

**template** · decision **answer** · support 1.0 · rounds [(5, 9, 0)] · 0.00 s · prompt tokens None · output tokens None

> DELIVER (NCT03619213): all cause death, hazard ratio 0.94 (0.83 to 1.07), p 0.3425 [S1]. DELIVER (NCT03619213): cv death, hazard ratio 0.88 (0.74 to 1.05), p 0.1678 [S2]. DELIVER (NCT03619213): cv death or worsening hf, hazard ratio 0.82 (0.73 to 0.92), p 0.0008 [S3]. DELIVER (NCT03619213): total hhf and cv death, rate ratio 0.77 (0.67 to 0.89), p 0.0003 [S4]. DELIVER (NCT03619213): worsening hf, hazard ratio 0.84 (0.61 to 1.14) (subgroup analysis) [S5]. DELIVER (NCT03619213): hazard ratio 0.62 (0.41 to 0.96) (different population / subgroup / analysis set) [S5]. DELIVER (NCT03619213): hazard ratio 0.83 (0.73 to 0.95), p 0.0085 (different population / subgroup / analysis set) [S6]. DELIVER (NCT03619213): hazard ratio 0.74 (0.56 to 0.97) (different population / subgroup / analysis set) [S5]. DELIVER (NCT03619213): rate ratio 0.68 (0.5 to 0.94) (different population / subgroup / analysis set) [S5].

- OK  [factual] DELIVER (NCT03619213): all cause death, hazard ratio 0.94 (0.83 to 1.07), p 0.3425 [S1].
- OK  [factual] DELIVER (NCT03619213): cv death, hazard ratio 0.88 (0.74 to 1.05), p 0.1678 [S2].
- OK  [factual] DELIVER (NCT03619213): cv death or worsening hf, hazard ratio 0.82 (0.73 to 0.92), p 0.0008 [S3].  ← NLI warning: the cited source may contradict the claim (p=0.66)
- OK  [factual] DELIVER (NCT03619213): total hhf and cv death, rate ratio 0.77 (0.67 to 0.89), p 0.0003 [S4].
- OK  [factual] DELIVER (NCT03619213): worsening hf, hazard ratio 0.84 (0.61 to 1.14) (subgroup analysis) [S5].
- OK  [factual] DELIVER (NCT03619213): hazard ratio 0.62 (0.41 to 0.96) (different population / subgroup / analysis set) [S5].
- OK  [factual] DELIVER (NCT03619213): hazard ratio 0.83 (0.73 to 0.95), p 0.0085 (different population / subgroup / analysis set) [S6].
- OK  [factual] DELIVER (NCT03619213): hazard ratio 0.74 (0.56 to 0.97) (different population / subgroup / analysis set) [S5].
- OK  [factual] DELIVER (NCT03619213): rate ratio 0.68 (0.5 to 0.94) (different population / subgroup / analysis set) [S5].

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 1.06 s · prompt tokens 1961 · output tokens 74

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] The hazard ratio for the primary composite endpoint in the DELIVER trial was 0.83 (95% CI 0.73 to 0.95), indicating a significant reduction in the risk of cardiovascular   ← no valid citation; number(s) not in the cited source: 0.83, 0.73, 0.95, 0.0085; trial not in the cited source: NCT03619213

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **answer** · support 1.0 · rounds [(5, 1, 0)] · 0.95 s · prompt tokens 1961 · output tokens 53

> The DELIVER study showed a hazard ratio of 0.88 (95% CI 0.74 to 1.05) for cardiovascular death, which was statistically significant at p=0.1678 [S2].

- OK  [factual] The DELIVER study showed a hazard ratio of 0.88 (95% CI 0.74 to 1.05) for cardiovascular death, which was statistically significant at p=0.1678 [S2].

## which trials used a win ratio
*app query*

**template** · decision **answer** · support 1.0 · rounds [(5, 7, 0)] · 0.00 s · prompt tokens None · output tokens None

> DELIVER (NCT03619213): clinical benefit, win ratio 1.11 (1.03 to 1.21) [S1]. EMPULSE (NCT04157751): clinical benefit, win ratio 1.36 (1.09 to 1.68), p 0.0027 [S2]. DAPA-MI (NCT04564742): clinical benefit, win ratio 1.34 (1.2 to 1.5), p <0.001 [S3]. EMPULSE (NCT04157751): win ratio 1.36 (1.09 to 1.68), p 0.0054 (same estimate, reported differently) [S4]. NCT03619213 -reports_effect_on-> clinical_benefit [S7]. NCT04157751 -reports_effect_on-> clinical_benefit [S8]. NCT04564742 -reports_effect_on-> clinical_benefit [S9]. Not found: Known corpus gap: DAPA-MI: no open-access publication linked from the registry (deliberate gap).

- OK  [factual] DELIVER (NCT03619213): clinical benefit, win ratio 1.11 (1.03 to 1.21) [S1].
- OK  [factual] EMPULSE (NCT04157751): clinical benefit, win ratio 1.36 (1.09 to 1.68), p 0.0027 [S2].
- OK  [factual] DAPA-MI (NCT04564742): clinical benefit, win ratio 1.34 (1.2 to 1.5), p <0.001 [S3].  ← NLI warning: the cited source may contradict the claim (p=0.55)
- OK  [factual] EMPULSE (NCT04157751): win ratio 1.36 (1.09 to 1.68), p 0.0054 (same estimate, reported differently) [S4].  ← NLI warning: the cited source may contradict the claim (p=0.99)
- OK  [factual] NCT03619213 -reports_effect_on-> clinical_benefit [S7].
- OK  [factual] NCT04157751 -reports_effect_on-> clinical_benefit [S8].
- OK  [factual] NCT04564742 -reports_effect_on-> clinical_benefit [S9].
- OK  [absence] Not found: Known corpus gap: DAPA-MI: no open-access publication linked from the registry (deliberate gap).

**hf:Qwen/Qwen2.5-0.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 3.08 s · prompt tokens 1678 · output tokens 220

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] The trials that used a win ratio include: [NCT03619213](DELIVER), where the win ratio was 1.11 (1.03 to 1.21) [NCT04157751](EMPULSE), where the win ratio was 1.36 (1.09 t  ← no valid citation; number(s) not in the cited source: 1.11, 1.03, 1.21, 1.36, 1.09, 1.68, 1.34, 1.2, 1.5, 1.36, 1.09, 1.68, 1.34, 1.2, 1.5, 1.34, 1.2; trial not in the cited source: NCT03619213, NCT04157751, NCT04564742

**hf:Qwen/Qwen2.5-1.5B-Instruct** · decision **abstain** · support 0.0 · rounds [(5, 0, 0)] · 3.03 s · prompt tokens 1678 · output tokens 177

> The corpus does not contain enough verified evidence to answer this question. See 'Missing information' for what was looked for.

- NO  [factual] The trials that used a win ratio include DELIVER (NCT03619213), EMPULSE (NCT04157751), and DAPA-MI (NCT04564742).  ← no valid citation; trial not in the cited source: NCT03619213, NCT04157751, NCT04564742
- NO  [factual] Specifically, the results show: - For DELIVER, the win ratio was 1.11 (95% CI: 1.03, 1.21).  ← no valid citation; number(s) not in the cited source: 1.11, 1.03, 1.21; trial not in the cited source: NCT03619213
- NO  [factual] For EMPULSE, the win ratio was 1.36 (95% CI: 1.09, 1.68).  ← no valid citation; number(s) not in the cited source: 1.36, 1.09, 1.68; trial not in the cited source: NCT04157751
- NO  [factual] For DAPA-MI, the win ratio was 1.34 (95% CI: 1.20, 1.50).  ← no valid citation; number(s) not in the cited source: 1.34, 1.2, 1.5; trial not in the cited source: NCT04564742
- OK  [connective] These win ratios indicate the relative improvement in outcomes favoring the treatment groups over the control group.

