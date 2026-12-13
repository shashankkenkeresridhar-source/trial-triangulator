# P2 ingestion report

Run 2026-12-13T22:12:11 · config hash b2cbdd9df0 · chunk size 256 / overlap 32 tokens

This run: 24 documents ingested, 0 unchanged documents skipped (hash check), 39.88 s.

## Corpus by format

| source type | format | documents | sections | chunks | exact-dup chunks | near-dup chunks |
|---|---|---|---|---|---|---|
| publication | xml | 12 | 235 | 384 | 2 | 0 |
| registry | json | 10 | 178 | 237 | 6 | 2 |
| regulatory_review | pdf | 2 | 288 | 590 | 31 | 14 |

## PDF text extraction

| document | pages | extractor | text quality | readable |
|---|---|---|---|---|
| fda:202293Orig1s026 | 162 | pypdf | 0.874 | True |
| fda:202293Orig1s020 | 192 | pypdf | 0.864 | True |

## Document-type classifier (TF-IDF + Logistic Regression)

Grouped 2-fold CV (whole documents held out): chunk accuracy **0.924**, macro-F1 0.9248, document accuracy by majority vote **1.0** (24 documents).

```
                   precision    recall  f1-score   support

      publication       0.89      0.91      0.90       384
         registry       0.94      0.94      0.94       237
regulatory_review       0.94      0.93      0.93       590

         accuracy                           0.92      1211
        macro avg       0.92      0.93      0.92      1211
     weighted avg       0.92      0.92      0.92      1211

```
Most indicative n-grams: **publication**: and, s1, iron, outcomes, figure, was, trials, supplementary; **registry**: mg empagliflozin, placebo, 10 mg, participants, conditions heart, empagliflozin, conditions, mg; **regulatory_review**: farxiga, dapagliflozin, none, farxiga dapagliflozin, snda, cv, review, cv death

## Section-type classifier (weak labels from headings)

Weak-label coverage: 0.6424 of chunks (778). Grouped 3-fold CV accuracy against the WEAK labels: **0.8252**, macro-F1 0.8113. These numbers measure agreement with the heading rules, not human-verified truth.

Weak label distribution: {'background': 73, 'methods': 158, 'population': 60, 'efficacy_results': 254, 'safety': 98, 'discussion': 135}
Predicted types for chunks without a weak label: {np.str_('discussion'): 124, np.str_('methods'): 104, np.str_('background'): 32, np.str_('efficacy_results'): 83, np.str_('safety'): 84, np.str_('population'): 6}

```
                  precision    recall  f1-score   support

      background       0.76      0.62      0.68        73
      discussion       0.74      0.78      0.76       135
efficacy_results       0.93      0.87      0.90       254
         methods       0.73      0.86      0.79       158
      population       0.83      0.90      0.86        60
          safety       0.92      0.84      0.88        98

        accuracy                           0.83       778
       macro avg       0.82      0.81      0.81       778
    weighted avg       0.83      0.83      0.83       778

```

## Duplicate examples

- chunk 26 (registry:NCT03057951) is **exact** duplicate of chunk 2 (registry:NCT03057977)
  - this: "Conditions: Heart Failure..."
  - first: "Conditions: Heart Failure..."
- chunk 72 (registry:NCT04157751) is **exact** duplicate of chunk 2 (registry:NCT03057977)
  - this: "Conditions: Heart Failure..."
  - first: "Conditions: Heart Failure..."
- chunk 125 (registry:NCT03877237) is **exact** duplicate of chunk 103 (registry:NCT03877224)
  - this: "Arm: Dapagliflozin (EXPERIMENTAL): Green, diamond shaped, film coated tablets 10 mg administered orally, once daily
Arm: Placebo (PLACEBO_COMPARATOR): Green, di..."
  - first: "Arm: Dapagliflozin (EXPERIMENTAL): Green, diamond shaped, film coated tablets 10 mg administered orally, once daily
Arm: Placebo (PLACEBO_COMPARATOR): Green, di..."

## Entities

| label | mentions | top canonical values |
|---|---|---|
| DRUG | 4772 | dapagliflozin (2023), placebo (1776), empagliflozin (873), sglt2_inhibitor (100) |
| PERCENT | 2376 | 95% (479), 40% (89), 60% (57), 1% (55), 0.2% (54) |
| OUTCOME | 2239 | kccq (548), cv_death (398), egfr (310), hhf (308), nt_probnp (208) |
| DATE | 1859 | week 12 (147), 8 months (112), week 16 (82), daily (64), years (51) |
| GPE | 810 | hf (57), kansas city (47), lvef (35), ef (32), abbott (30) |
| POPULATION | 778 | type2_diabetes (302), hfref (223), hfpef (159), post_mi (58), acute_hf (32) |
| TRIAL | 705 | NCT03036124 (263), NCT03619213 (224), NCT03057977 (61), NCT03057951 (38), NCT04157751 (28) |
| ANALYSIS_SET | 305 | itt (191), safety_set (72), on_treatment (42) |

## Relations

| predicate | count |
|---|---|
| mentions_drug | 62 |
| reports_effect_on | 53 |
| has_secondary_outcome | 50 |
| reported_in | 14 |
| has_primary_outcome | 14 |
| enrolled | 14 |
| tested_in | 10 |
| sponsored_by | 10 |
| registered_as | 10 |
| compared_with | 10 |
| reviewed_in | 3 |

Five examples (check them against the source):

- (NCT03448419, **has_primary_outcome**, six_min_walk) · registry:NCT03448419 · "Change From Baseline to Week 12 in Exercise Capacity as Measured by the 6-Minutes-Walking-Test (6MWT) Distance"
- (NCT04157751, **reports_effect_on**, kccq) · registry:NCT04157751 · "Outcome measure (secondary): Number of Participants With Improvement of at Least 10 Points in KCCQ-TSS After 90 Days of Treatment
Time frame"
- (NCT03036124, **reports_effect_on**, cv_death) · registry:NCT03036124 · "Outcome measure (secondary): Events Included in the Composite Endpoint of Recurrent Hospitalizations Due to Heart Failure and CV Death.
Time"
- (NCT03448419, **has_secondary_outcome**, Relative Change From Baseline to Week 12 in N-terminal Pro-brain Natriuretic Peptide (NTproBNP)) · registry:NCT03448419 · "Relative Change From Baseline to Week 12 in N-terminal Pro-brain Natriuretic Peptide (NTproBNP)"
- (NCT03619213, **mentions_drug**, dapagliflozin) · fda:202293Orig1s026 · "Summary
sNDA 202293 S26
FARXIGA® (Dapagliflozin)
Integrated Review Template, version date 2019/10/16
The single phase 3 trial DELIVER was an"

## Evidence Frames

| source | method | frames | with outcome id | with trial |
|---|---|---|---|---|
| publication | regex_sentence | 56 | 39 | 56 |
| publication | regex_sentence+previous_sentence_outcome | 7 | 7 | 7 |
| registry | registry_structured | 67 | 40 | 67 |
| regulatory_review | regex_sentence | 45 | 36 | 24 |
| regulatory_review | regex_sentence+previous_sentence_outcome | 5 | 5 | 2 |

Five registry_structured frames:

- NCT03877237 · physical_activity · hodges_lehmann_median_diff_vs_placebo -0.16 (-0.55–0.22) p 0.19748 · pop – · set itt · time At baseline and at end of study or death · registry:NCT03877237
- NCT03448419 · six_min_walk · median_difference_hl_estimate -4.0 (-16.0–6.0) p 0.4236 · pop – · set Randomised Set: All participants that we · time At baseline and at week 12 · registry:NCT03448419
- NCT03057951 · Time to Onset of Diabetes Mellitus (DM) in Patients With Pre · hazard_ratio 0.84 (0.65–1.07) p 0.1539 · pop – · set Randomised Set (RS), including all rando · time From randomization until completion of t · registry:NCT03057951
- NCT03036124 · cv_death · hazard_ratio 0.75 (0.65–0.85) p <0.0001 · pop – · set – · time Up to 27.8 months. · registry:NCT03036124
- NCT03619213 · cv_death · rate_ratio 0.77 (0.65–0.9) p 0.0017 · pop – · set itt · time Up to 42.1 months · registry:NCT03619213

Five regex_sentence frames:

- ? · cv_death · hazard_ratio 0.88 (0.74–1.05) p =0.17 · pop – · set – · time – · fda:202293Orig1s026
- NCT03619213 · cv_death · hazard_ratio 0.38 (0.17–0.87) p – · pop – · set – · time – · publication:PMC9800271
- ? · clinical_benefit · win_ratio 1.11 (1.03–1.21) p – · pop – · set – · time – · fda:202293Orig1s026
- NCT03619213 · cv_death · hazard_ratio 0.95 (0.78–1.15) p =0.09 · pop – · set – · time – · publication:PMC9800271
- NCT03619213 · ? · hazard_ratio 0.73 (0.41–1.29) p – · pop – · set – · time – · publication:PMC9800271

## Ingestion time per document (this run)

| document | status | chunks | seconds | slowest step |
|---|---|---|---|---|
| registry:NCT03057977 | ok | 24 | 4.41 | entities |
| registry:NCT03057951 | ok | 24 | 0.673 | entities |
| registry:NCT03619213 | ok | 22 | 0.533 | entities |
| registry:NCT04157751 | ok | 29 | 0.729 | entities |
| registry:NCT03877224 | ok | 22 | 0.528 | entities |
| registry:NCT03877237 | ok | 21 | 0.51 | entities |
| registry:NCT03448406 | ok | 29 | 0.778 | entities |
| registry:NCT03448419 | ok | 28 | 0.772 | entities |
| registry:NCT03036124 | ok | 22 | 0.438 | entities |
| registry:NCT04564742 | ok | 16 | 0.359 | entities |
| publication:PMC8599073 | ok | 32 | 0.974 | entities |
| publication:PMC8599078 | ok | 34 | 0.984 | entities |
| publication:PMC8763045 | ok | 24 | 0.565 | entities |
| publication:PMC9890225 | ok | 33 | 0.887 | entities |
| publication:PMC9800271 | ok | 32 | 0.948 | entities |
| publication:PMC9815819 | ok | 33 | 0.772 | entities |
| publication:PMC9311476 | ok | 31 | 0.714 | entities |
| publication:PMC8938265 | ok | 30 | 0.821 | entities |
| publication:PMC11472896 | ok | 35 | 0.816 | entities |
| publication:PMC6774309 | ok | 22 | 0.577 | entities |
| publication:PMC9508991 | ok | 41 | 0.973 | entities |
| publication:PMC10212584 | ok | 37 | 0.902 | entities |
| fda:202293Orig1s026 | ok | 275 | 10.052 | entities |
| fda:202293Orig1s020 | ok | 315 | 9.854 | entities |
