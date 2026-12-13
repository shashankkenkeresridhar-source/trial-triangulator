# explain_rank: EMPEROR-Preserved primary outcome hazard ratio

Router: **exact**; weights {'bm25': 0.7, 'dense': 0.2, 'graph': 0.1, 'trial:NCT03057951': 0.5, 'frames': 0.5}
Focus trials: ['NCT03057951']; frame list size: 11; coverage: None

## Target chunks: registry:NCT03057951 / heading contains 'primary outcome' (1 found)

### chunk 32 · Results: primary outcome: Time to First Event of Adjudicated Cardiovascular (CV) Death or 
- searchable: True; final router rank: 2 of 103
- rank per list: bm25 8, dense 48, graph 1, trial:NCT03057951 7, frames 1
- BM25 terms: emperor-preserved(tf 1, +2.37), emperor(tf 1, +1.71), preserved(tf 2, +2.19), primary(tf 2, +1.87), outcome(tf 2, +2.05), hazard(tf 1, +2.16), ratio(tf 1, +1.74)
- frames on this chunk: [('NCT03057951', 'cv_death_or_hhf', 'primary', 'hazard_ratio', 0.79, 0.69, 0.9)]
- text: "Outcome measure (primary): Time to First Event of Adjudicated Cardiovascular (CV) Death or Adjudicated Hospitalisation for Heart Failure (HHF) Time frame: From randomization until completion of the planned treatment phase, up to 1403 days. Analysis population: Randomised Set (RS), including all randomised patients. Measure: NUMBER (Patients with event/100 pt-yrs at risk) Description: Failure with preserved Ejection Fraction (HFpEF). The incidence..."
- contains an effect estimate: Hazard Ratio (HR) 0.79

## Router top 5
1. chunk 292 `publication:PMC8763045` · Results > Effect of Baseline HRQoL on Benefit With Empagliflozin · frames 2 · estimate: hazard ratio, 0.83 · ranks {'bm25': 2, 'dense': 26, 'graph': 11, 'trial:NCT03057951': 2, 'frames': 11}
2. chunk 32 `registry:NCT03057951` · Results: primary outcome: Time to First Event of Adjudicated Cardiovas · frames 1 · estimate: Hazard Ratio (HR) 0.79 · ranks {'bm25': 8, 'dense': 48, 'graph': 1, 'trial:NCT03057951': 7, 'frames': 1}
3. chunk 33 `registry:NCT03057951` · Results: secondary outcome: Occurrence of Adjudicated Hospitalisation  · frames 1 · estimate: Hazard Ratio (HR) 0.73 · ranks {'bm25': 9, 'graph': 2, 'trial:NCT03057951': 8, 'frames': 2}
4. chunk 37 `registry:NCT03057951` · Results: secondary outcome: Time to Adjudicated Cardiovascular (CV) De · frames 1 · estimate: Hazard Ratio (HR) 0.91 · ranks {'bm25': 27, 'dense': 22, 'graph': 6, 'trial:NCT03057951': 21, 'frames': 6}
5. chunk 38 `registry:NCT03057951` · Results: secondary outcome: Time to All-cause Mortality · frames 1 · estimate: Hazard Ratio (HR) 1.00 · ranks {'bm25': 28, 'dense': 16, 'graph': 7, 'trial:NCT03057951': 22, 'frames': 7}
