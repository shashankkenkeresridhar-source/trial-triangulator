# P7 check on development queries

## EMPEROR-Preserved primary outcome hazard ratio
*D01 · expected `answer`* · intent **exact** (distilbert) · one step

- FACT EMPEROR-Preserved (NCT03057951) · cv_death_or_hhf · hazard ratio 0.79 (0.69 to 0.9), p 0.0003 · scope overall · registry · corroborated by –
- EXPLAINED different population / subgroup / analysis set: scope overall vs subgroup (for patients with baseline scores <62.5) | hazard ratio 0.83 (0.69 to 1) [publication:PMC8763045]
- MISSING Known corpus gap: EMPEROR-Preserved: the FDA review exists (NDA 204629 SUPPL-33, approved 02/24/2022) and was downloaded, but its text layer is not machine-read
- INFERENCE EMPEROR-Preserved (NCT03057951) · cv_death_or_hhf: the interval lies entirely below 1 (10 mg Empagliflozin vs Placebo): statistically significant.

## does the drug help people whose heart still pumps normally
*D02 · expected `answer`* · intent **semantic** (distilbert) · one step


## which trials tested dapagliflozin
*D03 · expected `answer`* · intent **relational** (distilbert) · decomposed: 5 steps, coverage single 5 / decomposed 5 of 5

- CONFLICT unexplained difference (needs review): values 0.63 vs 0.38, same measure/scope/time as far as extracted | hazard ratio 0.63 (0.41 to 0.97) [publication:PMC9800271] vs hazard ratio 0.38 (0.17 to 0.87) [publication:PMC9800271]
- CONFLICT unexplained difference (needs review): values 0.82 vs 0.83, same measure/scope/time as far as extracted | hazard ratio 0.82 (0.73 to 0.92), p <0.001 [fda:202293Orig1s026] vs hazard ratio 0.83 (0.74 to 0.93), p 0.001 [fda:202293Orig1s026]
- EXPLAINED different population / subgroup / analysis set: scope subgroup (hfimpef) vs overall | hazard ratio 0.88 (0.74 to 1.05), p 0.17 [fda:202293Orig1s026]
- EXPLAINED same estimate, reported differently: scope overall vs subgroup (subgroup); same estimate, different interval | hazard ratio 0.8 (0.72 to 0.88) [fda:202293Orig1s026]
- MISSING Known corpus gap: DAPA-MI: no open-access publication linked from the registry (deliberate gap).
- INFERENCE DELIVER (NCT03619213) · all_cause_death: the interval includes 1, so no statistically significant difference.
- INFERENCE DELIVER (NCT03619213) · clinical_benefit: the interval lies entirely above 1 (the drug vs comparator): statistically significant.
- INFERENCE DELIVER (NCT03619213) · cv_death: the interval lies entirely below 1 (the drug vs comparator): statistically significant.
- INFERENCE DELIVER (NCT03619213) · cv_death_or_worsening_hf: the interval lies entirely below 1 (dapagliflozin vs placebo): statistically significant.

## change in 6-minute walk distance at 12 weeks
*D04 · expected `answer`* · intent **temporal** (distilbert) · one step

- FACT EMPERIAL-Preserved (NCT03448406) · six_min_walk · median difference hl estimate 4 (-5 to 13), p 0.3660 · scope overall · registry · corroborated by –
- FACT EMPERIAL-Reduced (NCT03448419) · six_min_walk · median difference hl estimate -4 (-16 to 6), p 0.4236 · scope overall · registry · corroborated by –
- INFERENCE EMPERIAL-Preserved (NCT03448406) · six_min_walk: the interval includes 0, so no statistically significant difference.
- INFERENCE EMPERIAL-Reduced (NCT03448419) · six_min_walk: the interval includes 0, so no statistically significant difference.
- INFERENCE Across trials, `six_min_walk`: EMPERIAL-Preserved (NCT03448406): null; EMPERIAL-Reduced (NCT03448419): null → same conclusion in every trial.

## compare DAPA-HF and DELIVER on cardiovascular death
*D05 · expected `partial_missing`* · intent **multi_hop** (distilbert) · decomposed: 2 steps, coverage single 2 / decomposed 2 of 2

- FACT DAPA-HF (NCT03036124) · cv_death · rate ratio 0.75 (0.65 to 0.88), p 0.0002 · scope overall · text · corroborated by –
- FACT DELIVER (NCT03619213) · cv_death · hazard ratio 0.88 (0.74 to 1.05), p 0.1678 · scope overall · registry · corroborated by fda:202293Orig1s026
- EXPLAINED different population / subgroup / analysis set: scope overall vs subgroup (according to hfimpef status) | hazard ratio 0.94 (0.75 to 1.19) [publication:PMC9800271]
- EXPLAINED different population / subgroup / analysis set: scope overall vs subgroup (among individuals with hfimpef) | hazard ratio 0.62 (0.41 to 0.96) [publication:PMC9800271]
- EXPLAINED different population / subgroup / analysis set: scope overall vs subgroup (among individuals with hfimpef) | hazard ratio 0.95 (0.78 to 1.15), p 0.09 [publication:PMC9800271]
- INFERENCE DAPA-HF (NCT03036124) · cv_death: the interval lies entirely below 1 (dapagliflozin vs placebo): statistically significant.
- INFERENCE DELIVER (NCT03619213) · cv_death: the interval includes 1, so no statistically significant difference.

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

## EMPULSE NT-proBNP change at day 30
*D07 · expected `answer`* · intent **temporal** (distilbert) · one step

- FACT EMPULSE (NCT04157751) · cv_death · hazard ratio 0.69 (0.45 to 1.08) · scope overall · text · corroborated by –
- FACT EMPULSE (NCT04157751) · kccq_tss · difference of adjusted mean 4.45 (0.32 to 8.59), p 0.0347 · scope overall · registry · corroborated by –
- FACT EMPULSE (NCT04157751) · kccq_tss · odds ratio 1.522 (0.927 to 2.501), p 0.0970 · scope overall · registry · corroborated by –
- CONFLICT unexplained difference (needs review): values 1.522 vs 0.67, same measure/scope/time as far as extracted | odds ratio 1.522 (0.927 to 2.501), p 0.0970 [registry:NCT04157751] vs odds ratio 0.67 (0.35 to 1.3), p 0.24 [publication:PMC9311476]
- EXPLAINED same result, different name: difference_of_adjusted_mean vs mean_difference | mean difference 4.45 (0.32 to 8.59) [publication:PMC8938265]
- EXPLAINED different measure, not comparable: difference_of_adjusted_mean vs odds_ratio | odds ratio 1.522 (0.927 to 2.501), p 0.0970 [registry:NCT04157751]
- INFERENCE EMPULSE (NCT04157751) · cv_death: the interval includes 1, so no statistically significant difference.
- INFERENCE EMPULSE (NCT04157751) · kccq_tss: the interval lies entirely above 0 (10 mg Empagliflozin vs Placebo): statistically significant.
- INFERENCE EMPULSE (NCT04157751) · kccq_tss: the interval includes 1, so no statistically significant difference.

## Are higher endothelin-1 levels bad news for HFrEF patients in DAPA-HF?
*D08 · expected `answer`* · intent **semantic** (distilbert) · one step


## Which trials reached primary completion in 2020?
*D09 · expected `answer`* · intent **temporal** (distilbert) · one step


## Which trials were sponsored by AstraZeneca?
*D10 · expected `answer`* · intent **relational** (distilbert) · one step


## Compare first HHF hazard ratios between EMPEROR-Reduced and EMPEROR-Preserved
*D11 · expected `answer`* · intent **multi_hop** (distilbert) · decomposed: 2 steps, coverage single 2 / decomposed 2 of 2

- FACT EMPEROR-Preserved (NCT03057951) · hhf · hazard ratio 0.71 (0.6 to 0.83), p <0.0001 · scope overall · registry · corroborated by –
- FACT EMPEROR-Reduced (NCT03057977) · hhf · hazard ratio 0.69 (0.59 to 0.81), p <0.0001 · scope overall · registry · corroborated by –
- MISSING Known corpus gap: EMPEROR-Preserved: the FDA review exists (NDA 204629 SUPPL-33, approved 02/24/2022) and was downloaded, but its text layer is not machine-read
- MISSING Known corpus gap: EMPEROR-Reduced: FDA approved the HFrEF indication as NDA 204629 SUPPL-26 (Efficacy-New Indication, 08/18/2021), but Drugs@FDA lists no review
- INFERENCE EMPEROR-Preserved (NCT03057951) · hhf: the interval lies entirely below 1 (10 mg Empagliflozin vs Placebo): statistically significant.
- INFERENCE EMPEROR-Reduced (NCT03057977) · hhf: the interval lies entirely below 1 (10 mg Empagliflozin vs Placebo): statistically significant.
- INFERENCE Across trials, `hhf`: EMPEROR-Preserved (NCT03057951): below; EMPEROR-Reduced (NCT03057977): below → same conclusion in every trial.

## DAPA-HF reports 0.74 and 0.75 for its composite endpoints. Contradiction?
*D12 · expected `flag_terminology`* · intent **exact** (distilbert) · one step

- FACT DAPA-HF (NCT03036124) · cv_death · hazard ratio 0.72 (0.63 to 0.83) · scope overall · text · corroborated by –
- FACT DAPA-HF (NCT03036124) · cv_death_or_hhf · hazard ratio 0.75 (0.65 to 0.85), p <0.0001 · scope overall · registry · corroborated by fda:202293Orig1s020
- FACT DAPA-HF (NCT03036124) · cv_death_or_worsening_hf · hazard ratio 0.74 (0.65 to 0.85), p <0.0001 · scope overall · registry · corroborated by –
- FACT DAPA-HF (NCT03036124) · total_hhf_and_cv_death · rate ratio 0.75 (0.65 to 0.88), p 0.0002 · scope overall · text · corroborated by –
- FACT DAPA-HF (NCT03036124) · worsening_hf · hazard ratio 0.74 (0.65 to 0.85), p <0.0001 · scope overall · text · corroborated by –
- CONFLICT unexplained difference (needs review): values 0.72 vs 0.85, same measure/scope/time as far as extracted | hazard ratio 0.72 (0.63 to 0.83) [fda:202293Orig1s020] vs hazard ratio 0.85 (0.74 to 0.96) [fda:202293Orig1s020]
- CONFLICT unexplained difference (needs review): values 0.72 vs 0.85, same measure/scope/time as far as extracted | hazard ratio 0.72 (0.63 to 0.83) [fda:202293Orig1s020] vs hazard ratio 0.85 (0.74 to 0.96) [fda:202293Orig1s020]
- INFERENCE DAPA-HF (NCT03036124) · cv_death: the interval lies entirely below 1 (the drug vs comparator): statistically significant.
- INFERENCE DAPA-HF (NCT03036124) · cv_death_or_hhf: the interval lies entirely below 1 (the drug vs Placebo): statistically significant.
- INFERENCE DAPA-HF (NCT03036124) · cv_death_or_worsening_hf: the interval lies entirely below 1 (the drug vs Placebo): statistically significant.
- INFERENCE DAPA-HF (NCT03036124) · total_hhf_and_cv_death: the interval lies entirely below 1 (dapagliflozin vs placebo): statistically significant.

## What was the effect of empagliflozin on stroke in EMPEROR-Preserved?
*D13 · expected `partial_missing`* · intent **exact** (distilbert) · one step

- FACT EMPEROR-Preserved (NCT03057951) · cv_death_or_hhf · hazard ratio 0.83 (0.69 to 1) · scope subgroup · text · corroborated by –
- FACT EMPEROR-Preserved (NCT03057951) · kccq_css · hazard ratio 0.82 (0.61 to 1.08) · scope subgroup · text · corroborated by –
- MISSING Known corpus gap: EMPEROR-Preserved: the FDA review exists (NDA 204629 SUPPL-33, approved 02/24/2022) and was downloaded, but its text layer is not machine-read
- INFERENCE EMPEROR-Preserved (NCT03057951) · cv_death_or_hhf: the interval includes 1, so no statistically significant difference.
- INFERENCE EMPEROR-Preserved (NCT03057951) · kccq_css: the interval includes 1, so no statistically significant difference.

## How many DAPA-HF patients were iron deficient?
*D14 · expected `answer`* · intent **unanswerable** (distilbert) · one step

- MISSING No extracted result for DAPA-HF (NCT03036124).
- MISSING The intent classifier judges this question out of scope for the corpus: treat any evidence with care.

## Did empagliflozin cause more serious side effects than placebo in patients hospitalised for heart failure?
*D15 · expected `answer`* · intent **semantic** (distilbert) · one step

- FACT EMPEROR-Reduced (NCT03057977) · total_hhf · hazard ratio 0.7 (0.58 to 0.85), p 0.0003 · scope overall · registry · corroborated by –
- FACT EMPULSE (NCT04157751) · clinical_benefit · win ratio 1.36 (1.09 to 1.68), p 0.0027 · scope overall · registry · corroborated by –
- MISSING Known corpus gap: EMPEROR-Reduced: FDA approved the HFrEF indication as NDA 204629 SUPPL-26 (Efficacy-New Indication, 08/18/2021), but Drugs@FDA lists no review
- INFERENCE EMPEROR-Reduced (NCT03057977) · total_hhf: the interval lies entirely below 1 (10 mg Empagliflozin vs Placebo): statistically significant.
- INFERENCE EMPULSE (NCT04157751) · clinical_benefit: the interval lies entirely above 1 (10 mg Empagliflozin vs Placebo): statistically significant.

## the DELIVER hazard ratio one
*app query* · intent **exact** (distilbert) · one step

- FACT DELIVER (NCT03619213) · all_cause_death · hazard ratio 0.94 (0.83 to 1.07), p 0.3425 · scope overall · registry · corroborated by –
- FACT DELIVER (NCT03619213) · cv_death · hazard ratio 0.88 (0.74 to 1.05), p 0.1678 · scope overall · registry · corroborated by –
- FACT DELIVER (NCT03619213) · cv_death_or_worsening_hf · hazard ratio 0.82 (0.73 to 0.92), p 0.0008 · scope overall · registry · corroborated by –
- FACT DELIVER (NCT03619213) · total_hhf_and_cv_death · rate ratio 0.77 (0.67 to 0.89), p 0.0003 · scope overall · text · corroborated by –
- FACT DELIVER (NCT03619213) · worsening_hf · hazard ratio 0.84 (0.61 to 1.14) · scope subgroup · text · corroborated by –
- EXPLAINED different population / subgroup / analysis set: scope overall vs subgroup (in participants with hfimpef) | hazard ratio 0.62 (0.41 to 0.96) [publication:PMC9800271]
- EXPLAINED different population / subgroup / analysis set: scope overall vs subpopulation | hazard ratio 0.83 (0.73 to 0.95), p 0.0085 [registry:NCT03619213]
- EXPLAINED different population / subgroup / analysis set: scope overall vs subgroup (in participants with hfimpef) | hazard ratio 0.74 (0.56 to 0.97) [publication:PMC9800271]
- EXPLAINED different measure, not comparable: hazard_ratio vs rate_ratio | rate ratio 0.68 (0.5 to 0.94) [publication:PMC9800271]
- INFERENCE DELIVER (NCT03619213) · all_cause_death: the interval includes 1, so no statistically significant difference.
- INFERENCE DELIVER (NCT03619213) · cv_death: the interval includes 1, so no statistically significant difference.
- INFERENCE DELIVER (NCT03619213) · cv_death_or_worsening_hf: the interval lies entirely below 1 (Dapa 10 mg vs Placebo): statistically significant.
- INFERENCE DELIVER (NCT03619213) · total_hhf_and_cv_death: the interval lies entirely below 1 (dapagliflozin vs placebo): statistically significant.

## which trials used a win ratio
*app query* · intent **relational** (distilbert) · decomposed: 3 steps, coverage single 3 / decomposed 3 of 3

- FACT DELIVER (NCT03619213) · clinical_benefit · win ratio 1.11 (1.03 to 1.21) · scope overall · text · corroborated by fda:202293Orig1s026
- FACT EMPULSE (NCT04157751) · clinical_benefit · win ratio 1.36 (1.09 to 1.68), p 0.0027 · scope overall · registry · corroborated by –
- FACT DAPA-MI (NCT04564742) · clinical_benefit · win ratio 1.34 (1.2 to 1.5), p <0.001 · scope overall · registry · corroborated by –
- EXPLAINED same estimate, reported differently: same estimate, p 0.0027 vs =0.0054 | win ratio 1.36 (1.09 to 1.68), p 0.0054 [publication:PMC8938265]
- MISSING Known corpus gap: DAPA-MI: no open-access publication linked from the registry (deliberate gap).
- INFERENCE DELIVER (NCT03619213) · clinical_benefit: the interval lies entirely above 1 (the drug vs comparator): statistically significant.
- INFERENCE EMPULSE (NCT04157751) · clinical_benefit: the interval lies entirely above 1 (10 mg Empagliflozin vs Placebo): statistically significant.
- INFERENCE DAPA-MI (NCT04564742) · clinical_benefit: the interval lies entirely above 1 (Dapa 10 mg vs Placebo): statistically significant.
- INFERENCE Across trials, `clinical_benefit`: EMPULSE (NCT04157751): above; DAPA-MI (NCT04564742): above → same conclusion in every trial.

