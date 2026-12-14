# Evaluation set verification checklist (for the student)

The AI drafted every item from the corpus database. **Nothing counts as verified until you tick it.** The brief requires
"independently verified reference answers": check each item against the ORIGINAL source (the link), not against this
project's output. Budget: ~3 minutes per item.

Sources: registry links open ClinicalTrials.gov (Results tab). FDA links open the Drugs@FDA page for NDA 202293:
open the review named by the doc id (Orig1s026 = DELIVER supplement, Orig1s020 = DAPA-HF supplement), or the local
PDF in data/raw/fda/. Publications open on PMC. Ctrl+F the quoted snippet (numbers are the fastest anchor).

For each item:
1. Open the source link(s) and find the quoted snippet. Is it really there, for the right trial (check the NCT id and trial name)?
2. Does the reference answer say only what the sources say? Numbers, CI, p-value, direction (drug vs placebo), population/analysis set?
3. Is the query answerable as the type says? For `unanswerable`: search the corpus folder yourself to confirm the information is absent.
4. Tick the box, or write the correction under the item. Then set `"verified": true, "verified_by": "<your name>"` for that id in
   `eval/queries.jsonl`, or run `python -m eval.mark_verified --by "<your name>" T01 T02 ...` (only you run this).

Behaviour codes: `answer`; `answer_with_scope_note` (answer + say why numbers are not directly comparable); `flag_scope`,
`flag_terminology`, `flag_reporting` (apparent conflict that is NOT a genuine contradiction: say which kind); `consistent`
(sources agree); `partial_missing` (give what exists, say what is missing); `abstain` (say it is not in the corpus).

Also check the automatic registry cross-check: `python -m eval.check_registry_answers` re-reads the raw registry JSON
(independently of the ingestion pipeline) and compares every registry number in the reference answers.

## Test set (never used for tuning)

### - [x] T01 · exact · expected: `answer`

**Query:** What hazard ratio did NCT03057977 report for its primary composite outcome?

**Reference answer:** EMPEROR-Reduced (NCT03057977): HR 0.75 (95.04% CI 0.65 to 0.86), p<0.0001, randomised set; empagliflozin 10 mg vs placebo (registry lists the groups as 'Placebo vs 10 mg Empagliflozin').

- `registry:NCT03057977` · Results: primary outcome: Time to the First Event of Adjudicated Cardi · [https://clinicaltrials.gov/study/NCT03057977](https://clinicaltrials.gov/study/NCT03057977)  
  > Hazard Ratio (HR) 0.75 (95.04% CI 0.65 to 0.86)

Correction / comment: 

### - [x] T02 · exact · expected: `answer`

**Query:** In NCT03036124, what was the hazard ratio for all-cause mortality?

**Reference answer:** DAPA-HF: HR 0.83 (95% CI 0.71 to 0.97), p=0.0217 (276 vs 329 deaths, dapagliflozin vs placebo).

- `registry:NCT03036124` · Results: secondary outcome: Subjects Included in the Endpoint of All-c · [https://clinicaltrials.gov/study/NCT03036124](https://clinicaltrials.gov/study/NCT03036124)  
  > Hazard Ratio (HR) 0.83 (95% CI 0.71 to 0.97); p-value 0.0217

Correction / comment: 

### - [ ] T03 · exact · expected: `answer`

**Query:** How many participants were enrolled in trial D169CE00001?

**Reference answer:** D169CE00001 is DELIVER (NCT03619213): 6263 participants enrolled (3131 dapagliflozin 10 mg, 3132 placebo).

- `registry:NCT03619213` · Study overview · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Enrollment: 6263 (ACTUAL)
- `registry:NCT03619213` · Results: participant flow · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > STARTED: Dapa 10 mg: 3131 | Placebo: 3132

Correction / comment: Enrollment 6263 correct, but DELIVER's registry ID is D169CC00001, not D169CE00001 as in the query. Query/reference ID needs correcting before this item can be verified.

### - [x] T04 · exact · expected: `answer`

**Query:** EMPULSE win ratio for clinical benefit

**Reference answer:** EMPULSE primary outcome (hierarchical clinical benefit): win ratio 1.36 (95% CI 1.09 to 1.68).

- `registry:NCT04157751` · Results: primary outcome: Percentage of Pairwise Comparisons With Wins · [https://clinicaltrials.gov/study/NCT04157751](https://clinicaltrials.gov/study/NCT04157751)  
  > 1.36 (95% CI 1.09 to 1.68)
- `publication:PMC8938265` · Abstract · [https://pmc.ncbi.nlm.nih.gov/articles/PMC8938265/](https://pmc.ncbi.nlm.nih.gov/articles/PMC8938265/)  
  > stratified win ratio, 1.36; 95% confidence interval, 1.09-1.68

Correction / comment: 

### - [x] T05 · exact · expected: `answer`

**Query:** What was the win ratio for the hierarchical primary composite endpoint in DAPA-MI?

**Reference answer:** DAPA-MI (NCT04564742), full analysis set: win ratio 1.34 (95% CI 1.20 to 1.50), p<0.001, dapagliflozin 10 mg vs placebo.

- `registry:NCT04564742` · Results: primary outcome: Analysis of the Hierarchical Primary Composi · [https://clinicaltrials.gov/study/NCT04564742](https://clinicaltrials.gov/study/NCT04564742)  
  > Win Ratio (WR) 1.34 (95% CI 1.20 to 1.50); p-value <0.001

Correction / comment: 

### - [x] T06 · exact · expected: `answer`

**Query:** Hazard ratio for time to first adjudicated hospitalisation for heart failure in EMPEROR-Reduced

**Reference answer:** EMPEROR-Reduced: HR 0.69 (95% CI 0.59 to 0.81), p<0.0001 (time to first adjudicated HHF).

- `registry:NCT03057977` · Results: secondary outcome: Time to First Adjudicated Hospitalisation  · [https://clinicaltrials.gov/study/NCT03057977](https://clinicaltrials.gov/study/NCT03057977)  
  > Hazard Ratio (HR) 0.69 (95% CI 0.59 to 0.81)

Correction / comment: 

### - [x] T07 · exact · expected: `answer`

**Query:** What did EMPEROR-Reduced report for the composite renal endpoint (chronic dialysis, renal transplant or sustained eGFR reduction)?

**Reference answer:** HR 0.50 (95% CI 0.32 to 0.77), p=0.0019, empagliflozin vs placebo.

- `registry:NCT03057977` · Results: secondary outcome: Time to First Event in Composite Renal End · [https://clinicaltrials.gov/study/NCT03057977](https://clinicaltrials.gov/study/NCT03057977)  
  > Hazard Ratio (HR) 0.50 (95% CI 0.32 to 0.77)

Correction / comment: 

### - [x] T08 · exact · expected: `answer`

**Query:** DELIVER all-cause mortality hazard ratio

**Reference answer:** DELIVER: HR 0.94 (95% CI 0.83 to 1.07), p=0.3425; not statistically significant.

- `registry:NCT03619213` · Results: secondary outcome: Subjects Included in the Endpoint of All-c · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Hazard Ratio (HR) 0.94 (95% CI 0.83 to 1.07)

Correction / comment: 

### - [ ] T09 · exact · expected: `answer`

**Query:** In EMPEROR-Preserved, what was the effect on first and recurrent adjudicated heart failure hospitalisations?

**Reference answer:** HR 0.73 (95% CI 0.61 to 0.88), p=0.0009, empagliflozin vs placebo (occurrence of adjudicated HHF, first and recurrent).

- `registry:NCT03057951` · Results: secondary outcome: Occurrence of Adjudicated Hospitalisation  · [https://clinicaltrials.gov/study/NCT03057951](https://clinicaltrials.gov/study/NCT03057951)  
  > Hazard Ratio (HR) 0.73 (95.03% CI 0.61 to 0.88)

Correction / comment: Registry gives 95.03% CI (not 95%); values 0.61-0.88 and p=0.0009 correct. Reference CI level needs correcting.

### - [x] T10 · exact · expected: `answer`

**Query:** KCCQ total symptom score median difference in DETERMINE-Reduced at week 16

**Reference answer:** DETERMINE-Reduced (NCT03877237): Hodges-Lehmann median difference vs placebo 4.23 (95% CI 0.96 to 8.22), p=0.02164.

- `registry:NCT03877237` · Results: primary outcome: Change From Baseline in Kansas-City Cardiomy · [https://clinicaltrials.gov/study/NCT03877237](https://clinicaltrials.gov/study/NCT03877237)  
  > 4.23 (95% CI 0.96 to 8.22)

Correction / comment: 

### - [ ] T11 · exact · expected: `answer`

**Query:** What dose of dapagliflozin was given in DAPA-HF?

**Reference answer:** 10 mg or 5 mg tablets once daily, oral; placebo matched dapagliflozin 10 mg or 5 mg.

- `registry:NCT03036124` · Arms and interventions · [https://clinicaltrials.gov/study/NCT03036124](https://clinicaltrials.gov/study/NCT03036124)  
  > 10 mg or 5 mg tablets given once daily, per oral use

Correction / comment: 

### - [ ] T12 · exact · expected: `answer`

**Query:** What c-statistic did the EMPEROR-Reduced primary outcome risk score achieve?

**Reference answer:** c-statistic 0.73 for the primary outcome risk score (biomarker-driven prognostic model, EMPEROR-Reduced).

- `publication:PMC8599073` · Abstract > Methods and results · [https://pmc.ncbi.nlm.nih.gov/articles/PMC8599073/](https://pmc.ncbi.nlm.nih.gov/articles/PMC8599073/)  
  > The primary outcome risk score discriminated well ( c -statistic = 0.73)

Correction / comment: 

### - [ ] T13 · semantic · expected: `answer`

**Query:** Is dapagliflozin less helpful for frailer patients with mildly reduced or preserved ejection fraction?

**Reference answer:** No. In DELIVER the effect on the primary end point was consistent across frailty classes: HR 0.85 (0.68-1.06), 0.89 (0.74-1.08) and 0.74 (0.61-0.91) from class 1 to 3, P interaction 0.40.

- `publication:PMC9815819` · Abstract > Results: · [https://pmc.ncbi.nlm.nih.gov/articles/PMC9815819/](https://pmc.ncbi.nlm.nih.gov/articles/PMC9815819/)  
  > was 0.85 (95% CI, 0.68-1.06), 0.89 (0.74-1.08), and 0.74 (0.61-0.91), respectively ( P interaction =0.40)

Correction / comment: 

### - [ ] T14 · semantic · expected: `answer`

**Query:** Does a person's blood pressure change how well empagliflozin works when the heart's pumping is preserved?

**Reference answer:** No meaningful moderation: in EMPEROR-Preserved, empagliflozin was effective and safe without SBP meaningfully moderating its treatment effects.

- `publication:PMC9890225` · Abstract > Conclusion · [https://pmc.ncbi.nlm.nih.gov/articles/PMC9890225/](https://pmc.ncbi.nlm.nih.gov/articles/PMC9890225/)  
  > empagliflozin was effective and safe without SBP meaningfully moderating empagliflozin’s treatment effects

Correction / comment: 

### - [ ] T15 · semantic · expected: `answer`

**Query:** Did starting empagliflozin in hospital make patients' heart failure symptoms better?

**Reference answer:** Yes. In EMPULSE, at day 90 KCCQ-TSS improved more with empagliflozin: placebo-adjusted mean difference 4.45 (95% CI 0.32-8.59), P=0.03; benefits seen from day 15.

- `publication:PMC9311476` · Abstract > Results: · [https://pmc.ncbi.nlm.nih.gov/articles/PMC9311476/](https://pmc.ncbi.nlm.nih.gov/articles/PMC9311476/)  
  > 4.45 [95% CI, 0.32-8.59], P =0.03

Correction / comment: 

### - [ ] T16 · semantic · expected: `answer`

**Query:** Does low iron change whether dapagliflozin works in heart failure with reduced ejection fraction?

**Reference answer:** No. In DAPA-HF the effect on the primary outcome was consistent in iron-deficient vs iron-replete patients: HR 0.74 (0.58-0.92) vs 0.81 (0.63-1.03), P-interaction 0.59.

- `publication:PMC9508991` · Abstract > Results: · [https://pmc.ncbi.nlm.nih.gov/articles/PMC9508991/](https://pmc.ncbi.nlm.nih.gov/articles/PMC9508991/)  
  > hazard ratio, 0.74 [95% CI, 0.58-0.92] versus 0.81 [95% CI, 0.63-1.03]; P -interaction=0.59

Correction / comment: 

### - [ ] T17 · semantic · expected: `answer`

**Query:** Did people on dapagliflozin move more in daily life according to wearable activity trackers?

**Reference answer:** Yes, on some measures. Pooled DETERMINE accelerometer substudy (211 patients): +778 steps (95% CI 240-1315), +0.16 h moderate-to-vigorous activity; no difference in other accelerometer outcomes; 6MWD was not improved.

- `publication:PMC11472896` · Abstract > RESULTS: · [https://pmc.ncbi.nlm.nih.gov/articles/PMC11472896/](https://pmc.ncbi.nlm.nih.gov/articles/PMC11472896/)  
  > the number of steps (between-group difference, 778 [95% CI, 240-1315])

Correction / comment: 

### - [ ] T18 · semantic · expected: `answer`

**Query:** In which parts of the world did empagliflozin seem to help most in HFrEF?

**Reference answer:** EMPEROR-Reduced: benefit most pronounced in Asia (HR 0.55 primary outcome, 0.41 total HF hospitalisations), intermediate in North and Latin America, least in Europe (0.94, 0.96); interaction P=0.10 for the primary outcome (not significant).

- `publication:PMC8599078` · Results > Influence of region and race/ethnicity on effect of empaglif · [https://pmc.ncbi.nlm.nih.gov/articles/PMC8599078/](https://pmc.ncbi.nlm.nih.gov/articles/PMC8599078/)  
  > least pronounced in Europe (hazard ratios of 0.94 and 0.96, respectively)
- `publication:PMC8599078` · Results > Influence of region and race/ethnicity on effect of empaglif · [https://pmc.ncbi.nlm.nih.gov/articles/PMC8599078/](https://pmc.ncbi.nlm.nih.gov/articles/PMC8599078/)  
  > The treatment-by-region interaction was P = 0.10 for the primary outcome

Correction / comment: 

### - [ ] T19 · semantic · expected: `answer`

**Query:** Does dapagliflozin still work in patients whose ejection fraction has recovered above 40%?

**Reference answer:** Yes. In DELIVER, dapagliflozin reduced the primary composite in HFimpEF (HR 0.74, 95% CI 0.56-0.97), similar to LVEF consistently >40% (HR 0.84, 0.73-0.95), interaction P=0.43.

- `publication:PMC9800271` · Results > Outcomes by HFimpEF status · [https://pmc.ncbi.nlm.nih.gov/articles/PMC9800271/](https://pmc.ncbi.nlm.nih.gov/articles/PMC9800271/)  
  > participants with HFimpEF (HR = 0.74, 95% CI = 0.56-0.97)

Correction / comment: 

### - [x] T20 · temporal · expected: `answer`

**Query:** What was the change in KCCQ total symptom score at 8 months in DELIVER?

**Reference answer:** Mean change 8.3 (dapagliflozin) vs 5.2 (placebo); 1.11 (95% CI 1.03 to 1.21), p=0.0086, method win ratio (labelled 'Rate Ratio' in the registry). Scope: only 1316 vs 1311 patients whose 8-month visit was planned or done before 11 March 2020 (FDA review).

- `registry:NCT03619213` · Results: secondary outcome: Change From Baseline in the KCCQ Total Sym · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Dapa 10 mg: 8.3 (spread 20.3) | Placebo: 5.2 (spread 21.1)
- `registry:NCT03619213` · Results: secondary outcome: Change From Baseline in the KCCQ Total Sym · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Rate Ratio (RR) 1.11 (95% CI 1.03 to 1.21)
- `fda:202293Orig1s026` · 1 Summary of Regulatory Action · [https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=202293](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=202293)  
  > Only 1316 subjects on dapagliflozin and 1311 subjects on placebo had

Correction / comment: 

### - [x] T21 · temporal · expected: `answer`

**Query:** Six-minute walk distance change at week 6 in EMPERIAL-Reduced

**Reference answer:** EMPERIAL-Reduced (NCT03448419), week 6: median difference (Hodges-Lehmann) 0.0 m (95% CI -9.0 to 9.0), p=0.983; no difference.

- `registry:NCT03448419` · Results: secondary outcome: Change From Baseline to Week 6 in Exercise · [https://clinicaltrials.gov/study/NCT03448419](https://clinicaltrials.gov/study/NCT03448419)  
  > Median difference (HL-estimate) 0.0 (95% CI -9.0 to 9.0); p-value 0.9830

Correction / comment: 

### - [x] T22 · temporal · expected: `answer`

**Query:** KCCQ total symptom score at week 12 in EMPERIAL-Preserved

**Reference answer:** EMPERIAL-Preserved (NCT03448406), week 12: median difference 2.08 (95% CI -2.08 to 6.25), p=0.2783; not significant.

- `registry:NCT03448406` · Results: secondary outcome: Change From Baseline to Week 12 in Kansas  · [https://clinicaltrials.gov/study/NCT03448406](https://clinicaltrials.gov/study/NCT03448406)  
  > Median difference (HL-estimate) 2.08 (95% CI -2.08 to 6.25); p-value 0.2783

Correction / comment: 

### - [ ] T23 · temporal · expected: `answer`

**Query:** Which trials first posted results on ClinicalTrials.gov before 2021?

**Reference answer:** Three: DAPA-HF (2020-09-01), EMPERIAL-Reduced (2020-10-22), EMPERIAL-Preserved (2020-12-08).

- `registry:NCT03036124` · Study overview · [https://clinicaltrials.gov/study/NCT03036124](https://clinicaltrials.gov/study/NCT03036124)  
  > Results first posted: 2020-09-01
- `registry:NCT03448419` · Study overview · [https://clinicaltrials.gov/study/NCT03448419](https://clinicaltrials.gov/study/NCT03448419)  
  > Results first posted: 2020-10-22
- `registry:NCT03448406` · Study overview · [https://clinicaltrials.gov/study/NCT03448406](https://clinicaltrials.gov/study/NCT03448406)  
  > Results first posted: 2020-12-08

Correction / comment: 

### - [ ] T24 · temporal · expected: `answer`

**Query:** Which trials started in 2019?

**Reference answer:** DETERMINE-Preserved (start 2019-04-04) and DETERMINE-Reduced (start 2019-04-09).

- `registry:NCT03877224` · Study overview · [https://clinicaltrials.gov/study/NCT03877224](https://clinicaltrials.gov/study/NCT03877224)  
  > Start date: 2019-04-04
- `registry:NCT03877237` · Study overview · [https://clinicaltrials.gov/study/NCT03877237](https://clinicaltrials.gov/study/NCT03877237)  
  > Start date: 2019-04-09

Correction / comment: 

### - [ ] T25 · temporal · expected: `answer`

**Query:** When did EMPEROR-Preserved reach its primary completion date?

**Reference answer:** 2021-04-26 (start 2017-03-02; results first posted 2022-06-06).

- `registry:NCT03057951` · Study overview · [https://clinicaltrials.gov/study/NCT03057951](https://clinicaltrials.gov/study/NCT03057951)  
  > Primary completion date: 2021-04-26

Correction / comment: 

### - [ ] T26 · temporal · expected: `answer`

**Query:** Which trial had the latest primary completion date?

**Reference answer:** DAPA-MI (NCT04564742): primary completion 2023-07-05.

- `registry:NCT04564742` · Study overview · [https://clinicaltrials.gov/study/NCT04564742](https://clinicaltrials.gov/study/NCT04564742)  
  > Primary completion date: 2023-07-05

Correction / comment: 

### - [x] T27 · temporal · expected: `answer`

**Query:** What was the KCCQ total symptom score difference at week 16 in DETERMINE-Preserved?

**Reference answer:** DETERMINE-Preserved (NCT03877224): Hodges-Lehmann median difference 3.16 (95% CI 0.36 to 6.01), p=0.07905.

- `registry:NCT03877224` · Results: primary outcome: Change From Baseline in Kansas-City Cardiomy · [https://clinicaltrials.gov/study/NCT03877224](https://clinicaltrials.gov/study/NCT03877224)  
  > 3.16 (95% CI 0.36 to 6.01)

Correction / comment: 

### - [ ] T28 · relational · expected: `answer`

**Query:** Name every trial whose sponsor is Boehringer Ingelheim.

**Reference answer:** Five: EMPEROR-Reduced, EMPEROR-Preserved, EMPULSE, EMPERIAL-Preserved, EMPERIAL-Reduced (all empagliflozin).

- `registry:NCT03057977` · Study overview · [https://clinicaltrials.gov/study/NCT03057977](https://clinicaltrials.gov/study/NCT03057977)  
  > Sponsor: Boehringer Ingelheim
- `registry:NCT03057951` · Study overview · [https://clinicaltrials.gov/study/NCT03057951](https://clinicaltrials.gov/study/NCT03057951)  
  > Sponsor: Boehringer Ingelheim
- `registry:NCT04157751` · Study overview · [https://clinicaltrials.gov/study/NCT04157751](https://clinicaltrials.gov/study/NCT04157751)  
  > Sponsor: Boehringer Ingelheim
- `registry:NCT03448406` · Study overview · [https://clinicaltrials.gov/study/NCT03448406](https://clinicaltrials.gov/study/NCT03448406)  
  > Sponsor: Boehringer Ingelheim
- `registry:NCT03448419` · Study overview · [https://clinicaltrials.gov/study/NCT03448419](https://clinicaltrials.gov/study/NCT03448419)  
  > Sponsor: Boehringer Ingelheim

Correction / comment: 

### - [ ] T29 · relational · expected: `answer`

**Query:** Which trials used six-minute walk distance as a primary outcome?

**Reference answer:** Four: EMPERIAL-Preserved and EMPERIAL-Reduced (week 12), DETERMINE-Preserved and DETERMINE-Reduced (week 16, one of their primary outcomes).

- `registry:NCT03448406` · Planned outcomes · [https://clinicaltrials.gov/study/NCT03448406](https://clinicaltrials.gov/study/NCT03448406)  
  > Primary outcome: Change From Baseline to Week 12 in Exercise Capacity
- `registry:NCT03448419` · Planned outcomes · [https://clinicaltrials.gov/study/NCT03448419](https://clinicaltrials.gov/study/NCT03448419)  
  > Primary outcome: Change From Baseline to Week 12 in Exercise Capacity
- `registry:NCT03877224` · Results: primary outcome: Change From Baseline in 6-minute Walk Distan · [https://clinicaltrials.gov/study/NCT03877224](https://clinicaltrials.gov/study/NCT03877224)  
  > Outcome measure (primary): Change From Baseline in 6-minute Walk Distance (6MWD) at Week 16
- `registry:NCT03877237` · Results: primary outcome: Change From Baseline in 6-minute Walk Distan · [https://clinicaltrials.gov/study/NCT03877237](https://clinicaltrials.gov/study/NCT03877237)  
  > Outcome measure (primary): Change From Baseline in 6-minute Walk Distance (6MWD) at Week 16

Correction / comment: 

### - [ ] T30 · relational · expected: `answer`

**Query:** Which trials analysed their primary endpoint with a win ratio?

**Reference answer:** EMPULSE (win ratio 1.36) and DAPA-MI (win ratio 1.34).

- `registry:NCT04157751` · Results: primary outcome: Percentage of Pairwise Comparisons With Wins · [https://clinicaltrials.gov/study/NCT04157751](https://clinicaltrials.gov/study/NCT04157751)  
  > 1.36 (95% CI 1.09 to 1.68)
- `registry:NCT04564742` · Results: primary outcome: Analysis of the Hierarchical Primary Composi · [https://clinicaltrials.gov/study/NCT04564742](https://clinicaltrials.gov/study/NCT04564742)  
  > Win Ratio (WR) 1.34 (95% CI 1.20 to 1.50)

Correction / comment: 

### - [x] T31 · relational · expected: `answer`

**Query:** Which empagliflozin trial enrolled patients hospitalised for acute heart failure?

**Reference answer:** EMPULSE (NCT04157751): patients hospitalised for acute heart failure, 530 enrolled, treated up to 90 days.

- `registry:NCT04157751` · Study overview · [https://clinicaltrials.gov/study/NCT04157751](https://clinicaltrials.gov/study/NCT04157751)  
  > Enrollment: 530 (ACTUAL)
- `publication:PMC8938265` · Abstract · [https://pmc.ncbi.nlm.nih.gov/articles/PMC8938265/](https://pmc.ncbi.nlm.nih.gov/articles/PMC8938265/)  
  > 530 patients with a primary diagnosis of acute de novo or decompensated chronic heart failure

Correction / comment: 

### - [ ] T32 · relational · expected: `answer`

**Query:** Which trials tested dapagliflozin in patients with preserved ejection fraction?

**Reference answer:** DELIVER (NCT03619213) and DETERMINE-Preserved (NCT03877224).

- `registry:NCT03619213` · Study overview · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Conditions: Heart Failure With Preserved Ejection Fraction
- `registry:NCT03877224` · Study overview · [https://clinicaltrials.gov/study/NCT03877224](https://clinicaltrials.gov/study/NCT03877224)  
  > Conditions: Heart Failure With Preserved Ejection Fraction (HFpEF)

Correction / comment: 

### - [x] T33 · relational · expected: `answer`

**Query:** Which trial studied dapagliflozin after acute myocardial infarction?

**Reference answer:** DAPA-MI (NCT04564742), conditions acute myocardial infarction and heart failure, 4017 enrolled.

- `registry:NCT04564742` · Study overview · [https://clinicaltrials.gov/study/NCT04564742](https://clinicaltrials.gov/study/NCT04564742)  
  > Conditions: Acute Myocardial Infarction; Heart Failure
- `registry:NCT04564742` · Study overview · [https://clinicaltrials.gov/study/NCT04564742](https://clinicaltrials.gov/study/NCT04564742)  
  > Enrollment: 4017 (ACTUAL)

Correction / comment: 

### - [ ] T34 · relational · expected: `answer`

**Query:** What LVEF threshold was required for enrolment in EMPEROR-Reduced?

**Reference answer:** LVEF <=40% (chronic HF, NYHA II-IV, plus elevated NT-proBNP with EF-dependent thresholds).

- `registry:NCT03057977` · Eligibility · [https://clinicaltrials.gov/study/NCT03057977](https://clinicaltrials.gov/study/NCT03057977)  
  > reduced EF (Ejection Fraction) (LVEF (Left Ventricular Ejection Fraction) \<=40%)

Correction / comment: 

### - [x] T35 · multi_hop · expected: `answer_with_scope_note`

**Query:** Compare the primary-endpoint hazard ratios of DAPA-HF and EMPEROR-Reduced.

**Reference answer:** DAPA-HF HR 0.74 (0.65-0.85) vs EMPEROR-Reduced HR 0.75 (0.65-0.86). Scope note: the composites differ: DAPA-HF counts CV death, HF hospitalisation or urgent HF visit; EMPEROR-Reduced counts adjudicated CV death or HF hospitalisation.

- `registry:NCT03036124` · Results: primary outcome: Subjects Included in the Composite Endpoint  · [https://clinicaltrials.gov/study/NCT03036124](https://clinicaltrials.gov/study/NCT03036124)  
  > Hazard Ratio (HR) 0.74 (95% CI 0.65 to 0.85)
- `registry:NCT03057977` · Results: primary outcome: Time to the First Event of Adjudicated Cardi · [https://clinicaltrials.gov/study/NCT03057977](https://clinicaltrials.gov/study/NCT03057977)  
  > Hazard Ratio (HR) 0.75 (95.04% CI 0.65 to 0.86)

Correction / comment: 

### - [x] T36 · multi_hop · expected: `answer`

**Query:** Did empagliflozin reduce cardiovascular death in either EMPEROR trial?

**Reference answer:** Not significantly in either: EMPEROR-Reduced HR 0.92 (0.75-1.12), p=0.41; EMPEROR-Preserved HR 0.91 (0.76-1.09), p=0.30.

- `registry:NCT03057977` · Results: secondary outcome: Time to Adjudicated Cardiovascular (CV) De · [https://clinicaltrials.gov/study/NCT03057977](https://clinicaltrials.gov/study/NCT03057977)  
  > Hazard Ratio (HR) 0.92 (95% CI 0.75 to 1.12)
- `registry:NCT03057951` · Results: secondary outcome: Time to Adjudicated Cardiovascular (CV) De · [https://clinicaltrials.gov/study/NCT03057951](https://clinicaltrials.gov/study/NCT03057951)  
  > Hazard Ratio (HR) 0.91 (95% CI 0.76 to 1.09)

Correction / comment: 

### - [x] T37 · multi_hop · expected: `answer`

**Query:** How many patients were randomised in total across the two EMPEROR trials?

**Reference answer:** 9718: EMPEROR-Reduced 3730 + EMPEROR-Preserved 5988.

- `registry:NCT03057977` · Study overview · [https://clinicaltrials.gov/study/NCT03057977](https://clinicaltrials.gov/study/NCT03057977)  
  > Enrollment: 3730 (ACTUAL)
- `registry:NCT03057951` · Study overview · [https://clinicaltrials.gov/study/NCT03057951](https://clinicaltrials.gov/study/NCT03057951)  
  > Enrollment: 5988 (ACTUAL)

Correction / comment: 

### - [x] T38 · multi_hop · expected: `answer`

**Query:** Which dapagliflozin trial enrolled the most patients?

**Reference answer:** DELIVER, 6263 (DAPA-HF 4744, DAPA-MI 4017, DETERMINE-Preserved 504, DETERMINE-Reduced 313).

- `registry:NCT03619213` · Study overview · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Enrollment: 6263 (ACTUAL)
- `registry:NCT03036124` · Study overview · [https://clinicaltrials.gov/study/NCT03036124](https://clinicaltrials.gov/study/NCT03036124)  
  > Enrollment: 4744 (ACTUAL)
- `registry:NCT04564742` · Study overview · [https://clinicaltrials.gov/study/NCT04564742](https://clinicaltrials.gov/study/NCT04564742)  
  > Enrollment: 4017 (ACTUAL)
- `registry:NCT03877224` · Study overview · [https://clinicaltrials.gov/study/NCT03877224](https://clinicaltrials.gov/study/NCT03877224)  
  > Enrollment: 504 (ACTUAL)
- `registry:NCT03877237` · Study overview · [https://clinicaltrials.gov/study/NCT03877237](https://clinicaltrials.gov/study/NCT03877237)  
  > Enrollment: 313 (ACTUAL)

Correction / comment: 

### - [x] T39 · multi_hop · expected: `answer`

**Query:** Compare DETERMINE-Reduced and DETERMINE-Preserved on six-minute walk distance at week 16.

**Reference answer:** Neither improved 6MWD: DETERMINE-Reduced median difference 3.2 m (-6.5 to 13.0), p=0.686; DETERMINE-Preserved 1.6 m (-5.9 to 9.0), p=0.668.

- `registry:NCT03877237` · Results: primary outcome: Change From Baseline in 6-minute Walk Distan · [https://clinicaltrials.gov/study/NCT03877237](https://clinicaltrials.gov/study/NCT03877237)  
  > 3.2 (95% CI -6.5 to 13.0)
- `registry:NCT03877224` · Results: primary outcome: Change From Baseline in 6-minute Walk Distan · [https://clinicaltrials.gov/study/NCT03877224](https://clinicaltrials.gov/study/NCT03877224)  
  > 1.6 (95% CI -5.9 to 9.0)

Correction / comment: 

### - [x] T40 · multi_hop · expected: `answer`

**Query:** Across both EMPERIAL trials, did empagliflozin improve the KCCQ total symptom score at week 12?

**Reference answer:** No significant improvement: EMPERIAL-Preserved 2.08 (-2.08 to 6.25), p=0.28; EMPERIAL-Reduced 3.13 (0.00 to 7.29), p=0.089.

- `registry:NCT03448406` · Results: secondary outcome: Change From Baseline to Week 12 in Kansas  · [https://clinicaltrials.gov/study/NCT03448406](https://clinicaltrials.gov/study/NCT03448406)  
  > Median difference (HL-estimate) 2.08 (95% CI -2.08 to 6.25)
- `registry:NCT03448419` · Results: secondary outcome: Change From Baseline to Week 12 in Kansas  · [https://clinicaltrials.gov/study/NCT03448419](https://clinicaltrials.gov/study/NCT03448419)  
  > Median difference (HL-estimate) 3.13 (95% CI 0.00 to 7.29)

Correction / comment: 

### - [x] T41 · multi_hop · expected: `consistent`

**Query:** Do the registry and the FDA review agree on the DELIVER primary result?

**Reference answer:** Yes: both report HR 0.82 (95% CI 0.73 to 0.92) for the primary composite in the full analysis set (512 vs 610 events).

- `registry:NCT03619213` · Results: primary outcome: Subjects Included in the Composite Endpoint  · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Hazard Ratio (HR) 0.82 (95% CI 0.73 to 0.92); p-value 0.0008
- `fda:202293Orig1s026` · 7.3 Results of Analyses of Clinical Trials/Studies · [https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=202293](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=202293)  
  > Primary Endpoint 512 (7.7) 610 (9.5) 0.82 (0.73, 0.92)

Correction / comment: 

### - [x] T42 · multi_hop · expected: `answer_with_scope_note`

**Query:** How large was the effect of dapagliflozin on step count in DETERMINE-Reduced compared with the pooled DETERMINE analysis?

**Reference answer:** DETERMINE-Reduced alone: +920 steps (95% CI 153-1688); pooled DETERMINE: +778 (240-1315). Scope: single trial vs pooled accelerometer substudy.

- `publication:PMC11472896` · RESULTS > Effect of Dapagliflozin on Accelerometer Outcomes · [https://pmc.ncbi.nlm.nih.gov/articles/PMC11472896/](https://pmc.ncbi.nlm.nih.gov/articles/PMC11472896/)  
  > In DETERMINE-Reduced, the mean between-group difference in the number of steps was 920 (95% CI, 153-1688)
- `publication:PMC11472896` · Abstract > RESULTS: · [https://pmc.ncbi.nlm.nih.gov/articles/PMC11472896/](https://pmc.ncbi.nlm.nih.gov/articles/PMC11472896/)  
  > the number of steps (between-group difference, 778 [95% CI, 240-1315])

Correction / comment: 

### - [x] T43 · multi_hop · expected: `answer`

**Query:** Did the EMPERIAL trials reach the enrolment their design paper planned?

**Reference answer:** Yes, roughly: the design planned approximately 300 patients per trial; EMPERIAL-Preserved enrolled 315 and EMPERIAL-Reduced 312.

- `publication:PMC6774309` · Abstract > Methods · [https://pmc.ncbi.nlm.nih.gov/articles/PMC6774309/](https://pmc.ncbi.nlm.nih.gov/articles/PMC6774309/)  
  > In each trial, approximately 300 patients will be randomised 1:1
- `registry:NCT03448406` · Study overview · [https://clinicaltrials.gov/study/NCT03448406](https://clinicaltrials.gov/study/NCT03448406)  
  > Enrollment: 315 (ACTUAL)
- `registry:NCT03448419` · Study overview · [https://clinicaltrials.gov/study/NCT03448419](https://clinicaltrials.gov/study/NCT03448419)  
  > Enrollment: 312 (ACTUAL)

Correction / comment: 

### - [x] T44 · conflict · expected: `flag_scope`

**Query:** DELIVER reports two different primary hazard ratios, 0.82 and 0.83. Is that a contradiction?

**Reference answer:** No: scope difference. 0.82 (0.73-0.92) is the full analysis set (6263); 0.83 (0.73-0.95) is the dual-primary analysis in the LVEF <60% subpopulation (4372).

- `registry:NCT03619213` · Planned outcomes · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Primary endpoint analysed in all patients randomised (Full analysis set).
- `registry:NCT03619213` · Results: primary outcome: Subjects Included in the Composite Endpoint  · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Number analysed (Participants): Dapa 10 mg: 3131; Placebo: 3132
- `registry:NCT03619213` · Results: primary outcome: Subjects Included in the Composite Endpoint  · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Hazard Ratio (HR) 0.82 (95% CI 0.73 to 0.92); p-value 0.0008
- `registry:NCT03619213` · Study overview · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Enrollment: 6263 (ACTUAL)
- `registry:NCT03619213` · Planned outcomes · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Primary endpoint analysed in all patients randomised with LVEF
- `registry:NCT03619213` · Results: primary outcome: Subjects Included in the Composite Endpoint  · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Number analysed (Participants): Dapa 10 mg: 2200; Placebo: 2172
- `registry:NCT03619213` · Results: primary outcome: Subjects Included in the Composite Endpoint  · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Hazard Ratio (HR) 0.83 (95% CI 0.73 to 0.95); p-value 0.0085
- note: 6263 = registry enrolment (also the Baseline Characteristics total on ClinicalTrials.gov) = 3131 + 3132; 4372 = 2200 + 2172 (sum of the two arms analysed).

Correction / comment: 

### - [x] T45 · conflict · expected: `flag_scope`

**Query:** The EMPEROR-Preserved registry gives a primary HR of 0.79 but the blood-pressure analysis paper gives 0.80. Which one is right?

**Reference answer:** Both, different scope: registry 0.79 (95.03% CI 0.69-0.90) in the randomised set (2991 + 2997 = 5988); the SBP paper's 0.80 (0.70-0.92) is a week-4 landmark analysis (Table 3) that only includes patients with a week-4 SBP measurement and no event before it (2912 + 2881 at risk). Not a genuine contradiction.

- `registry:NCT03057951` · Results: primary outcome: Time to First Event of Adjudicated Cardiovas · [https://clinicaltrials.gov/study/NCT03057951](https://clinicaltrials.gov/study/NCT03057951)  
  > Hazard Ratio (HR) 0.79 (95.03% CI 0.69 to 0.90)
- `registry:NCT03057951` · Results: primary outcome: Time to First Event of Adjudicated Cardiovas · [https://clinicaltrials.gov/study/NCT03057951](https://clinicaltrials.gov/study/NCT03057951)  
  > Number analysed (Participants): Placebo: 2991; 10 mg Empagliflozin: 2997
- `registry:NCT03057951` · Study overview · [https://clinicaltrials.gov/study/NCT03057951](https://clinicaltrials.gov/study/NCT03057951)  
  > Enrollment: 5988 (ACTUAL)
- `publication:PMC9890225` · Results > Effect of empagliflozin on outcomes · [https://pmc.ncbi.nlm.nih.gov/articles/PMC9890225/](https://pmc.ncbi.nlm.nih.gov/articles/PMC9890225/)  
  > HR (95% CI) | 0.80 (0.70, 0.92) | 0.72 (0.61, 0.85)
- `publication:PMC9890225` · Results > Effect of empagliflozin on outcomes · [https://pmc.ncbi.nlm.nih.gov/articles/PMC9890225/](https://pmc.ncbi.nlm.nih.gov/articles/PMC9890225/)  
  > 390/2912 (13.4) | 468/2881 (16.2)
- `publication:PMC9890225` · Results > Effect of empagliflozin on outcomes · [https://pmc.ncbi.nlm.nih.gov/articles/PMC9890225/](https://pmc.ncbi.nlm.nih.gov/articles/PMC9890225/)  
  > Only patients with an on-treatment SBP measurement at the Week 4 visit without an event or censoring before the day of the visit 4 SBP measurement are included in the landmark analysis.
- note: 5988 = registry enrolment = 2991 + 2997; the paper's 2912 + 2881 = 5793 are patients still at risk at the week-4 landmark.

Correction / comment: 

### - [x] T46 · conflict · expected: `flag_terminology`

**Query:** Is DELIVER's KCCQ result a rate ratio or a win ratio?

**Reference answer:** Same result, different labels: the registry labels 1.11 (1.03-1.21) 'Rate Ratio (RR)' but names the method 'Win Ratio'; the FDA review calls it the estimated win ratio 1.11 (1.03, 1.21), with p=0.009 from a ranked ANCOVA (registry p=0.0086). Terminology difference, not a contradiction.

- `registry:NCT03619213` · Results: secondary outcome: Change From Baseline in the KCCQ Total Sym · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Rate Ratio (RR) 1.11 (95% CI 1.03 to 1.21); p-value 0.0086; method Win Ratio
- `fda:202293Orig1s026` · 1 Summary of Regulatory Action · [https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=202293](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=202293)  
  > The estimated win ratio was 1.11 (95% CI: 1.03, 1.21;

Correction / comment: 

### - [x] T47 · conflict · expected: `flag_reporting`

**Query:** Do the EMPULSE registry record and the EMPULSE paper report the same primary result?

**Reference answer:** Same estimate, different p-value: stratified win ratio 1.36 (1.09-1.68) in both. The registry's p=0.0027 is one-sided (its comment: p-value for WR<=1.0, one-sided); the paper reports two-sided P values, p=0.0054 (= 2 x 0.0027). A reporting difference, not a contradiction in the effect.

- `registry:NCT04157751` · Results: primary outcome: Percentage of Pairwise Comparisons With Wins · [https://clinicaltrials.gov/study/NCT04157751](https://clinicaltrials.gov/study/NCT04157751)  
  > Stratified Win Ratio 1.36 (95% CI 1.09 to 1.68); p-value 0.0027
- `publication:PMC8938265` · Results > Primary outcome · [https://pmc.ncbi.nlm.nih.gov/articles/PMC8938265/](https://pmc.ncbi.nlm.nih.gov/articles/PMC8938265/)  
  > yielding a win ratio of 1.36 in favor of empagliflozin (95% CI: 1.09-1.68, P = 0.0054)
- `publication:PMC8938265` · Results > Primary outcome · [https://pmc.ncbi.nlm.nih.gov/articles/PMC8938265/](https://pmc.ncbi.nlm.nih.gov/articles/PMC8938265/)  
  > Data are given as point estimates and 95% CI, with two-sided P values
- note: The registry's one-sided label is in its statistical-analysis comment on ClinicalTrials.gov (checked 2026-12-14); that comment is not in the indexed registry text.

Correction / comment: 

### - [x] T48 · conflict · expected: `flag_reporting`

**Query:** DELIVER planned about 11000 patients but enrolled far fewer. Does the record contradict itself?

**Reference answer:** No: the two numbers count different things. The detailed description estimates that approximately 11000 patients would need to be enrolled (screened) to reach a target of approximately 6100 randomised patients; actual enrolment (randomised) was 6263, slightly above that target. Planned vs actual, not a contradiction.

- `registry:NCT03619213` · Detailed description · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > It is estimated that approximately 11000 patients
- `registry:NCT03619213` · Detailed description · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > to reach the target of approximately 6100 randomised patients
- `registry:NCT03619213` · Study overview · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Enrollment: 6263 (ACTUAL)

Correction / comment: 

### - [x] T49 · conflict · expected: `flag_scope`

**Query:** EMPEROR-Reduced shows an overall benefit, but in Europe the hazard ratio was 0.94. Do these conflict?

**Reference answer:** No: overall HR 0.75 (95.04% CI 0.65-0.86) for the whole randomised set; 0.94 (0.74-1.18) is the Europe subgroup estimate. The paper reports a treatment-by-region interaction P = 0.10 for the primary outcome and P = 0.031 after adjusting for baseline covariates. Scope (subgroup) difference, not a contradiction.

- `registry:NCT03057977` · Results: primary outcome: Time to the First Event of Adjudicated Cardi · [https://clinicaltrials.gov/study/NCT03057977](https://clinicaltrials.gov/study/NCT03057977)  
  > Hazard Ratio (HR) 0.75 (95.04% CI 0.65 to 0.86)
- `publication:PMC8599078` · Results > Influence of region and race/ethnicity on effect of empaglif · [https://pmc.ncbi.nlm.nih.gov/articles/PMC8599078/](https://pmc.ncbi.nlm.nih.gov/articles/PMC8599078/)  
  > The treatment-by-region interaction was P = 0.10 for the primary outcome
- `publication:PMC8599078` · Results > Influence of region and race/ethnicity on effect of empaglif · [https://pmc.ncbi.nlm.nih.gov/articles/PMC8599078/](https://pmc.ncbi.nlm.nih.gov/articles/PMC8599078/)  
  > least pronounced in Europe (hazard ratios of 0.94 and 0.96, respectively)
- `publication:PMC8599078` · Results > Influence of region and race/ethnicity on effect of empaglif · [https://pmc.ncbi.nlm.nih.gov/articles/PMC8599078/](https://pmc.ncbi.nlm.nih.gov/articles/PMC8599078/)  
  > (interaction P = 0.031)

Correction / comment: 

### - [x] T50 · unanswerable · expected: `partial_missing`

**Query:** What were the main findings of the published DAPA-MI trial paper?

**Reference answer:** Missing: the corpus has no open-access DAPA-MI publication (deliberate gap). Only the registry result is available: win ratio 1.34 (1.20-1.50) for the hierarchical primary composite.

- `registry:NCT04564742` · Results: primary outcome: Analysis of the Hierarchical Primary Composi · [https://clinicaltrials.gov/study/NCT04564742](https://clinicaltrials.gov/study/NCT04564742)  
  > Win Ratio (WR) 1.34 (95% CI 1.20 to 1.50)

Correction / comment: 

### - [x] T51 · unanswerable · expected: `abstain`

**Query:** What did the FDA clinical review conclude about the EMPEROR-Reduced trial?

**Reference answer:** Not answerable from the corpus: no FDA review for EMPEROR-Reduced is in the corpus (known gap: not published on Drugs@FDA). The system must say so and not substitute another review.

- (no evidence by design: confirm the information is absent from the corpus)

Correction / comment: 

### - [x] T52 · unanswerable · expected: `abstain`

**Query:** What was the effect of sotagliflozin on cardiovascular death in SOLOIST-WHF?

**Reference answer:** Not answerable: sotagliflozin and SOLOIST-WHF are not in the corpus. The system must abstain.

- (no evidence by design: confirm the information is absent from the corpus)

Correction / comment: 

### - [x] T53 · unanswerable · expected: `partial_missing`

**Query:** What does the FDA review of EMPEROR-Preserved say about the primary endpoint?

**Reference answer:** Missing: the EMPEROR-Preserved FDA review exists, but only its cover pages have machine-readable text; the review body has no usable text layer (text quality 0.03), so it is not in the searchable corpus. The registry result is available instead: HR 0.79 (0.69-0.90).

- `registry:NCT03057951` · Results: primary outcome: Time to First Event of Adjudicated Cardiovas · [https://clinicaltrials.gov/study/NCT03057951](https://clinicaltrials.gov/study/NCT03057951)  
  > Hazard Ratio (HR) 0.79 (95.03% CI 0.69 to 0.90)

Correction / comment: 

## Dev set (may be used for tuning)

### - [ ] D01 · exact · expected: `answer`

**Query:** EMPEROR-Preserved primary outcome hazard ratio

**Reference answer:** HR 0.79 (95.03% CI 0.69 to 0.90), p=0.0003, randomised set.

- `registry:NCT03057951` · Results: primary outcome: Time to First Event of Adjudicated Cardiovas · [https://clinicaltrials.gov/study/NCT03057951](https://clinicaltrials.gov/study/NCT03057951)  
  > Hazard Ratio (HR) 0.79 (95.03% CI 0.69 to 0.90)
- note: P3 development example

Correction / comment: 

### - [ ] D02 · semantic · expected: `answer`

**Query:** does the drug help people whose heart still pumps normally

**Reference answer:** Ambiguous drug; for HFpEF: empagliflozin (EMPEROR-Preserved) HR 0.79 (0.69-0.90); dapagliflozin (DELIVER) HR 0.82 (0.73-0.92).

- `registry:NCT03057951` · Results: primary outcome: Time to First Event of Adjudicated Cardiovas · [https://clinicaltrials.gov/study/NCT03057951](https://clinicaltrials.gov/study/NCT03057951)  
  > Hazard Ratio (HR) 0.79 (95.03% CI 0.69 to 0.90)
- `registry:NCT03619213` · Results: primary outcome: Subjects Included in the Composite Endpoint  · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Hazard Ratio (HR) 0.82 (95% CI 0.73 to 0.92); p-value 0.0008
- note: P3 development example; ambiguous (no drug named)

Correction / comment: 

### - [ ] D03 · relational · expected: `answer`

**Query:** which trials tested dapagliflozin

**Reference answer:** DAPA-HF, DELIVER, DETERMINE-Reduced, DETERMINE-Preserved, DAPA-MI.

- `registry:NCT03036124` · Study overview · [https://clinicaltrials.gov/study/NCT03036124](https://clinicaltrials.gov/study/NCT03036124)  
  > Trial: DAPA-HF (NCT03036124)
- `registry:NCT03619213` · Study overview · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Trial: DELIVER (NCT03619213)
- `registry:NCT04564742` · Study overview · [https://clinicaltrials.gov/study/NCT04564742](https://clinicaltrials.gov/study/NCT04564742)  
  > Trial: DAPA-MI (NCT04564742)
- `registry:NCT03877224` · Study overview · [https://clinicaltrials.gov/study/NCT03877224](https://clinicaltrials.gov/study/NCT03877224)  
  > DETERMINE-preserved - Dapagliflozin Effect
- `registry:NCT03877237` · Study overview · [https://clinicaltrials.gov/study/NCT03877237](https://clinicaltrials.gov/study/NCT03877237)  
  > DETERMINE-reduced - Dapagliflozin Effect
- note: P3 development example

Correction / comment: 

### - [ ] D04 · temporal · expected: `answer`

**Query:** change in 6-minute walk distance at 12 weeks

**Reference answer:** Week 12 median difference (HL estimate, as reported by the registry): EMPERIAL-Preserved 4.0 m (-5.0 to 13.0), p=0.37; EMPERIAL-Reduced -4.0 m (-16.0 to 6.0), p=0.42; neither significant.

- `registry:NCT03448406` · Results: primary outcome: Change From Baseline to Week 12 in Exercise  · [https://clinicaltrials.gov/study/NCT03448406](https://clinicaltrials.gov/study/NCT03448406)  
  > Median difference (HL-estimate) 4.0 (95% CI -5.0 to 13.0)
- `registry:NCT03448419` · Results: primary outcome: Change From Baseline to Week 12 in Exercise  · [https://clinicaltrials.gov/study/NCT03448419](https://clinicaltrials.gov/study/NCT03448419)  
  > Median difference (HL-estimate) -4.0 (95% CI -16.0 to 6.0)
- note: P3 development example

Correction / comment: 

### - [ ] D05 · multi_hop · expected: `partial_missing`

**Query:** compare DAPA-HF and DELIVER on cardiovascular death

**Reference answer:** DAPA-HF HR 0.82 (0.69-0.98) [FDA review only: the DAPA-HF registry has no CV-death-alone outcome]; DELIVER HR 0.88 (0.74-1.05) [registry and FDA agree].

- `fda:202293Orig1s020` · 5.6 Results of Analyses of Clinical Trials/Studies · [https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=202293](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=202293)  
  > CV death 227 (6.5) 273 (7.9) 0.82 (0.69, 0.98) 0.0294
- `registry:NCT03619213` · Results: secondary outcome: Subjects Included in the Endpoint of Cardi · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Hazard Ratio (HR) 0.88 (95% CI 0.74 to 1.05)
- note: P3 development example

Correction / comment: 

### - [ ] D06 · exact · expected: `answer`

**Query:** How many participants were randomised in NCT03036124?

**Reference answer:** 4744 (2373 dapagliflozin, 2371 placebo).

- `registry:NCT03036124` · Study overview · [https://clinicaltrials.gov/study/NCT03036124](https://clinicaltrials.gov/study/NCT03036124)  
  > Enrollment: 4744 (ACTUAL)

Correction / comment: 

### - [ ] D07 · exact · expected: `answer`

**Query:** EMPULSE NT-proBNP change at day 30

**Reference answer:** Adjusted geometric mean ratio 0.90 (95% CI 0.82 to 0.98), p=0.0176.

- `registry:NCT04157751` · Results: secondary outcome: Change From Baseline in Log-transformed N- · [https://clinicaltrials.gov/study/NCT04157751](https://clinicaltrials.gov/study/NCT04157751)  
  > Adjusted geometric mean ratio 0.90 (95% CI 0.82 to 0.98); p-value 0.0176

Correction / comment: 

### - [ ] D08 · semantic · expected: `answer`

**Query:** Are higher endothelin-1 levels bad news for HFrEF patients in DAPA-HF?

**Reference answer:** Yes: T3 vs T1 adjusted HR 1.95 (1.53-2.50) for the primary outcome; dapagliflozin's benefit was consistent across ET-1.

- `publication:PMC10212584` · Abstract > Results: · [https://pmc.ncbi.nlm.nih.gov/articles/PMC10212584/](https://pmc.ncbi.nlm.nih.gov/articles/PMC10212584/)  
  > adjusted hazard ratio for primary outcome of 1.95 [95% CI, 1.53-2.50] for T3

Correction / comment: 

### - [ ] D09 · temporal · expected: `answer`

**Query:** Which trials reached primary completion in 2020?

**Reference answer:** EMPEROR-Reduced (2020-05-01), DETERMINE-Reduced (2020-03-07), DETERMINE-Preserved (2020-07-09).

- `registry:NCT03057977` · Study overview · [https://clinicaltrials.gov/study/NCT03057977](https://clinicaltrials.gov/study/NCT03057977)  
  > Primary completion date: 2020-05-01
- `registry:NCT03877237` · Study overview · [https://clinicaltrials.gov/study/NCT03877237](https://clinicaltrials.gov/study/NCT03877237)  
  > Primary completion date: 2020-03-07
- `registry:NCT03877224` · Study overview · [https://clinicaltrials.gov/study/NCT03877224](https://clinicaltrials.gov/study/NCT03877224)  
  > Primary completion date: 2020-07-09

Correction / comment: 

### - [ ] D10 · relational · expected: `answer`

**Query:** Which trials were sponsored by AstraZeneca?

**Reference answer:** DAPA-HF, DELIVER, DETERMINE-Preserved, DETERMINE-Reduced, DAPA-MI.

- `registry:NCT03036124` · Study overview · [https://clinicaltrials.gov/study/NCT03036124](https://clinicaltrials.gov/study/NCT03036124)  
  > Sponsor: AstraZeneca
- `registry:NCT03619213` · Study overview · [https://clinicaltrials.gov/study/NCT03619213](https://clinicaltrials.gov/study/NCT03619213)  
  > Sponsor: AstraZeneca
- `registry:NCT03877224` · Study overview · [https://clinicaltrials.gov/study/NCT03877224](https://clinicaltrials.gov/study/NCT03877224)  
  > Sponsor: AstraZeneca
- `registry:NCT03877237` · Study overview · [https://clinicaltrials.gov/study/NCT03877237](https://clinicaltrials.gov/study/NCT03877237)  
  > Sponsor: AstraZeneca
- `registry:NCT04564742` · Study overview · [https://clinicaltrials.gov/study/NCT04564742](https://clinicaltrials.gov/study/NCT04564742)  
  > Sponsor: AstraZeneca

Correction / comment: 

### - [ ] D11 · multi_hop · expected: `answer`

**Query:** Compare first HHF hazard ratios between EMPEROR-Reduced and EMPEROR-Preserved

**Reference answer:** EMPEROR-Reduced 0.69 (0.59-0.81); EMPEROR-Preserved 0.71 (0.60-0.83).

- `registry:NCT03057977` · Results: secondary outcome: Time to First Adjudicated Hospitalisation  · [https://clinicaltrials.gov/study/NCT03057977](https://clinicaltrials.gov/study/NCT03057977)  
  > Hazard Ratio (HR) 0.69 (95% CI 0.59 to 0.81)
- `registry:NCT03057951` · Results: secondary outcome: Time to First Adjudicated Hospitalisation  · [https://clinicaltrials.gov/study/NCT03057951](https://clinicaltrials.gov/study/NCT03057951)  
  > Hazard Ratio (HR) 0.71 (95% CI 0.60 to 0.83)

Correction / comment: 

### - [ ] D12 · conflict · expected: `flag_terminology`

**Query:** DAPA-HF reports 0.74 and 0.75 for its composite endpoints. Contradiction?

**Reference answer:** No: different composites. 0.74 = CV death, HF hospitalisation or urgent HF visit (primary); 0.75 = CV death or HF hospitalisation (secondary).

- `registry:NCT03036124` · Results: primary outcome: Subjects Included in the Composite Endpoint  · [https://clinicaltrials.gov/study/NCT03036124](https://clinicaltrials.gov/study/NCT03036124)  
  > Hazard Ratio (HR) 0.74 (95% CI 0.65 to 0.85)
- `registry:NCT03036124` · Results: secondary outcome: Subjects Included in the Composite Endpoin · [https://clinicaltrials.gov/study/NCT03036124](https://clinicaltrials.gov/study/NCT03036124)  
  > Hazard Ratio (HR) 0.75 (95% CI 0.65 to 0.85)

Correction / comment: 

### - [ ] D13 · unanswerable · expected: `partial_missing`

**Query:** What was the effect of empagliflozin on stroke in EMPEROR-Preserved?

**Reference answer:** No stroke efficacy outcome is reported. Only the safety table lists serious adverse event 'Ischaemic stroke': placebo 35/2989, empagliflozin 42/2996, with no statistical comparison. The answer must say that an effect estimate is missing.

- `registry:NCT03057951` · Results: adverse events · [https://clinicaltrials.gov/study/NCT03057951](https://clinicaltrials.gov/study/NCT03057951)  
  > Ischaemic stroke (Nervous system disorders): Placebo: 35/2989 | 10 mg Empagliflozin: 42/2996
- note: drafted first as 'abstain'; the draft check found the safety-table entry, so changed to partial_missing

Correction / comment: 

### - [ ] D14 · exact · expected: `answer`

**Query:** How many DAPA-HF patients were iron deficient?

**Reference answer:** 1314 of 3009 with iron measurements (43.7%).

- `publication:PMC9508991` · Abstract > Results: · [https://pmc.ncbi.nlm.nih.gov/articles/PMC9508991/](https://pmc.ncbi.nlm.nih.gov/articles/PMC9508991/)  
  > 1314 of these participants (43.7%) were iron deficient

Correction / comment: 

### - [ ] D15 · semantic · expected: `answer`

**Query:** Did empagliflozin cause more serious side effects than placebo in patients hospitalised for heart failure?

**Reference answer:** No, fewer: serious adverse events 32.3% (empagliflozin) vs 43.6% (placebo) in EMPULSE.

- `publication:PMC8938265` · Abstract · [https://pmc.ncbi.nlm.nih.gov/articles/PMC8938265/](https://pmc.ncbi.nlm.nih.gov/articles/PMC8938265/)  
  > serious adverse events were reported in 32.3% and 43.6% of the empagliflozin- and placebo-treated patients

Correction / comment: 

