# P3 retriever comparison

Top results per strategy (doc · heading · first words). Development examples only, not evaluation queries.

## [exact] EMPEROR-Preserved primary outcome hazard ratio

Router: **exact**, weights {'bm25': 0.7, 'dense': 0.2, 'graph': 0.1}; why: trial(s) named: ['NCT03057951']
Focus trials (per-trial BM25 lists): ['NCT03057951']

**bm25** · 0.0017s
  1. `publication:PMC9890225` · Results > Effect of empagliflozin on outcomes · "SBP ( Figure 4 , right). Empagliflozin’s treatment effects were not different on cardiovascular death (..."
  2. `publication:PMC8763045` · Results > Effect of Baseline HRQoL on Benefit With Empaglifl · "Empagliflozin reduced the primary outcome of time to cardiovascular death or HF hospitalization across the entire..."
  3. `publication:PMC9890225` · Results > Effect of empagliflozin on outcomes · "The cumulative incidence function for the primary outcome (cardiovascular death or heart failure hospitalization) according to..."
  4. `publication:PMC9890225` · Methods > Outcome measures · "The primary endpoint of the composite of adjudicated cardiovascular death or hospitalization for heart failure was..."
  5. `publication:PMC8599078` · Results > Influence of region and race/ethnicity on effect o · "The magnitude of the effect of empagliflozin on the primary composite outcome and total hospitalizations for..."

**bm25_expanded** · 0.0012s
  1. `publication:PMC9890225` · Results > Effect of empagliflozin on outcomes · "SBP ( Figure 4 , right). Empagliflozin’s treatment effects were not different on cardiovascular death (..."
  2. `publication:PMC8763045` · Results > Effect of Baseline HRQoL on Benefit With Empaglifl · "Empagliflozin reduced the primary outcome of time to cardiovascular death or HF hospitalization across the entire..."
  3. `publication:PMC9890225` · Results > Effect of empagliflozin on outcomes · "The cumulative incidence function for the primary outcome (cardiovascular death or heart failure hospitalization) according to..."
  4. `publication:PMC9890225` · Methods > Outcome measures · "The primary endpoint of the composite of adjudicated cardiovascular death or hospitalization for heart failure was..."
  5. `publication:PMC8599078` · Results > Influence of region and race/ethnicity on effect o · "The magnitude of the effect of empagliflozin on the primary composite outcome and total hospitalizations for..."

**dense** · 0.0083s
  1. `publication:PMC8599073` · Discussion > Limitations · "Some limitations should be highlighted. The primary outcome model could not be fully validated because information..."
  2. `publication:PMC8599073` · Results > EMPEROR-Reduced derivation models > Biomarker comb · "Given the dominant roles of NT-proBNP and hs-cTnT in influencing patient risks of the primary outcome..."
  3. `publication:PMC9890225` · Results > Effect of empagliflozin on outcomes · "The cumulative incidence function for the primary outcome (cardiovascular death or heart failure hospitalization) according to..."
  4. `publication:PMC8599073` · Methods > Statistical analysis · "For the primary composite outcome of HF hospitalization or cardiovascular death, and for all-cause mortality, multivariable..."
  5. `publication:PMC8599073` · Results > EMPEROR-Reduced derivation models > Primary compos · "The primary composite outcome of HF hospitalization or cardiovascular death occurred in 823 (22%) of 3730..."

**graph** · 0.0021s
  1. `registry:NCT03057951` · Results: primary outcome: Time to First Event of Adjudicated · "Outcome measure (primary): Time to First Event of Adjudicated Cardiovascular (CV) Death or Adjudicated Hospitalisation for..."
  2. `registry:NCT03057951` · Results: secondary outcome: Occurrence of Adjudicated Hospit · "Outcome measure (secondary): Occurrence of Adjudicated Hospitalisation for Heart Failure (HHF) (First and Recurrent) Time frame:..."
  3. `registry:NCT03057951` · Results: secondary outcome: eGFR (CKD-EPI) cr Slope of Chang · "Outcome measure (secondary): eGFR (CKD-EPI) cr Slope of Change From Baseline Time frame: At baseline, week..."
  4. `registry:NCT03057951` · Results: secondary outcome: Time to the First Event in the C · "Outcome measure (secondary): Time to the First Event in the Composite Renal Endpoint: Chronic Dialysis, Renal..."
  5. `registry:NCT03057951` · Results: secondary outcome: Time to First Adjudicated Hospit · "Outcome measure (secondary): Time to First Adjudicated Hospitalisation for Heart Failure (HHF) Time frame: From randomization..."

**hybrid** · 0.0061s
  1. `publication:PMC8763045` · Results > Effect of Baseline HRQoL on Benefit With Empaglifl · "Empagliflozin reduced the primary outcome of time to cardiovascular death or HF hospitalization across the entire..."
  2. `registry:NCT03057951` · Results: primary outcome: Time to First Event of Adjudicated · "Outcome measure (primary): Time to First Event of Adjudicated Cardiovascular (CV) Death or Adjudicated Hospitalisation for..."
  3. `registry:NCT03057951` · Results: secondary outcome: Time to All-cause Mortality · "Outcome measure (secondary): Time to All-cause Mortality Time frame: From randomization until completion of the planned..."
  4. `publication:PMC9890225` · Results > Effect of empagliflozin on outcomes · "The cumulative incidence function for the primary outcome (cardiovascular death or heart failure hospitalization) according to..."
  5. `registry:NCT03057951` · Results: secondary outcome: Time to Adjudicated Cardiovascul · "Outcome measure (secondary): Time to Adjudicated Cardiovascular (CV) Death Time frame: From randomization until completion of..."

**router** · 0.0113s
  1. `publication:PMC8763045` · Results > Effect of Baseline HRQoL on Benefit With Empaglifl · "Empagliflozin reduced the primary outcome of time to cardiovascular death or HF hospitalization across the entire..."
  2. `registry:NCT03057951` · Results: primary outcome: Time to First Event of Adjudicated · "Outcome measure (primary): Time to First Event of Adjudicated Cardiovascular (CV) Death or Adjudicated Hospitalisation for..."
  3. `registry:NCT03057951` · Results: secondary outcome: Occurrence of Adjudicated Hospit · "Outcome measure (secondary): Occurrence of Adjudicated Hospitalisation for Heart Failure (HHF) (First and Recurrent) Time frame:..."
  4. `registry:NCT03057951` · Results: secondary outcome: Time to Adjudicated Cardiovascul · "Outcome measure (secondary): Time to Adjudicated Cardiovascular (CV) Death Time frame: From randomization until completion of..."
  5. `registry:NCT03057951` · Results: secondary outcome: Time to All-cause Mortality · "Outcome measure (secondary): Time to All-cause Mortality Time frame: From randomization until completion of the planned..."

**dense [bge-small-en-v1.5]**
  1. `publication:PMC8599073` · Results > EMPEROR-Reduced derivation models > Primary compos · "2 years. Comparing top and bottom deciles of risk, the observed event rates are 71.8% and..."
  2. `publication:PMC8599073` · Results > EMPEROR-Reduced derivation models > Primary compos · "1.00 (reference) | | | 3-6 | 1.55 (1.23-1.95) | 14.0 | 0.44 (0.12) | 0.0002..."
  3. `publication:PMC8599073` · Results > EMPEROR-Reduced derivation models > Primary compos · "The primary composite outcome of HF hospitalization or cardiovascular death occurred in 823 (22%) of 3730..."
  4. `publication:PMC8599073` · Results > EMPEROR-Reduced derivation models > Primary compos · "stratified patients into equal-sized thirds of risk, each containing over 1200 patients per risk tertile. Figure..."
  5. `publication:PMC8599073` · Abstract > Methods and results · "In EMPEROR-Reduced, 33 candidate variables were pre-selected. Multivariable Cox regression models were developed using stepwise selection..."

**dense [pubmedbert-base-embeddings]**
  1. `publication:PMC8599073` · Results > EMPEROR-Reduced derivation models > Primary compos · "stratified patients into equal-sized thirds of risk, each containing over 1200 patients per risk tertile. Figure..."
  2. `publication:PMC8599073` · Results > EMPEROR-Reduced derivation models > Primary compos · "The primary composite outcome of HF hospitalization or cardiovascular death occurred in 823 (22%) of 3730..."
  3. `publication:PMC9890225` · Methods > Outcome measures · "The primary endpoint of the composite of adjudicated cardiovascular death or hospitalization for heart failure was..."
  4. `publication:PMC8599073` · Results > EMPEROR-Reduced derivation models > Primary compos · "2 years. Comparing top and bottom deciles of risk, the observed event rates are 71.8% and..."
  5. `publication:PMC9890225` · Methods > Statistical analyses · "The effect of empagliflozin compared with placebo on the time-to-first event analyses was examined using Cox..."

## [semantic] does the drug help people whose heart still pumps normally

Router: **semantic**, weights {'bm25': 0.2, 'dense': 0.7, 'graph': 0.1}; why: no special features -> semantic (dense-heavy)

**bm25** · 0.0017s
  1. `registry:NCT04157751` · Brief summary · "This is a study in adults who are in hospital for acute heart failure. The purpose..."
  2. `fda:202293Orig1s020` · 11 Summary of Regulatory History · "Sponsor-FDA meetings related to the DAPA-HF Trial are listed below: June 30, 2016, PIND 130631 Type..."
  3. `publication:PMC8599073` · Discussion · "and was vastly more complex to compute than the EMPEROR-Reduced risk scores. Our powerful and parsimonious..."
  4. `fda:202293Orig1s020` · 17 PATIENT COUNSELING INFORMATION · "to your healthcare provider about what to do if you get symptoms of a yeast infection..."
  5. `publication:PMC9815819` · Discussion > Prevalence of and Outcomes According to Frailty · "The mean FI in DELIVER, calculated using the Rockwood cumulative deficits approach, was 0.248 (SD 0.092)...."

**bm25_expanded** · 0.0013s
  1. `registry:NCT04157751` · Brief summary · "This is a study in adults who are in hospital for acute heart failure. The purpose..."
  2. `fda:202293Orig1s020` · 11 Summary of Regulatory History · "Sponsor-FDA meetings related to the DAPA-HF Trial are listed below: June 30, 2016, PIND 130631 Type..."
  3. `publication:PMC8599073` · Discussion · "and was vastly more complex to compute than the EMPEROR-Reduced risk scores. Our powerful and parsimonious..."
  4. `fda:202293Orig1s020` · 17 PATIENT COUNSELING INFORMATION · "to your healthcare provider about what to do if you get symptoms of a yeast infection..."
  5. `publication:PMC9815819` · Discussion > Prevalence of and Outcomes According to Frailty · "The mean FI in DELIVER, calculated using the Rockwood cumulative deficits approach, was 0.248 (SD 0.092)...."

**dense** · 0.0041s
  1. `fda:202293Orig1s026` · 3 Benefit-Risk Assessment · "historical Heart Failure is a substantial global public health burden associated with significant health-care resource utilization,..."
  2. `fda:202293Orig1s026` · 3 Benefit-Risk Assessment · "patients. Empagliflozin (SGLT2i) was the first SGLT2 approved based on the results of the EMPEROR-Preserved Trial..."
  3. `fda:202293Orig1s026` · 14.4 Heart Failure · "patients were treated with ACEi, ARB or angiotensin receptorneprilysin inhibitor (ARNI, including sacubitril/valsartan 11%), 96% with..."
  4. `publication:PMC8938265` · Results > Follow-up · "A total of 530 patients were included in the efficacy analyses using the intention-to-treat principle. Five..."
  5. `publication:PMC9890225` · Results > Patient characteristics · "2577 | (82.6%) | 0.0001 ACE inhibitors/ARBs e | 320 | (70.3%) | 1852 | (76.7%)..."

**graph** · 0.0005s

**hybrid** · 0.0056s
  1. `registry:NCT04157751` · Brief summary · "This is a study in adults who are in hospital for acute heart failure. The purpose..."
  2. `registry:NCT03057951` · Brief summary · "This is a study in adults with chronic heart failure. People with chronic heart failure may..."
  3. `publication:PMC9800271` · Abstract · "With modern treatments for heart failure with reduced ejection fraction (EF), indicative of impaired cardiac systolic..."
  4. `publication:PMC9800271` · Main · "Heart failure with improved ejection fraction (HFimpEF), formerly referred to as heart failure (HF) with recovered..."
  5. `registry:NCT03036124` · Arms and interventions · "Arm: Dapagliflozin (EXPERIMENTAL): Patients will be randomized 1:1 to either dapagliflozin or placebo. Arm: Placebo (PLACEBO_COMPARATOR):..."

**router** · 0.005s
  1. `registry:NCT04157751` · Brief summary · "This is a study in adults who are in hospital for acute heart failure. The purpose..."
  2. `fda:202293Orig1s026` · 3 Benefit-Risk Assessment · "historical Heart Failure is a substantial global public health burden associated with significant health-care resource utilization,..."
  3. `registry:NCT03057951` · Brief summary · "This is a study in adults with chronic heart failure. People with chronic heart failure may..."
  4. `fda:202293Orig1s026` · 3 Benefit-Risk Assessment · "patients. Empagliflozin (SGLT2i) was the first SGLT2 approved based on the results of the EMPEROR-Preserved Trial..."
  5. `fda:202293Orig1s026` · 14.4 Heart Failure · "patients were treated with ACEi, ARB or angiotensin receptorneprilysin inhibitor (ARNI, including sacubitril/valsartan 11%), 96% with..."

**dense [bge-small-en-v1.5]**
  1. `registry:NCT03057951` · Brief summary · "This is a study in adults with chronic heart failure. People with chronic heart failure may..."
  2. `registry:NCT04157751` · Brief summary · "This is a study in adults who are in hospital for acute heart failure. The purpose..."
  3. `fda:202293Orig1s026` · 14.4 Heart Failure · "The efficacy and safety of FARXIGA 10 mg were assessed independently in two Phase 3 studies..."
  4. `publication:PMC9815819` · Body · "and death compared with patients with HF in the absence of frailty. 9 - 15 There..."
  5. `publication:PMC11472896` · DISCUSSION · "compared with the DETERMINE trials, and it is possible that this limited the ability of patients..."

**dense [pubmedbert-base-embeddings]**
  1. `fda:202293Orig1s026` · 17 PATIENT COUNSELING INFORMATION · "passes into your breast milk. You should not breastfeed if you take FARXIGA. Tell your healthcare..."
  2. `fda:202293Orig1s020` · 17 PATIENT COUNSELING INFORMATION · "pancreas. x drink alcohol very often or drink a lot of alcohol in the short term..."
  3. `fda:202293Orig1s026` · 17 PATIENT COUNSELING INFORMATION · "any of these symptoms, stop taking FARXIGA and contact your healthcare provider or go to the..."
  4. `fda:202293Orig1s026` · 17 PATIENT COUNSELING INFORMATION · "up (orthostatic hypotension). There have been reports of sudden kidney injury in people with Type 2..."
  5. `fda:202293Orig1s026` · 14.4 Heart Failure · "*Sections or subsections omitted from the full prescribing information are not listed. FULL PRESCRIBING INFORMATION..."

## [relational] which trials tested dapagliflozin

Router: **relational**, weights {'bm25': 0.2, 'dense': 0.3, 'graph': 0.5}; why: relation words: 'which trials'; drug/population without a named trial -> graph expansion
Graph paths: dapagliflozin -tested_in-> NCT03036124, dapagliflozin -tested_in-> NCT03619213, dapagliflozin -tested_in-> NCT03877224, dapagliflozin -tested_in-> NCT03877237, dapagliflozin -tested_in-> NCT04564742
Focus trials (per-trial BM25 lists): ['NCT03036124', 'NCT03619213', 'NCT03877224', 'NCT03877237', 'NCT04564742']
Coverage guarantee: one chunk per trial -> ['NCT03036124', 'NCT03619213', 'NCT03877224', 'NCT03877237', 'NCT04564742']

**bm25** · 0.0012s
  1. `fda:202293Orig1s020` · 5.5.1 Statistical Analysis Plan · "Plan to control type I error rate: One interim analysis was planned to be performed when..."
  2. `publication:PMC6774309` · Study design > Statistical considerations > Statistical meth · "The null hypotheses of no effect of empagliflozin vs. placebo for the primary and key secondary..."
  3. `publication:PMC9508991` · Methods · "The efficacy and safety of dapagliflozin 10 mg once daily, compared with placebo, added to standard..."
  4. `fda:202293Orig1s020` · 5.6 Results of Analyses of Clinical Trials/Studies · "CV death or HF hospitalization (HR 0.75 [95% CI 0.65, 0.85], p < 0.0001), and the..."
  5. `publication:PMC11472896` · RESULTS · "Of the 817 patients enrolled in the DETERMINE trials (313 in DETERMINE-Reduced and 504 in DETERMINE-Preserved),..."

**bm25_expanded** (expansion: farxiga, forxiga) · 0.0016s
  1. `fda:202293Orig1s020` · 5.5.1 Statistical Analysis Plan · "Plan to control type I error rate: One interim analysis was planned to be performed when..."
  2. `publication:PMC6774309` · Study design > Statistical considerations > Statistical meth · "The null hypotheses of no effect of empagliflozin vs. placebo for the primary and key secondary..."
  3. `publication:PMC9508991` · Methods · "The efficacy and safety of dapagliflozin 10 mg once daily, compared with placebo, added to standard..."
  4. `fda:202293Orig1s020` · 5.6 Results of Analyses of Clinical Trials/Studies · "CV death or HF hospitalization (HR 0.75 [95% CI 0.65, 0.85], p < 0.0001), and the..."
  5. `fda:202293Orig1s026` · 14.1 Glycemic Control in Patients with Type 2 Diabetes Melli · "24. A statistically significant (p <0.05) mean change from baseline in systolic blood pressure relative to..."

**dense** · 0.0085s
  1. `registry:NCT03877237` · Results: participant flow · "Overall Study / STARTED: Dapa 10mg: 156 | Placebo: 157 Overall Study / Treated: Dapa 10mg:..."
  2. `fda:202293Orig1s026` · 2.7.2 Summary of Clinical Pharmacology Studies and Associate · "the original dapagliflozin application...."
  3. `registry:NCT03877224` · Results: participant flow · "Overall Study / STARTED: Dapa 10 mg: 253 | Placebo: 251 Overall Study / Treated: Dapa..."
  4. `registry:NCT03619213` · Results: participant flow · "Overall Study / STARTED: Dapa 10 mg: 3131 | Placebo: 3132 Overall Study / COMPLETED: Dapa..."
  5. `fda:202293Orig1s026` · 5 All-cause mortality · "4744 410 and 20 Source: Reviewer 1 Includes all submitted clinical trials, even if not reviewed..."

**graph** · 0.008s
  1. `publication:PMC9800271` · Discussion · "not better, in HFimpEF patients with an achieved LVEF of 50% or higher (primary end point..."
  2. `fda:202293Orig1s026` · 14.4 Heart Failure · "Department, and requiring treatment for worsening heart failure (other than just an increase in oral diuretics)...."
  3. `fda:202293Orig1s026` · 14.4 Heart Failure · "of hospitalizations for heart failure (first and recurrent) events and CV death, with 567 and 742..."
  4. `fda:202293Orig1s026` · 1 Summary of Regulatory Action · "change in KCCQ-TSS from baseline at 8 months was 8.3 and 5.2 in the dapagliflozin group..."
  5. `fda:202293Orig1s026` · 7.3 Results of Analyses of Clinical Trials/Studies · "Endpoint The primary efficacy endpoint was the composite of time to CV death or HF event..."

**hybrid** · 0.0152s
  1. `fda:202293Orig1s026` · 5 All-cause mortality · "4744 410 and 20 Source: Reviewer 1 Includes all submitted clinical trials, even if not reviewed..."
  2. `publication:PMC11472896` · RESULTS · "Of the 817 patients enrolled in the DETERMINE trials (313 in DETERMINE-Reduced and 504 in DETERMINE-Preserved),..."
  3. `publication:PMC11472896` · METHODS · "The DETERMINE double-blind, placebo-controlled, multicenter trials assessed the efficacy of 16 weeks of treatment with dapagliflozin..."
  4. `publication:PMC11472896` · DISCUSSION · "compared with the DETERMINE trials, and it is possible that this limited the ability of patients..."
  5. `fda:202293Orig1s026` · 6.1 Clinical Trials Experience · "Because clinical trials are conducted under widely varying conditions, adverse reaction rates observed in the clinical..."

**router** · 0.0169s
  1. `registry:NCT03877237` · Results: participant flow · "Overall Study / STARTED: Dapa 10mg: 156 | Placebo: 157 Overall Study / Treated: Dapa 10mg:..."
  2. `registry:NCT03877224` · Arms and interventions · "Arm: Dapagliflozin (EXPERIMENTAL): Green, diamond shaped, film coated tablets 10 mg administered orally, once daily Arm:..."
  3. `registry:NCT03619213` · Arms and interventions · "Arm: Dapagliflozin (EXPERIMENTAL): Patients will be randomized 1:1 to either dapagliflozin or placebo. Arm: Placebo (PLACEBO_COMPARATOR):..."
  4. `fda:202293Orig1s020` · 5.5.1 Statistical Analysis Plan · "Plan to control type I error rate: One interim analysis was planned to be performed when..."
  5. `registry:NCT04564742` · Results: participant flow · "Overall Study / STARTED: Dapa 10 mg: 2019 | Placebo: 1998 Overall Study / COMPLETED: Dapa..."

**dense [bge-small-en-v1.5]**
  1. `registry:NCT04564742` · Results: participant flow · "Overall Study / STARTED: Dapa 10 mg: 2019 | Placebo: 1998 Overall Study / COMPLETED: Dapa..."
  2. `publication:PMC9800271` · Methods > Trial design and oversight · "DELIVER was an international, prospective, randomized, double-blind, placebo-controlled trial conducted at 353 sites across 20 countries..."
  3. `registry:NCT03877237` · Study overview · "Trial: (NCT03877237). DETERMINE-reduced - Dapagliflozin Effect on Exercise Capacity Using a 6-minute Walk Test in Patients..."
  4. `registry:NCT03877224` · Study overview · "Trial: (NCT03877224). DETERMINE-preserved - Dapagliflozin Effect on Exercise Capacity Using a 6-minute Walk Test in Patients..."
  5. `registry:NCT04564742` · Arms and interventions · "Arm: Dapagliflozin (EXPERIMENTAL): Patients will be randomized 1:1 to either dapagliflozin or placebo Arm: Placebo (PLACEBO_COMPARATOR):..."

**dense [pubmedbert-base-embeddings]**
  1. `registry:NCT03619213` · Arms and interventions · "Arm: Dapagliflozin (EXPERIMENTAL): Patients will be randomized 1:1 to either dapagliflozin or placebo. Arm: Placebo (PLACEBO_COMPARATOR):..."
  2. `fda:202293Orig1s020` · 7 To determine whether dapagliflozin compared with placebo h · "sub-group..."
  3. `fda:202293Orig1s020` · 6 To determine whether dapagliflozin compared with placebo r · "diagnosis of T2DM in patients without diabetes at baseline..."
  4. `fda:202293Orig1s020` · 5 To determine whether dapagliflozin compared with placebo a · "doubling of serum creatinine..."
  5. `registry:NCT04564742` · Arms and interventions · "Arm: Dapagliflozin (EXPERIMENTAL): Patients will be randomized 1:1 to either dapagliflozin or placebo Arm: Placebo (PLACEBO_COMPARATOR):..."

## [temporal] change in 6-minute walk distance at 12 weeks

Router: **temporal**, weights {'bm25': 0.4, 'dense': 0.4, 'graph': 0.2}; why: temporal: ['12 weeks']
Graph paths: NCT03448406 -reports_effect_on-> six_min_walk, NCT03448419 -reports_effect_on-> six_min_walk, NCT03877224 -reports_effect_on-> six_min_walk, NCT03877237 -reports_effect_on-> six_min_walk

**bm25** · 0.0009s
  1. `fda:202293Orig1s020` · 15 Efficacy Assessment Additional · "small, moderate, and large improvements in heart failure. The mean change in KCCQ scores was significantly..."
  2. `publication:PMC11472896` · Abstract > CONCLUSIONS: · "In this exploratory analysis of the DETERMINE trials, dapagliflozin had a beneficial effect on selected accelerometer-based..."
  3. `registry:NCT03877224` · Results: primary outcome: Change From Baseline in 6-minute W · "Outcome measure (primary): Change From Baseline in 6-minute Walk Distance (6MWD) at Week 16 (Larger Distances..."
  4. `registry:NCT03877237` · Results: primary outcome: Change From Baseline in 6-minute W · "Outcome measure (primary): Change From Baseline in 6-minute Walk Distance (6MWD) at Week 16 (Larger Distances..."
  5. `fda:202293Orig1s020` · 15 Efficacy Assessment Additional · "Moe GW, et al. Relationships between changes in patient reported health status and functional capacity in..."

**bm25_expanded** (expansion: six-minute, six, test, 6mwd, 6mwt, 6-min, min, walked) · 0.0013s
  1. `registry:NCT03877224` · Results: primary outcome: Change From Baseline in 6-minute W · "Outcome measure (primary): Change From Baseline in 6-minute Walk Distance (6MWD) at Week 16 (Larger Distances..."
  2. `registry:NCT03877237` · Results: primary outcome: Change From Baseline in 6-minute W · "Outcome measure (primary): Change From Baseline in 6-minute Walk Distance (6MWD) at Week 16 (Larger Distances..."
  3. `registry:NCT03448419` · Results: primary outcome: Change From Baseline to Week 12 in · "Outcome measure (primary): Change From Baseline to Week 12 in Exercise Capacity as Measured by the..."
  4. `registry:NCT03448419` · Results: secondary outcome: Change From Baseline to Week 6 i · "Outcome measure (secondary): Change From Baseline to Week 6 in Exercise Capacity as Measured by the..."
  5. `fda:202293Orig1s020` · 15 Efficacy Assessment Additional · "small, moderate, and large improvements in heart failure. The mean change in KCCQ scores was significantly..."

**dense** · 0.0044s
  1. `registry:NCT03448419` · Results: secondary outcome: Change From Baseline to Week 6 i · "Outcome measure (secondary): Change From Baseline to Week 6 in Exercise Capacity as Measured by the..."
  2. `registry:NCT03448406` · Planned outcomes · "Primary outcome: Change From Baseline to Week 12 in Exercise Capacity as Measured by the Distance..."
  3. `registry:NCT03448419` · Results: primary outcome: Change From Baseline to Week 12 in · "Outcome measure (primary): Change From Baseline to Week 12 in Exercise Capacity as Measured by the..."
  4. `registry:NCT03448406` · Results: secondary outcome: Change From Baseline to Week 6 i · "Outcome measure (secondary): Change From Baseline to Week 6 in Exercise Capacity as Measured by the..."
  5. `registry:NCT03448406` · Results: primary outcome: Change From Baseline to Week 12 in · "Outcome measure (primary): Change From Baseline to Week 12 in Exercise Capacity as Measured by the..."

**graph** · 0.0064s
  1. `registry:NCT03877224` · Study overview · "Trial: (NCT03877224). DETERMINE-preserved - Dapagliflozin Effect on Exercise Capacity Using a 6-minute Walk Test in Patients..."
  2. `registry:NCT03877237` · Study overview · "Trial: (NCT03877237). DETERMINE-reduced - Dapagliflozin Effect on Exercise Capacity Using a 6-minute Walk Test in Patients..."
  3. `publication:PMC11472896` · Abstract > METHODS: · "In a voluntary substudy of the DETERMINE trials (Dapagliflozin Effect on Exercise Capacity Using a 6-Minute..."
  4. `publication:PMC11472896` · Abstract > CONCLUSIONS: · "In this exploratory analysis of the DETERMINE trials, dapagliflozin had a beneficial effect on selected accelerometer-based..."
  5. `publication:PMC11472896` · Body · "Impairment of physical activity and functional limitations characterize the syndrome of heart failure (HF). 1 ,..."

**hybrid** · 0.0084s
  1. `registry:NCT03448419` · Results: secondary outcome: Change From Baseline to Week 6 i · "Outcome measure (secondary): Change From Baseline to Week 6 in Exercise Capacity as Measured by the..."
  2. `registry:NCT03448419` · Results: primary outcome: Change From Baseline to Week 12 in · "Outcome measure (primary): Change From Baseline to Week 12 in Exercise Capacity as Measured by the..."
  3. `publication:PMC11472896` · Abstract > CONCLUSIONS: · "In this exploratory analysis of the DETERMINE trials, dapagliflozin had a beneficial effect on selected accelerometer-based..."
  4. `registry:NCT03877224` · Results: primary outcome: Change From Baseline in 6-minute W · "Outcome measure (primary): Change From Baseline in 6-minute Walk Distance (6MWD) at Week 16 (Larger Distances..."
  5. `registry:NCT03877237` · Results: primary outcome: Change From Baseline in 6-minute W · "Outcome measure (primary): Change From Baseline in 6-minute Walk Distance (6MWD) at Week 16 (Larger Distances..."

**router** · 0.0117s
  1. `registry:NCT03448419` · Results: primary outcome: Change From Baseline to Week 12 in · "Outcome measure (primary): Change From Baseline to Week 12 in Exercise Capacity as Measured by the..."
  2. `registry:NCT03448406` · Results: primary outcome: Change From Baseline to Week 12 in · "Outcome measure (primary): Change From Baseline to Week 12 in Exercise Capacity as Measured by the..."
  3. `registry:NCT03448406` · Planned outcomes · "Primary outcome: Change From Baseline to Week 12 in Exercise Capacity as Measured by the Distance..."
  4. `publication:PMC6774309` · Study design > Statistical considerations > Statistical meth · "an analysis by diabetes status (diabetes vs. no diabetes). Change from baseline in 6MWT distance at..."
  5. `publication:PMC6774309` · Abstract > Methods · "EMPERIAL-Preserved and EMPERIAL-Reduced are randomised, placebo-controlled trials designed to investigate the effects of empagliflozin on exercise..."

**dense [bge-small-en-v1.5]**
  1. `registry:NCT03448406` · Planned outcomes · "Primary outcome: Change From Baseline to Week 12 in Exercise Capacity as Measured by the Distance..."
  2. `registry:NCT03448406` · Results: primary outcome: Change From Baseline to Week 12 in · "Outcome measure (primary): Change From Baseline to Week 12 in Exercise Capacity as Measured by the..."
  3. `registry:NCT03448406` · Results: secondary outcome: Change From Baseline to Week 6 i · "Outcome measure (secondary): Change From Baseline to Week 6 in Exercise Capacity as Measured by the..."
  4. `registry:NCT03448419` · Results: primary outcome: Change From Baseline to Week 12 in · "Outcome measure (primary): Change From Baseline to Week 12 in Exercise Capacity as Measured by the..."
  5. `registry:NCT03448419` · Results: secondary outcome: Change From Baseline to Week 6 i · "Outcome measure (secondary): Change From Baseline to Week 6 in Exercise Capacity as Measured by the..."

**dense [pubmedbert-base-embeddings]**
  1. `registry:NCT03877237` · Planned outcomes · "at week 16 was defined as the distance walked in 6 minutes at week 16 minus..."
  2. `publication:PMC11472896` · Abstract > CONCLUSIONS: · "In this exploratory analysis of the DETERMINE trials, dapagliflozin had a beneficial effect on selected accelerometer-based..."
  3. `publication:PMC11472896` · Abstract > METHODS: · "In a voluntary substudy of the DETERMINE trials (Dapagliflozin Effect on Exercise Capacity Using a 6-Minute..."
  4. `registry:NCT03877237` · Results: primary outcome: Change From Baseline in 6-minute W · "Outcome measure (primary): Change From Baseline in 6-minute Walk Distance (6MWD) at Week 16 (Larger Distances..."
  5. `publication:PMC11472896` · METHODS > Accelerometer Outcomes · "Accelerometer outcomes included in this analysis were the total number of steps (excluding those while walking..."

## [multi_hop] compare DAPA-HF and DELIVER on cardiovascular death

Router: **multi_hop**, weights {'bm25': 0.35, 'dense': 0.35, 'graph': 0.3}; why: trial(s) named: ['NCT03036124', 'NCT03619213']; comparison words: 'compare'
Focus trials (per-trial BM25 lists): ['NCT03036124', 'NCT03619213']
Coverage guarantee: one chunk per trial -> ['NCT03036124', 'NCT03619213']

**bm25** · 0.003s
  1. `fda:202293Orig1s020` · 1 To compare the effect of dapagliflozin versus placebo on C · "for HF 2. To compare the effect of dapagliflozin versus placebo on total number of recurrent..."
  2. `fda:202293Orig1s020` · 1 To compare the effect of dapagliflozin versus placebo on a · "reflecting worsening of HF..."
  3. `fda:202293Orig1s020` · 11 To determine whether dapagliflozin compared with placebo  · "stroke (ischemic, hemorrhagic, or undetermined) 12. To compare the effect of dapagliflozin versus placebo on health..."
  4. `fda:202293Orig1s020` · 3 To compare the effect of treatment with dapagliflozin vers · "total symptom score for HF symptoms and physical limitations.6..."
  5. `fda:202293Orig1s026` · 14.4 Heart Failure · "Department, and requiring treatment for worsening heart failure (other than just an increase in oral diuretics)...."

**bm25_expanded** (expansion: d1699c00001, d169ce00001, causes, cv) · 0.0034s
  1. `fda:202293Orig1s020` · 1 To compare the effect of dapagliflozin versus placebo on C · "for HF 2. To compare the effect of dapagliflozin versus placebo on total number of recurrent..."
  2. `fda:202293Orig1s026` · 7.3 Results of Analyses of Clinical Trials/Studies · "ratio was 1.11 (95% CI: 1.03, 1.21; p-value from the ranked ANCOVA test = 0.009; Source,..."
  3. `fda:202293Orig1s026` · 14.4 Heart Failure · "Department, and requiring treatment for worsening heart failure (other than just an increase in oral diuretics)...."
  4. `fda:202293Orig1s026` · 7.3 Results of Analyses of Clinical Trials/Studies · "8 (<1%) Death Due to Cardiovascular Procedures 1 (<1%) 1 (<1%) Death Due to Cardiovascular Hemorrhage..."
  5. `publication:PMC9508991` · Results > Cardiovascular Outcomes According to Iron Status a · "The cumulative incidence of the primary and secondary morbidity/mortality end points are shown in Figure 1..."

**dense** · 0.0077s
  1. `fda:202293Orig1s020` · 5.6 Results of Analyses of Clinical Trials/Studies · "lower than in patients with NYHA class II (Figure 4). This is discussed in greater detail..."
  2. `registry:NCT03036124` · Results: primary outcome: Subjects Included in the Composite · "Outcome measure (primary): Subjects Included in the Composite Endpoint of CV Death, Hospitalization Due to Heart..."
  3. `fda:202293Orig1s020` · 6.6.2 Deaths · "As discussed under efficacy, all-cause mortality was lower in the dapagliflozin as compared to the placebo..."
  4. `fda:202293Orig1s026` · 14.4 Heart Failure · "Department, and requiring treatment for worsening heart failure (other than just an increase in oral diuretics)...."
  5. `publication:PMC9800271` · Results > Outcomes by HFimpEF status · "The trial ended on reaching the prespecified number of events (at least 1,117). The rates of..."

**graph** · 0.0045s
  1. `publication:PMC9800271` · Discussion · "not better, in HFimpEF patients with an achieved LVEF of 50% or higher (primary end point..."
  2. `fda:202293Orig1s026` · 14.4 Heart Failure · "Department, and requiring treatment for worsening heart failure (other than just an increase in oral diuretics)...."
  3. `fda:202293Orig1s026` · 7.3 Results of Analyses of Clinical Trials/Studies · "Endpoint The primary efficacy endpoint was the composite of time to CV death or HF event..."
  4. `fda:202293Orig1s026` · 7.3 Results of Analyses of Clinical Trials/Studies · "for HF was nominally significantly lower on the dapagliflozin arm compared to placebo arm. The incidence..."
  5. `fda:202293Orig1s026` · 7.3 Results of Analyses of Clinical Trials/Studies · "ratio was 1.11 (95% CI: 1.03, 1.21; p-value from the ranked ANCOVA test = 0.009; Source,..."

**hybrid** · 0.015s
  1. `fda:202293Orig1s026` · 14.4 Heart Failure · "Department, and requiring treatment for worsening heart failure (other than just an increase in oral diuretics)...."
  2. `fda:202293Orig1s020` · 1 To compare the effect of dapagliflozin versus placebo on C · "for HF 2. To compare the effect of dapagliflozin versus placebo on total number of recurrent..."
  3. `fda:202293Orig1s026` · 14.4 Heart Failure · "(5.0) (6.5) 0.77 (0.67, 0.89) Urgent Heart Failure Visit (0.3) (0.7) 0.43 (0.20, 0.90) (0.9) (1.1)..."
  4. `fda:202293Orig1s020` · 5.6 Results of Analyses of Clinical Trials/Studies · "lower than in patients with NYHA class II (Figure 4). This is discussed in greater detail..."
  5. `fda:202293Orig1s026` · 3 Benefit-Risk Assessment · "HF event (i.e., hospitalization for worsening HF or an urgent HF visit leading to an unplanned..."

**router** · 0.022s
  1. `registry:NCT03619213` · Results: secondary outcome: Subjects Included in the Endpoin · "Outcome measure (secondary): Subjects Included in the Endpoint of Cardiovascular Death Time frame: Up to 42.1..."
  2. `fda:202293Orig1s020` · 5.6 Results of Analyses of Clinical Trials/Studies · "lower than in patients with NYHA class II (Figure 4). This is discussed in greater detail..."
  3. `fda:202293Orig1s026` · 14.4 Heart Failure · "Department, and requiring treatment for worsening heart failure (other than just an increase in oral diuretics)...."
  4. `registry:NCT03036124` · Results: primary outcome: Subjects Included in the Composite · "Outcome measure (primary): Subjects Included in the Composite Endpoint of CV Death, Hospitalization Due to Heart..."
  5. `registry:NCT03036124` · Results: secondary outcome: Subjects Included in the Composi · "Outcome measure (secondary): Subjects Included in the Composite Endpoint of CV Death or Hospitalization Due to..."

**dense [bge-small-en-v1.5]**
  1. `fda:202293Orig1s026` · 1 Summary of Regulatory Action · "kidney disease at risk of progression (based on the DAPA-CKD trial)  To reduce the risk..."
  2. `fda:202293Orig1s026` · 7.2.1 Trial Design · "To support the proposed indication, the Applicant conducted a single phase 3 Trial (D169CC00001) titled “Dapagliflozin..."
  3. `publication:PMC9800271` · Discussion · "not better, in HFimpEF patients with an achieved LVEF of 50% or higher (primary end point..."
  4. `publication:PMC9800271` · Methods > Outcomes · "The primary outcome of the DELIVER trial was the composite of cardiovascular death or worsening HF..."
  5. `fda:202293Orig1s026` · 7 Evidence of Benefit (Assessment of Efficacy) · "In support of the proposed indication, the Applicant conducted a single phase 3 pivotal Trial (DELIVER)...."

**dense [pubmedbert-base-embeddings]**
  1. `fda:202293Orig1s026` · 14.4 Heart Failure · "Department, and requiring treatment for worsening heart failure (other than just an increase in oral diuretics)...."
  2. `fda:202293Orig1s026` · 14.4 Heart Failure · "(5.0) (6.5) 0.77 (0.67, 0.89) Urgent Heart Failure Visit (0.3) (0.7) 0.43 (0.20, 0.90) (0.9) (1.1)..."
  3. `fda:202293Orig1s020` · 1 To compare the effect of dapagliflozin versus placebo on C · "for HF 2. To compare the effect of dapagliflozin versus placebo on total number of recurrent..."
  4. `fda:202293Orig1s026` · 14.4 Heart Failure · "of hospitalizations for heart failure (first and recurrent) events and CV death, with 567 and 742..."
  5. `publication:PMC9800271` · Discussion · "not better, in HFimpEF patients with an achieved LVEF of 50% or higher (primary end point..."

