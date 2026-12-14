# P2 ingestion report

Run 2026-12-14T10:36:50 · config hash e08937db91 · chunk size 256 / overlap 32 tokens

This run: 24 documents ingested, 0 unchanged documents skipped (hash check), 40.35 s.

## Corpus by format

| source type | format | documents | sections | chunks | exact-dup chunks | near-dup chunks |
|---|---|---|---|---|---|---|
| publication | xml | 12 | 235 | 384 | 2 | 0 |
| registry | json | 10 | 158 | 217 | 0 | 0 |
| regulatory_review | pdf | 2 | 288 | 590 | 31 | 14 |

## PDF text extraction

| document | pages | extractor | text quality | readable |
|---|---|---|---|---|
| fda:202293Orig1s026 | 162 | pypdf | 0.874 | True |
| fda:202293Orig1s020 | 192 | pypdf | 0.864 | True |

## Document-type classifier (TF-IDF + Logistic Regression)

Grouped 2-fold CV (whole documents held out): chunk accuracy **0.9127**, macro-F1 0.9144, document accuracy by majority vote **1.0** (24 documents).

```
                   precision    recall  f1-score   support

      publication       0.88      0.89      0.89       384
         registry       0.94      0.93      0.93       217
regulatory_review       0.92      0.92      0.92       590

         accuracy                           0.91      1191
        macro avg       0.92      0.91      0.91      1191
     weighted avg       0.91      0.91      0.91      1191

```
Most indicative n-grams: **publication**: and, figure, trials, outcomes, cardiovascular death, iron, et xnumx, xnumx xnumx; **registry**: xentityx xnumx, mg xentityx, xnumx mg, mg, participants, time frame, frame, participants xentityx; **regulatory_review**: snda, snda xnumx, xentityx xentityx, review, none, cv, dose, cv death

## Section-type classifier (weak labels from headings)

Weak-label coverage: 0.6364 of chunks (758). Grouped 3-fold CV accuracy against the WEAK labels: **0.8285**, macro-F1 0.8078. These numbers measure agreement with the heading rules, not human-verified truth.

Weak label distribution: {'background': 63, 'methods': 148, 'population': 60, 'efficacy_results': 254, 'safety': 98, 'discussion': 135}
Predicted types for chunks without a weak label: {'discussion': 122, 'methods': 105, 'background': 36, 'efficacy_results': 87, 'safety': 78, 'population': 5}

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

- chunk 283 (publication:PMC8599078) is **exact** duplicate of chunk 247 (publication:PMC8599073)
  - this: "Supplementary material is available at European Heart Journal online...."
  - first: "Supplementary material is available at European Heart Journal online...."
- chunk 568 (publication:PMC10212584) is **exact** duplicate of chunk 527 (publication:PMC9508991)
  - this: "URL: https://www.clinicaltrials.gov ; Unique identifier: NCT03036124 ...."
  - first: "URL: https://www.clinicaltrials.gov ; Unique identifier: NCT03036124 ...."
- chunk 886 (fda:202293Orig1s020) is **exact** duplicate of chunk 611 (fda:202293Orig1s026)
  - this: "Secretagogues
5.5 Necrotizing Fasciitis of the Perineum (Fournier’s Gangrene)..."
  - first: "Secretagogues
5.5 Necrotizing Fasciitis of the Perineum (Fournier’s Gangrene)..."

Cross-trial twins (same text in records of DIFFERENT trials; detected, but kept searchable): 4
- chunk 113 (registry:NCT03877237): twin_exact:93
- chunk 130 (registry:NCT03877237): twin_exact:111
- chunk 160 (registry:NCT03448419): twin_near:0.85:133
- chunk 164 (registry:NCT03448419): twin_near:0.90:137

## Entities

| label | mentions | top canonical values |
|---|---|---|
| DRUG | 5023 | dapagliflozin (2278), placebo (1770), empagliflozin (876), sglt2_inhibitor (99) |
| OUTCOME | 3226 | serious_adverse_events (521), cv_death (375), hhf (363), egfr (308), kccq_tss (297) |
| PERCENT | 2360 | 95% (479), 40% (87), 1% (55), 0.1% (52), 0.2% (52) |
| DATE | 1826 | week 12 (147), 8 months (106), week 16 (82), daily (62), years (51) |
| POPULATION | 761 | type2_diabetes (289), hfref (218), hfpef (159), post_mi (58), acute_hf (33) |
| TRIAL | 598 | NCT03036124 (206), NCT03619213 (173), NCT03057977 (57), NCT03057951 (37), NCT04157751 (26) |
| ANALYSIS_SET | 239 | itt (163), safety_set (42), on_treatment (34) |

## Relations

| predicate | count |
|---|---|
| reports_effect_on | 79 |
| mentions_drug | 59 |
| has_secondary_outcome | 54 |
| reported_in | 14 |
| has_primary_outcome | 14 |
| enrolled | 14 |
| tested_in | 10 |
| sponsored_by | 10 |
| registered_as | 10 |
| compared_with | 10 |
| reviewed_in | 3 |

Five examples (check them against the source):

- (NCT03057951, **reports_effect_on**, cv_death) · registry:NCT03057951 · "Outcome measure (secondary): Time to Adjudicated Cardiovascular (CV) Death
Time frame: From randomization until completion of the planned tr"
- (NCT03036124, **mentions_drug**, dapagliflozin) · publication:PMC9508991 · "The efficacy and safety of dapagliflozin 10 mg once daily, compared with placebo, added to standard care was tested in patients with HFrEF i"
- (NCT03619213, **reports_effect_on**, all_cause_death) · fda:202293Orig1s026 · "There was no difference in all-cause mortality between arms (HR: 0.94; 95% CI: 0.83, 1.07;"
- (NCT03057951, **has_secondary_outcome**, egfr) · registry:NCT03057951 · "Time to the First Event in the Composite Renal Endpoint: Chronic Dialysis, Renal Transplant, or Sustained Reduction in eGFR (CKD-EPI)cr"
- (NCT03448419, **has_secondary_outcome**, Patient Global Impression of Change (PGI-C) in Heart Failure Symptoms at Week 12) · registry:NCT03448419 · "Patient Global Impression of Change (PGI-C) in Heart Failure Symptoms at Week 12"

## Evidence Frames

| source | method | frames | with outcome id | with trial |
|---|---|---|---|---|
| publication | regex_sentence | 26 | 20 | 26 |
| publication | regex_sentence+previous_sentence_outcome | 2 | 2 | 2 |
| publication | regex_sentence+primary_endpoint | 14 | 14 | 14 |
| publication | regex_sentence+total_events_rule | 1 | 1 | 1 |
| registry | registry_structured | 67 | 51 | 67 |
| regulatory_review | regex_sentence | 24 | 24 | 18 |
| regulatory_review | regex_sentence+previous_sentence_outcome | 3 | 3 | 3 |
| regulatory_review | regex_sentence+primary_endpoint | 13 | 13 | 7 |
| regulatory_review | regex_sentence+total_events_rule | 2 | 2 | 2 |

Five registry_structured frames:

- NCT03877237 · six_min_walk · hodges_lehmann_median_diff_vs_placebo 3.2 (-6.5–13.0) p 0.68626 · pop – · set itt · time At baseline and at week 16 or death prio · registry:NCT03877237
- NCT03057951 · Time to Onset of Diabetes Mellitus (DM) in Patients With Pre · hazard_ratio 0.84 (0.65–1.07) p 0.1539 · pop – · set Randomised Set (RS), including all rando · time From randomization until completion of t · registry:NCT03057951
- NCT04157751 · kccq_tss · odds_ratio 1.522 (0.927–2.501) p 0.0970 · pop – · set Randomised Set (RS), including all rando · time At baseline and at day 90. · registry:NCT04157751
- NCT03448406 · Change From Baseline to Week 12 in Chronic Heart Failure Que · median_difference_hl_estimate -0.07 (-0.35–0.2) p 0.5512 · pop – · set Participants in the randomised set (RS)  · time At baseline and at Week 12 · registry:NCT03448406
- NCT03057951 · kccq_css · mean_difference 1.32 (0.45–2.19) p 0.0028 · pop – · set safety_set · time At baseline and at week 12, week 32 and  · registry:NCT03057951

Five regex_sentence frames:

- NCT03036124 · cv_death_or_hhf · hazard_ratio 0.75 (0.65–0.85) p <0.0001 · pop – · set – · time – · fda:202293Orig1s020
- ? · total_hhf_and_cv_death · rate_ratio 0.77 (0.67–0.89) p <0.001 · pop – · set itt · time – · fda:202293Orig1s026
- NCT03036124 · cv_death · hazard_ratio 0.76 (0.65–0.88) p – · pop – · set – · time – · fda:202293Orig1s020
- NCT03619213 · cv_death · hazard_ratio 0.78 (0.67–0.91) p =0.69 · pop in those with HFimpEF · set – · time – · publication:PMC9800271
- NCT03619213 · cv_death · hazard_ratio 0.84 (0.61–1.14) p – · pop in those with HFimpEF · set – · time – · publication:PMC9800271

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
| registry:NCT03057977 | ok | 22 | 4.119 | entities |
| registry:NCT03057951 | ok | 22 | 0.709 | entities |
| registry:NCT03619213 | ok | 20 | 0.562 | entities |
| registry:NCT04157751 | ok | 27 | 0.774 | entities |
| registry:NCT03877224 | ok | 20 | 0.544 | entities |
| registry:NCT03877237 | ok | 19 | 0.523 | entities |
| registry:NCT03448406 | ok | 27 | 0.808 | entities |
| registry:NCT03448419 | ok | 26 | 0.821 | entities |
| registry:NCT03036124 | ok | 20 | 0.468 | entities |
| registry:NCT04564742 | ok | 14 | 0.379 | entities |
| publication:PMC8599073 | ok | 32 | 1.007 | entities |
| publication:PMC8599078 | ok | 34 | 1.014 | entities |
| publication:PMC8763045 | ok | 24 | 0.569 | entities |
| publication:PMC9890225 | ok | 33 | 0.913 | entities |
| publication:PMC9800271 | ok | 32 | 1.031 | entities |
| publication:PMC9815819 | ok | 33 | 0.779 | entities |
| publication:PMC9311476 | ok | 31 | 0.729 | entities |
| publication:PMC8938265 | ok | 30 | 0.853 | entities |
| publication:PMC11472896 | ok | 35 | 0.822 | entities |
| publication:PMC6774309 | ok | 22 | 0.597 | entities |
| publication:PMC9508991 | ok | 41 | 1.008 | entities |
| publication:PMC10212584 | ok | 37 | 0.888 | entities |
| fda:202293Orig1s026 | ok | 275 | 10.206 | entities |
| fda:202293Orig1s020 | ok | 315 | 9.904 | entities |
