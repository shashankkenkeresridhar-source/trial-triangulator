# P2 ingestion report

Run 2026-12-13T22:36:37 · config hash ad07995b82 · chunk size 256 / overlap 32 tokens

This run: 24 documents ingested, 0 unchanged documents skipped (hash check), 39.29 s.

## Corpus by format

| source type | format | documents | sections | chunks | exact-dup chunks | near-dup chunks |
|---|---|---|---|---|---|---|
| publication | xml | 12 | 235 | 384 | 2 | 0 |
| registry | json | 10 | 158 | 217 | 2 | 2 |
| regulatory_review | pdf | 2 | 288 | 590 | 31 | 14 |

## PDF text extraction

| document | pages | extractor | text quality | readable |
|---|---|---|---|---|
| fda:202293Orig1s026 | 162 | pypdf | 0.874 | True |
| fda:202293Orig1s020 | 192 | pypdf | 0.864 | True |

## Document-type classifier (TF-IDF + Logistic Regression)

Grouped 2-fold CV (whole documents held out): chunk accuracy **0.9118**, macro-F1 0.9142, document accuracy by majority vote **1.0** (24 documents).

```
                   precision    recall  f1-score   support

      publication       0.88      0.90      0.89       384
         registry       0.95      0.93      0.94       217
regulatory_review       0.92      0.92      0.92       590

         accuracy                           0.91      1191
        macro avg       0.92      0.91      0.91      1191
     weighted avg       0.91      0.91      0.91      1191

```
Most indicative n-grams: **publication**: and, figure, trials, outcomes, iron, cardiovascular death, et xnumx, supplementary; **registry**: xentityx xnumx, mg xentityx, xnumx mg, mg, participants, time frame, frame, dapa xnumx; **regulatory_review**: snda, snda xnumx, review, none, cv, xentityx xentityx, dose, cv death

## Section-type classifier (weak labels from headings)

Weak-label coverage: 0.6364 of chunks (758). Grouped 3-fold CV accuracy against the WEAK labels: **0.8285**, macro-F1 0.8078. These numbers measure agreement with the heading rules, not human-verified truth.

Weak label distribution: {'background': 63, 'methods': 148, 'population': 60, 'efficacy_results': 254, 'safety': 98, 'discussion': 135}
Predicted types for chunks without a weak label: {np.str_('discussion'): 122, np.str_('methods'): 106, np.str_('background'): 37, np.str_('efficacy_results'): 85, np.str_('safety'): 78, np.str_('population'): 5}

```
                  precision    recall  f1-score   support

      background       0.69      0.56      0.61        63
      discussion       0.74      0.79      0.76       135
efficacy_results       0.94      0.87      0.90       254
         methods       0.73      0.86      0.79       148
      population       0.86      0.90      0.88        60
          safety       0.93      0.88      0.91        98

        accuracy                           0.83       758
       macro avg       0.81      0.81      0.81       758
    weighted avg       0.83      0.83      0.83       758

```

## Duplicate examples

- chunk 113 (registry:NCT03877237) is **exact** duplicate of chunk 93 (registry:NCT03877224)
  - this: "Arm: Dapagliflozin (EXPERIMENTAL): Green, diamond shaped, film coated tablets 10 mg administered orally, once daily
Arm: Placebo (PLACEBO_COMPARATOR): Green, di..."
  - first: "Arm: Dapagliflozin (EXPERIMENTAL): Green, diamond shaped, film coated tablets 10 mg administered orally, once daily
Arm: Placebo (PLACEBO_COMPARATOR): Green, di..."
- chunk 130 (registry:NCT03877237) is **exact** duplicate of chunk 111 (registry:NCT03877224)
  - this: "In this study, a subset of participants received wearable activity monitors to wear at home for 3 periods of 7 days. Data collection from the wearable device wa..."
  - first: "In this study, a subset of participants received wearable activity monitors to wear at home for 3 periods of 7 days. Data collection from the wearable device wa..."
- chunk 160 (registry:NCT03448419) is **near:0.85** duplicate of chunk 133 (registry:NCT03448406)
  - this: "Primary outcome: Change From Baseline to Week 12 in Exercise Capacity as Measured by the 6-Minutes-Walking-Test (6MWT) Distance. Time frame: At baseline and at ..."
  - first: "Primary outcome: Change From Baseline to Week 12 in Exercise Capacity as Measured by the Distance Walked in 6 Minutes in Standardised Conditions (6MWTD). Time f..."

## Entities

| label | mentions | top canonical values |
|---|---|---|
| DRUG | 4782 | dapagliflozin (2028), placebo (1776), empagliflozin (878), sglt2_inhibitor (100) |
| OUTCOME | 2570 | cv_death (398), hhf (379), egfr (310), kccq_tss (300), kccq (272) |
| PERCENT | 2376 | 95% (479), 40% (89), 60% (57), 1% (55), 0.2% (54) |
| DATE | 1859 | week 12 (147), 8 months (112), week 16 (82), daily (64), years (51) |
| POPULATION | 788 | type2_diabetes (302), hfref (227), hfpef (164), post_mi (58), acute_hf (33) |
| TRIAL | 722 | NCT03036124 (265), NCT03619213 (226), NCT03057977 (63), NCT03057951 (40), NCT04157751 (29) |
| ANALYSIS_SET | 305 | itt (191), safety_set (72), on_treatment (42) |

## Relations

| predicate | count |
|---|---|
| reports_effect_on | 68 |
| mentions_drug | 62 |
| has_secondary_outcome | 51 |
| reported_in | 14 |
| has_primary_outcome | 14 |
| enrolled | 14 |
| tested_in | 10 |
| sponsored_by | 10 |
| registered_as | 10 |
| compared_with | 10 |
| reviewed_in | 3 |

Five examples (check them against the source):

- (NCT03448419, **mentions_drug**, empagliflozin) · publication:PMC8763045 · "The VITALITY-HFpEF trial (Patient-Reported Outcomes in Vericiguat-Treated Patients With HFpEF) showed no improvement in KCCQ with vericiguat"
- (NCT04157751, **has_secondary_outcome**, hhf) · registry:NCT04157751 · "Number of Participants With Hospitalization for Heart Failure (HHF) Until 30 Days After Initial Hospital Discharge"
- (NCT03057951, **enrolled**, post_mi) · registry:NCT03057951 · "conditions/eligibility"
- (NCT00859898, **mentions_drug**, dapagliflozin) · fda:202293Orig1s026 · "Initial Combination Therapy with Metformin XR
A total of 1236 treatment-naive patients with inadequately controlled type 2 diabetes mellitus"
- (NCT03057951, **mentions_drug**, empagliflozin) · publication:PMC9890225 · "This analysis of EMPEROR-Preserved shows that empagliflozin can be used safely and effectively without blood pressure being a meaningful mod"

## Evidence Frames

| source | method | frames | with outcome id | with trial |
|---|---|---|---|---|
| publication | regex_sentence | 56 | 39 | 56 |
| publication | regex_sentence+previous_sentence_outcome | 7 | 7 | 7 |
| registry | registry_structured | 67 | 48 | 67 |
| regulatory_review | regex_sentence | 45 | 42 | 30 |
| regulatory_review | regex_sentence+previous_sentence_outcome | 5 | 5 | 4 |

Five registry_structured frames:

- NCT03057951 · Time to Onset of Diabetes Mellitus (DM) in Patients With Pre · hazard_ratio 0.84 (0.65–1.07) p 0.1539 · pop – · set Randomised Set (RS), including all rando · time From randomization until completion of t · registry:NCT03057951
- NCT04157751 · Change From Baseline in Log-transformed N-Terminal Pro-Brain · adjusted_geometric_mean_ratio 0.9 (0.82–0.98) p 0.0176 · pop – · set Patients included the randomised set (RS · time From baseline to day 30. · registry:NCT04157751
- NCT04157751 · kccq_tss · difference_of_adjusted_mean 4.45 (0.32–8.59) p 0.0347 · pop – · set Patients in the randomised set (RS) and  · time At baseline, at day 15, 30 and at day 90 · registry:NCT04157751
- NCT03448406 · Change From Baseline to Week 12 in Chronic Heart Failure Que · median_difference_hl_estimate -0.07 (-0.35–0.2) p 0.5512 · pop – · set Participants in the randomised set (RS)  · time At baseline and at Week 12 · registry:NCT03448406
- NCT03877224 · physical_activity · hodges_lehmann_median_diff_vs_placebo 0.19 (-0.06–0.48) p 0.12523 · pop – · set itt · time At baseline and at end of study or death · registry:NCT03877224

Five regex_sentence frames:

- NCT03036124 · egfr · hazard_ratio 0.71 (0.44–1.16) p =0.1681 · pop – · set – · time – · fda:202293Orig1s020
- NCT03619213 · cv_death_or_worsening_hf · hazard_ratio 1.39 (0.94–2.06) p – · pop – · set – · time – · publication:PMC9800271
- NCT03619213 · cv_death_or_worsening_hf · relative_risk 0.98 (0.82–1.17) p – · pop – · set – · time – · publication:PMC9800271
- ? · egfr · hazard_ratio 0.61 (0.51–0.72) p <0.0001 · pop – · set – · time – · fda:202293Orig1s026
- NCT03619213 · kccq · mean_difference 2.78 (1.75–3.81) p =0.10 · pop – · set – · time – · publication:PMC9800271

## Registry primary outcomes → canonical outcome id (CHECK EACH ROW BY EYE)

Requirement 4E compares frames by this id, so a wrong mapping produces a wrong comparison. If a row is wrong, fix the synonyms in `configs/domain_terms.yaml` and rebuild.

| trial | registry outcome title | canonical id | estimate |
|---|---|---|---|
| NCT03036124 | Subjects Included in the Composite Endpoint of CV Death, Hospitalization Due to Heart Failure or Urgent Visit  | **cv_death_or_worsening_hf** | hazard_ratio 0.74 (0.65–0.85) |
| NCT03057951 | Time to First Event of Adjudicated Cardiovascular (CV) Death or Adjudicated Hospitalisation for Heart Failure  | **cv_death_or_hhf** | hazard_ratio 0.79 (0.69–0.9) |
| NCT03057977 | Time to the First Event of Adjudicated Cardiovascular (CV) Death or Adjudicated Hospitalisation for Heart Fail | **cv_death_or_hhf** | hazard_ratio 0.75 (0.65–0.86) |
| NCT03448406 | Change From Baseline to Week 12 in Exercise Capacity as Measured by the Distance Walked in 6 Minutes in Standa | **six_min_walk** | median_difference_hl_estimate 4.0 (-5.0–13.0) |
| NCT03448419 | Change From Baseline to Week 12 in Exercise Capacity as Measured by the 6-Minutes-Walking-Test (6MWT) Distance | **six_min_walk** | median_difference_hl_estimate -4.0 (-16.0–6.0) |
| NCT03619213 | Subjects Included in the Composite Endpoint of CV Death, Hospitalization Due to Heart Failure or Urgent Visit  | **cv_death_or_worsening_hf** | hazard_ratio 0.82 (0.73–0.92) |
| NCT03619213 | Subjects Included in the Composite Endpoint of CV Death, Hospitalization Due to Heart Failure or Urgent Visit  | **cv_death_or_worsening_hf** | hazard_ratio 0.83 (0.73–0.95) |
| NCT03877224 | Change From Baseline in Kansas-City Cardiomyopathy Questionnaire-Physical Limitation Score (KCCQ-PLS) at Week  | **kccq_pls** | hodges_lehmann_median_diff_vs_placebo 3.12 (-0.09–5.37) |
| NCT03877224 | Change From Baseline in Kansas-City Cardiomyopathy Questionnaire-Total Symptom Score (KCCQ-TSS) at Week 16 (Hi | **kccq_tss** | hodges_lehmann_median_diff_vs_placebo 3.16 (0.36–6.01) |
| NCT03877224 | Change From Baseline in 6-minute Walk Distance (6MWD) at Week 16 (Larger Distances Represent Better Functional | **six_min_walk** | hodges_lehmann_median_diff_vs_placebo 1.6 (-5.9–9.0) |
| NCT03877237 | Change From Baseline in Kansas-City Cardiomyopathy Questionnaire-Physical Limitation Score (KCCQ-PLS) at Week  | **kccq_pls** | hodges_lehmann_median_diff_vs_placebo 4.17 (0.03–8.33) |
| NCT03877237 | Change From Baseline in Kansas-City Cardiomyopathy Questionnaire-Total Symptom Score (KCCQ-TSS) at Week 16 (Hi | **kccq_tss** | hodges_lehmann_median_diff_vs_placebo 4.23 (0.96–8.22) |
| NCT03877237 | Change From Baseline in 6-minute Walk Distance (6MWD) at Week 16 (Larger Distances Represent Better Functional | **six_min_walk** | hodges_lehmann_median_diff_vs_placebo 3.2 (-6.5–13.0) |
| NCT04157751 | Percentage of Pairwise Comparisons With Wins of Clinical Benefit, a Composite of Death, Number of Heart Failur | **clinical_benefit** | win_ratio 1.36 (1.09–1.68) |
| NCT04564742 | Analysis of the Hierarchical Primary Composite Endpoint (Full Analysis Set) | **clinical_benefit** | win_ratio 1.34 (1.2–1.5) |

## Ingestion time per document (this run)

| document | status | chunks | seconds | slowest step |
|---|---|---|---|---|
| registry:NCT03057977 | ok | 22 | 3.106 | entities |
| registry:NCT03057951 | ok | 22 | 0.694 | entities |
| registry:NCT03619213 | ok | 20 | 0.551 | entities |
| registry:NCT04157751 | ok | 27 | 0.762 | entities |
| registry:NCT03877224 | ok | 20 | 0.546 | entities |
| registry:NCT03877237 | ok | 19 | 0.527 | entities |
| registry:NCT03448406 | ok | 27 | 0.813 | entities |
| registry:NCT03448419 | ok | 26 | 0.805 | entities |
| registry:NCT03036124 | ok | 20 | 0.459 | entities |
| registry:NCT04564742 | ok | 14 | 0.374 | entities |
| publication:PMC8599073 | ok | 32 | 1.018 | entities |
| publication:PMC8599078 | ok | 34 | 1.0 | entities |
| publication:PMC8763045 | ok | 24 | 0.577 | entities |
| publication:PMC9890225 | ok | 33 | 0.904 | entities |
| publication:PMC9800271 | ok | 32 | 1.045 | entities |
| publication:PMC9815819 | ok | 33 | 0.783 | entities |
| publication:PMC9311476 | ok | 31 | 0.731 | entities |
| publication:PMC8938265 | ok | 30 | 0.833 | entities |
| publication:PMC11472896 | ok | 35 | 0.826 | entities |
| publication:PMC6774309 | ok | 22 | 0.59 | entities |
| publication:PMC9508991 | ok | 41 | 1.007 | entities |
| publication:PMC10212584 | ok | 37 | 0.921 | entities |
| fda:202293Orig1s026 | ok | 275 | 10.161 | entities |
| fda:202293Orig1s020 | ok | 315 | 9.937 | entities |
