# P2 ingestion report

Run 2026-12-14T10:09:44 · config hash cec2cc99d5 · chunk size 256 / overlap 32 tokens

This run: 24 documents ingested, 0 unchanged documents skipped (hash check), 40.61 s.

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
| reports_effect_on | 83 |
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

- (NCT03619213, **reports_effect_on**, all_cause_death) · fda:202293Orig1s026 · "There was no difference in all-cause mortality between arms (HR: 0.94; 95% CI: 0.83, 1.07;"
- (NCT03877237, **reports_effect_on**, physical_activity) · registry:NCT03877237 · "Outcome measure (secondary): Change From Baseline at the End of the Study in the Total Time Spent in Light to Vigorous Physical Activity, as"
- (NCT03036124, **has_secondary_outcome**, egfr) · registry:NCT03036124 · "Subjects Included in the Composite Endpoint of ≥50% Sustained Decline in eGFR, ESRD or Renal Death."
- (empagliflozin, **tested_in**, NCT03057951) · registry:NCT03057951 · "Empagliflozin"
- (NCT03057977, **mentions_drug**, empagliflozin) · publication:PMC6774309 · "The long-term effects of empagliflozin on cardiovascular death and hospitalisation for HF across the spectrum of patients with HFpEF and HFr"

## Evidence Frames

| source | method | frames | with outcome id | with trial |
|---|---|---|---|---|
| publication | regex_sentence | 44 | 33 | 44 |
| publication | regex_sentence+previous_sentence_outcome | 3 | 3 | 3 |
| publication | regex_sentence+primary_endpoint | 15 | 15 | 15 |
| publication | regex_sentence+total_events_rule | 1 | 1 | 1 |
| registry | registry_structured | 67 | 51 | 67 |
| regulatory_review | regex_sentence | 32 | 32 | 23 |
| regulatory_review | regex_sentence+previous_sentence_outcome | 3 | 3 | 3 |
| regulatory_review | regex_sentence+primary_endpoint | 12 | 12 | 7 |
| regulatory_review | regex_sentence+total_events_rule | 3 | 3 | 2 |

Five registry_structured frames:

- NCT03057977 · cv_death · hazard_ratio 0.92 (0.75–1.12) p 0.4133 · pop – · set Randomised Set: All randomised patients. · time From randomisation until completion of t · registry:NCT03057977
- NCT04157751 · nt_probnp · adjusted_geometric_mean_ratio 0.9 (0.82–0.98) p 0.0176 · pop – · set Patients included the randomised set (RS · time From baseline to day 30. · registry:NCT04157751
- NCT03057977 · cv_death_or_hhf · hazard_ratio 0.75 (0.65–0.86) p <0.0001 · pop – · set Randomised Set: All randomised patients. · time From randomisation until completion of t · registry:NCT03057977
- NCT03877224 · kccq_pls · hodges_lehmann_median_diff_vs_placebo 3.12 (-0.09–5.37) p 0.23215 · pop – · set itt · time At baseline and at week 16 or death befo · registry:NCT03877224
- NCT03448419 · nt_probnp · adjusted_geometric_mean_ratio 0.91 (0.81–1.03) p 0.1410 · pop – · set Only participants in the randomised set  · time Within 3 weeks prior to treatment start  · registry:NCT03448419

Five regex_sentence frames:

- NCT03036124 · egfr · hazard_ratio 1.95 (1.53–2.5) p – · pop – · set – · time – · publication:PMC10212584
- NCT03619213 · total_hhf · relative_risk 0.79 (0.67–0.93) p =0.43 · pop in patients with LVEF consistently over 40% · set – · time – · publication:PMC9800271
- NCT03036124 · ? · odds_ratio 2.26 (1.57–3.26) p <0.001 · pop – · set – · time – · publication:PMC9508991
- NCT03619213 · clinical_benefit · win_ratio 1.11 (1.03–1.21) p – · pop – · set – · time – · fda:202293Orig1s026
- NCT03057951 · kccq_css · hazard_ratio 0.82 (0.61–1.08) p – · pop tertiles · set – · time – · publication:PMC8763045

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
| registry:NCT03057977 | ok | 22 | 4.154 | entities |
| registry:NCT03057951 | ok | 22 | 0.703 | entities |
| registry:NCT03619213 | ok | 20 | 0.561 | entities |
| registry:NCT04157751 | ok | 27 | 0.773 | entities |
| registry:NCT03877224 | ok | 20 | 0.56 | entities |
| registry:NCT03877237 | ok | 19 | 0.539 | entities |
| registry:NCT03448406 | ok | 27 | 0.827 | entities |
| registry:NCT03448419 | ok | 26 | 0.814 | entities |
| registry:NCT03036124 | ok | 20 | 0.468 | entities |
| registry:NCT04564742 | ok | 14 | 0.39 | entities |
| publication:PMC8599073 | ok | 32 | 1.041 | entities |
| publication:PMC8599078 | ok | 34 | 1.014 | entities |
| publication:PMC8763045 | ok | 24 | 0.574 | entities |
| publication:PMC9890225 | ok | 33 | 0.915 | entities |
| publication:PMC9800271 | ok | 32 | 1.06 | entities |
| publication:PMC9815819 | ok | 33 | 0.781 | entities |
| publication:PMC9311476 | ok | 31 | 0.735 | entities |
| publication:PMC8938265 | ok | 30 | 0.854 | entities |
| publication:PMC11472896 | ok | 35 | 0.818 | entities |
| publication:PMC6774309 | ok | 22 | 0.595 | entities |
| publication:PMC9508991 | ok | 41 | 1.01 | entities |
| publication:PMC10212584 | ok | 37 | 0.924 | entities |
| fda:202293Orig1s026 | ok | 275 | 10.211 | entities |
| fda:202293Orig1s020 | ok | 315 | 9.97 | entities |
