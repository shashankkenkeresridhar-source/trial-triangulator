# P7 check on development queries

## EMPEROR-Preserved primary outcome hazard ratio
*D01 · expected `answer`* · intent **exact** (distilbert) · one step

- FACT EMPEROR-Preserved (NCT03057951) · cv_death_or_hhf · hazard ratio 0.79 (0.69 to 0.9), p 0.0003 · scope overall · registry · corroborated by –
- CONFLICT unexplained difference (needs review): significance differs (below vs null); values 0.79 vs 0.83 | hazard ratio 0.79 (0.69 to 0.9), p 0.0003 [registry:NCT03057951] vs hazard ratio 0.83 (0.69 to 1) [publication:PMC8763045]
- MISSING Known corpus gap: EMPEROR-Preserved: the FDA review exists (NDA 204629 SUPPL-33, approved 02/24/2022) and was downloaded, but its text layer is not machine-read
- INFERENCE EMPEROR-Preserved (NCT03057951) · cv_death_or_hhf: the interval lies entirely below 1 (10 mg Empagliflozin vs Placebo): statistically significant.
- PASSAGE 1 publication:PMC8763045 · Results > Effect of Baseline HRQoL on Benefit With Empaglifl
- PASSAGE 2 registry:NCT03057951 · Results: primary outcome: Time to First Event of Adjudicated
- PASSAGE 3 registry:NCT03057951 · Results: secondary outcome: Occurrence of Adjudicated Hospit

## does the drug help people whose heart still pumps normally
*D02 · expected `answer`* · intent **semantic** (distilbert) · one step

- PASSAGE 1 registry:NCT04157751 · Brief summary
- PASSAGE 2 fda:202293Orig1s026 · 14.4 Heart Failure
- PASSAGE 3 registry:NCT03057951 · Brief summary

## which trials tested dapagliflozin
*D03 · expected `answer`* · intent **relational** (distilbert) · decomposed: 5 steps, coverage single 5 / decomposed 5 of 5

- GRAPH dapagliflozin -tested_in-> NCT03036124
- GRAPH dapagliflozin -tested_in-> NCT03619213
- GRAPH dapagliflozin -tested_in-> NCT03877224
- GRAPH dapagliflozin -tested_in-> NCT03877237
- GRAPH dapagliflozin -tested_in-> NCT04564742
- MISSING Known corpus gap: DAPA-MI: no open-access publication linked from the registry (deliberate gap).
- PASSAGE 1 publication:PMC9800271 · Discussion
- PASSAGE 2 fda:202293Orig1s026 · 7.3 Results of Analyses of Clinical Trials/Studies
- PASSAGE 3 fda:202293Orig1s026 · 6.1 Clinical Trials Experience

## change in 6-minute walk distance at 12 weeks
*D04 · expected `answer`* · intent **temporal** (distilbert) · one step

- FACT EMPERIAL-Preserved (NCT03448406) · six_min_walk · median difference hl estimate 4 (-5 to 13), p 0.3660 · scope overall · registry · corroborated by –
- FACT EMPERIAL-Preserved (NCT03448406) · six_min_walk · median difference hl estimate 3 (-4 to 11), p 0.3657 · scope overall · registry · corroborated by –
- FACT EMPERIAL-Reduced (NCT03448419) · six_min_walk · median difference hl estimate -4 (-16 to 6), p 0.4236 · scope overall · registry · corroborated by –
- FACT EMPERIAL-Reduced (NCT03448419) · six_min_walk · median difference hl estimate 0 (-9 to 9), p 0.9830 · scope overall · registry · corroborated by –
- EXPLAINED different time point: time ['12w'] vs ['6w'] | median difference hl estimate 3 (-4 to 11), p 0.3657 [registry:NCT03448406]
- EXPLAINED different time point: time ['12w'] vs ['6w'] | median difference hl estimate 0 (-9 to 9), p 0.9830 [registry:NCT03448419]
- INFERENCE EMPERIAL-Preserved (NCT03448406) · six_min_walk: the interval includes 0, so no statistically significant difference.
- INFERENCE EMPERIAL-Reduced (NCT03448419) · six_min_walk: the interval includes 0, so no statistically significant difference.
- INFERENCE Across trials, `six_min_walk`: EMPERIAL-Preserved (NCT03448406): null; EMPERIAL-Reduced (NCT03448419): null → same conclusion in every trial.
- PASSAGE 1 registry:NCT03448419 · Results: primary outcome: Change From Baseline to Week 12 in
- PASSAGE 2 registry:NCT03448406 · Results: primary outcome: Change From Baseline to Week 12 in
- PASSAGE 3 registry:NCT03448419 · Planned outcomes

## compare DAPA-HF and DELIVER on cardiovascular death
*D05 · expected `partial_missing`* · intent **multi_hop** (distilbert) · decomposed: 2 steps, coverage single 2 / decomposed 2 of 2

- FACT DELIVER (NCT03619213) · cv_death · hazard ratio 0.88 (0.74 to 1.05), p 0.1678 · scope overall · registry · corroborated by fda:202293Orig1s026
- CONFLICT unexplained difference (needs review): values 0.88 vs 0.94, same measure/scope/time as far as extracted | hazard ratio 0.88 (0.74 to 1.05), p 0.1678 [registry:NCT03619213] vs hazard ratio 0.94 (0.75 to 1.19) [publication:PMC9800271]
- EXPLAINED different population / subgroup / analysis set: scope overall vs subgroup (among individuals with hfimpef) | hazard ratio 0.62 (0.41 to 0.96) [publication:PMC9800271]
- EXPLAINED different population / subgroup / analysis set: scope overall vs subgroup (in those with lvef consistently over 40%) | hazard ratio 0.95 (0.78 to 1.15), p 0.09 [publication:PMC9800271]
- MISSING No extracted result for DAPA-HF (NCT03036124) on cv_death.
- INFERENCE DELIVER (NCT03619213) · cv_death: the interval includes 1, so no statistically significant difference.
- PASSAGE 1 fda:202293Orig1s026 · 14.4 Heart Failure
- PASSAGE 2 registry:NCT03036124 · Results: secondary outcome: Subjects Included in the Composi
- PASSAGE 3 registry:NCT03036124 · Results: primary outcome: Subjects Included in the Composite

## How many participants were randomised in NCT03036124?
*D06 · expected `answer`* · intent **exact** (distilbert) · one step

- FACT DAPA-HF (NCT03036124) · all_cause_death · hazard ratio 0.83 (0.71 to 0.97), p 0.0217 · scope overall · registry · corroborated by –
- FACT DAPA-HF (NCT03036124) · cv_death_or_hhf · hazard ratio 0.75 (0.65 to 0.85), p <0.0001 · scope overall · registry · corroborated by –
- FACT DAPA-HF (NCT03036124) · cv_death_or_worsening_hf · hazard ratio 0.74 (0.65 to 0.85), p <0.0001 · scope overall · registry · corroborated by –
- FACT DAPA-HF (NCT03036124) · egfr · hazard ratio 0.71 (0.44 to 1.16), p 0.1681 · scope overall · registry · corroborated by –
- INFERENCE DAPA-HF (NCT03036124) · all_cause_death: the interval lies entirely below 1 (the drug vs Placebo): statistically significant.
- INFERENCE DAPA-HF (NCT03036124) · cv_death_or_hhf: the interval lies entirely below 1 (the drug vs Placebo): statistically significant.
- INFERENCE DAPA-HF (NCT03036124) · cv_death_or_worsening_hf: the interval lies entirely below 1 (the drug vs Placebo): statistically significant.
- INFERENCE DAPA-HF (NCT03036124) · egfr: the interval includes 1, so no statistically significant difference.
- PASSAGE 1 registry:NCT03036124 · Results: secondary outcome: Subjects Included in the Endpoin
- PASSAGE 2 registry:NCT03036124 · Results: secondary outcome: Subjects Included in the Composi
- PASSAGE 3 registry:NCT03036124 · Results: primary outcome: Subjects Included in the Composite

## EMPULSE NT-proBNP change at day 30
*D07 · expected `answer`* · intent **temporal** (distilbert) · one step

- FACT EMPULSE (NCT04157751) · nt_probnp · adjusted geometric mean ratio 0.9 (0.82 to 0.98), p 0.0176 · scope overall · registry · corroborated by –
- INFERENCE EMPULSE (NCT04157751) · nt_probnp: the interval lies entirely below 1 (10 mg Empagliflozin vs Placebo): statistically significant.
- PASSAGE 1 registry:NCT04157751 · Results: secondary outcome: Change From Baseline in Log-tran
- PASSAGE 2 registry:NCT04157751 · Planned outcomes
- PASSAGE 3 publication:PMC8938265 · Results > Secondary outcomes

## Are higher endothelin-1 levels bad news for HFrEF patients in DAPA-HF?
*D08 · expected `answer`* · intent **semantic** (distilbert) · one step

- PASSAGE 1 publication:PMC10212584 · Discussion > Limitations
- PASSAGE 2 publication:PMC10212584 · Abstract > Conclusions:
- PASSAGE 3 publication:PMC10212584 · Discussion

## Which trials reached primary completion in 2020?
*D09 · expected `answer`* · intent **temporal** (distilbert) · one step

- PASSAGE 1 fda:202293Orig1s026 · 13 Summary of Regulatory History
- PASSAGE 2 registry:NCT03036124 · Study overview
- PASSAGE 3 fda:202293Orig1s026 · 7.2.3 Statistical Analysis Plan

## Which trials were sponsored by AstraZeneca?
*D10 · expected `answer`* · intent **relational** (distilbert) · decomposed: 5 steps, coverage single 5 / decomposed 5 of 5

- GRAPH NCT03036124 -sponsored_by-> AstraZeneca
- GRAPH NCT03619213 -sponsored_by-> AstraZeneca
- GRAPH NCT03877224 -sponsored_by-> AstraZeneca
- GRAPH NCT03877237 -sponsored_by-> AstraZeneca
- GRAPH NCT04564742 -sponsored_by-> AstraZeneca
- MISSING Known corpus gap: DAPA-MI: no open-access publication linked from the registry (deliberate gap).
- PASSAGE 1 fda:202293Orig1s026 · 19 Involvement in the planning and/or conduct of the study (
- PASSAGE 2 fda:202293Orig1s026 · Front matter
- PASSAGE 3 publication:PMC9800271 · Discussion

## Compare first HHF hazard ratios between EMPEROR-Reduced and EMPEROR-Preserved
*D11 · expected `answer`* · intent **multi_hop** (distilbert) · decomposed: 2 steps, coverage single 2 / decomposed 2 of 2

- FACT EMPEROR-Preserved (NCT03057951) · hhf · hazard ratio 0.71 (0.6 to 0.83), p <0.0001 · scope overall · registry · corroborated by –
- FACT EMPEROR-Reduced (NCT03057977) · hhf · hazard ratio 0.69 (0.59 to 0.81), p <0.0001 · scope overall · registry · corroborated by –
- MISSING Known corpus gap: EMPEROR-Preserved: the FDA review exists (NDA 204629 SUPPL-33, approved 02/24/2022) and was downloaded, but its text layer is not machine-read
- MISSING Known corpus gap: EMPEROR-Reduced: FDA approved the HFrEF indication as NDA 204629 SUPPL-26 (Efficacy-New Indication, 08/18/2021), but Drugs@FDA lists no review
- INFERENCE EMPEROR-Preserved (NCT03057951) · hhf: the interval lies entirely below 1 (10 mg Empagliflozin vs Placebo): statistically significant.
- INFERENCE EMPEROR-Reduced (NCT03057977) · hhf: the interval lies entirely below 1 (10 mg Empagliflozin vs Placebo): statistically significant.
- INFERENCE Across trials, `hhf`: EMPEROR-Preserved (NCT03057951): below; EMPEROR-Reduced (NCT03057977): below → same conclusion in every trial.
- PASSAGE 1 registry:NCT03057951 · Results: secondary outcome: Time to First Adjudicated Hospit
- PASSAGE 2 registry:NCT03057951 · Results: secondary outcome: Occurrence of Adjudicated Hospit
- PASSAGE 3 registry:NCT03057951 · Results: primary outcome: Time to First Event of Adjudicated

## DAPA-HF reports 0.74 and 0.75 for its composite endpoints. Contradiction?
*D12 · expected `flag_terminology`* · intent **exact** (distilbert) · one step

- FACT DAPA-HF (NCT03036124) · cv_death · hazard ratio 0.85 (0.74 to 0.96) · scope overall · text · corroborated by fda:202293Orig1s020
- FACT DAPA-HF (NCT03036124) · cv_death_or_hhf · hazard ratio 0.75 (0.65 to 0.85), p <0.0001 · scope overall · registry · corroborated by fda:202293Orig1s020
- FACT DAPA-HF (NCT03036124) · cv_death_or_worsening_hf · hazard ratio 0.74 (0.65 to 0.85), p <0.0001 · scope overall · registry · corroborated by –
- FACT DAPA-HF (NCT03036124) · total_hhf_and_cv_death · rate ratio 0.75 (0.65 to 0.88), p 0.0002 · scope overall · text · corroborated by –
- FACT DAPA-HF (NCT03036124) · worsening_hf · hazard ratio 0.74 (0.65 to 0.85), p <0.0001 · scope overall · text · corroborated by –
- EXPLAINED different population / subgroup / analysis set: scope overall vs sensitivity | hazard ratio 0.72 (0.63 to 0.83) [fda:202293Orig1s020]
- INFERENCE The numbers in the question are different results, not one result reported twice: 0.74 = cv_death_or_worsening_hf (hazard ratio), worsening_hf (hazard ratio); 0
- INFERENCE DAPA-HF (NCT03036124) · cv_death: the interval lies entirely below 1 (the drug vs comparator): statistically significant.
- INFERENCE DAPA-HF (NCT03036124) · cv_death_or_hhf: the interval lies entirely below 1 (the drug vs Placebo): statistically significant.
- INFERENCE DAPA-HF (NCT03036124) · cv_death_or_worsening_hf: the interval lies entirely below 1 (the drug vs Placebo): statistically significant.
- PASSAGE 1 fda:202293Orig1s020 · 5.6 Results of Analyses of Clinical Trials/Studies
- PASSAGE 2 fda:202293Orig1s020 · 5.6 Results of Analyses of Clinical Trials/Studies
- PASSAGE 3 fda:202293Orig1s020 · 5.6 Results of Analyses of Clinical Trials/Studies

## What was the effect of empagliflozin on stroke in EMPEROR-Preserved?
*D13 · expected `partial_missing`* · intent **exact** (distilbert) · one step

- MISSING No extracted result for EMPEROR-Preserved (NCT03057951) on stroke.
- MISSING Known corpus gap: EMPEROR-Preserved: the FDA review exists (NDA 204629 SUPPL-33, approved 02/24/2022) and was downloaded, but its text layer is not machine-read
- PASSAGE 1 publication:PMC9890225 · Discussion
- PASSAGE 2 publication:PMC8763045 · Results > Effect of Baseline HRQoL on Benefit With Empaglifl
- PASSAGE 3 publication:PMC9890225 · Discussion

## How many DAPA-HF patients were iron deficient?
*D14 · expected `answer`* · intent **unanswerable** (distilbert) · one step

- FACT DAPA-HF (NCT03036124) · cv_death_or_worsening_hf · hazard ratio 0.74 (0.65 to 0.85) · scope overall · text · corroborated by –
- EXPLAINED same estimate, reported differently: scope overall vs subgroup; same estimate, different interval | hazard ratio 0.74 (0.58 to 0.92) [publication:PMC9508991]
- EXPLAINED different population / subgroup / analysis set: scope overall vs subgroup | hazard ratio 0.81 (0.63 to 1.03), p 0.59 [publication:PMC9508991]
- INFERENCE DAPA-HF (NCT03036124) · cv_death_or_worsening_hf: the interval lies entirely below 1 (dapagliflozin vs placebo): statistically significant.
- PASSAGE 1 publication:PMC9508991 · Abstract > Results:
- PASSAGE 2 publication:PMC9508991 · Results > Effects of Dapagliflozin on Markers of Iron Metabo
- PASSAGE 3 publication:PMC9508991 · Results > Effects of Dapagliflozin on Hematocrit, Hemoglobin

## Did empagliflozin cause more serious side effects than placebo in patients hospitalised for heart failure?
*D15 · expected `answer`* · intent **semantic** (distilbert) · one step

- PASSAGE 1 registry:NCT03057977 · Results: adverse events
- PASSAGE 2 registry:NCT04157751 · Results: adverse events
- PASSAGE 3 publication:PMC8938265 · Abstract

## the DELIVER hazard ratio one
*app query* · intent **exact** (distilbert) · one step

- FACT DELIVER (NCT03619213) · all_cause_death · hazard ratio 0.94 (0.83 to 1.07), p 0.3425 · scope overall · registry · corroborated by –
- FACT DELIVER (NCT03619213) · cv_death · hazard ratio 0.88 (0.74 to 1.05), p 0.1678 · scope overall · registry · corroborated by –
- FACT DELIVER (NCT03619213) · cv_death_or_worsening_hf · hazard ratio 0.82 (0.73 to 0.92), p 0.0008 · scope overall · registry · corroborated by –
- FACT DELIVER (NCT03619213) · total_hhf_and_cv_death · rate ratio 0.68 (0.5 to 0.94) · scope overall · text · corroborated by –
- FACT DELIVER (NCT03619213) · worsening_hf · hazard ratio 0.84 (0.61 to 1.14) · scope overall · text · corroborated by –
- CONFLICT unexplained difference (needs review): significance differs (null vs below); values 0.88 vs 0.62 | hazard ratio 0.88 (0.74 to 1.05), p 0.1678 [registry:NCT03619213] vs hazard ratio 0.62 (0.41 to 0.96) [publication:PMC9800271]
- CONFLICT GENUINE CONTRADICTION: NLI contradiction 0.949 | rate ratio 0.68 (0.5 to 0.94) [publication:PMC9800271] vs rate ratio 0.77 (0.67 to 0.89), p 0.0003 [fda:202293Orig1s026]
- EXPLAINED different population / subgroup / analysis set: scope overall vs subpopulation | hazard ratio 0.83 (0.73 to 0.95), p 0.0085 [registry:NCT03619213]
- EXPLAINED different population / subgroup / analysis set: scope overall vs subgroup (in participants with hfimpef) | hazard ratio 0.74 (0.56 to 0.97) [publication:PMC9800271]
- INFERENCE DELIVER (NCT03619213) · all_cause_death: the interval includes 1, so no statistically significant difference.
- INFERENCE DELIVER (NCT03619213) · cv_death: the interval includes 1, so no statistically significant difference.
- INFERENCE DELIVER (NCT03619213) · cv_death_or_worsening_hf: the interval lies entirely below 1 (Dapa 10 mg vs Placebo): statistically significant.
- INFERENCE DELIVER (NCT03619213) · total_hhf_and_cv_death: the interval lies entirely below 1 (dapagliflozin vs comparator): statistically significant.
- PASSAGE 1 fda:202293Orig1s026 · 14.4 Heart Failure
- PASSAGE 2 publication:PMC9800271 · Abstract
- PASSAGE 3 registry:NCT03619213 · Results: secondary outcome: Subjects Included in the Endpoin

## which trials used a win ratio
*app query* · intent **relational** (distilbert) · decomposed: 3 steps, coverage single 3 / decomposed 3 of 3

- GRAPH NCT03619213 -reports_effect_on-> clinical_benefit
- GRAPH NCT04157751 -reports_effect_on-> clinical_benefit
- GRAPH NCT04564742 -reports_effect_on-> clinical_benefit
- FACT DELIVER (NCT03619213) · clinical_benefit · win ratio 1.11 (1.03 to 1.21) · scope overall · text · corroborated by –
- FACT EMPULSE (NCT04157751) · clinical_benefit · win ratio 1.36 (1.09 to 1.68), p 0.0027 · scope overall · registry · corroborated by –
- FACT DAPA-MI (NCT04564742) · clinical_benefit · win ratio 1.34 (1.2 to 1.5), p <0.001 · scope overall · registry · corroborated by –
- EXPLAINED same estimate, reported differently: same estimate, p 0.0027 vs =0.0054 | win ratio 1.36 (1.09 to 1.68), p 0.0054 [publication:PMC8938265]
- MISSING Known corpus gap: DAPA-MI: no open-access publication linked from the registry (deliberate gap).
- INFERENCE DELIVER (NCT03619213) · clinical_benefit: the interval lies entirely above 1 (the drug vs comparator): statistically significant.
- INFERENCE EMPULSE (NCT04157751) · clinical_benefit: the interval lies entirely above 1 (10 mg Empagliflozin vs Placebo): statistically significant.
- INFERENCE DAPA-MI (NCT04564742) · clinical_benefit: the interval lies entirely above 1 (Dapa 10 mg vs Placebo): statistically significant.
- INFERENCE Across trials, `clinical_benefit`: DELIVER (NCT03619213): above; EMPULSE (NCT04157751): above; DAPA-MI (NCT04564742): above → same conclusion in every trial.
- PASSAGE 1 publication:PMC9800271 · Abstract
- PASSAGE 2 fda:202293Orig1s026 · 7.3 Results of Analyses of Clinical Trials/Studies
- PASSAGE 3 fda:202293Orig1s026 · 1 Summary of Regulatory Action

