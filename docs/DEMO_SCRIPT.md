# Demo script (5–10 minutes)

**Before the exam (once):** `python -m scripts.warmup` on the demo machine, which should print READY. Start the app
with `python -m streamlit run app/streamlit_app.py` (inside `.venv`, after `conda deactivate`) and leave it open. Sidebar: generator `template` (the default on the Mac: Qwen can't be loaded there, see report §8), dense ON, NLI ON, k = 5.

## 0. One sentence (20 s)
"TrialTriangulator investigates clinical-trial questions across three kinds of source (registry, publications, FDA
review) and tells a genuine contradiction apart from a difference in scope, time, terminology or measure. Every
generated sentence is verified against its source before it is shown."

## 1. Exact question + answer verification (1.5 min), Investigate tab
Query: **`EMPEROR-Preserved primary outcome hazard ratio`**
- Show the **Answer** block: "answer", with the template-first generator. Open **Verification**: each sentence with its checks (citation, numbers, trial). Open **Sources given to the generator**: the original registry text.
- Point at **Intent** (DistilBERT) and **Router decision**.
- Say: "The numbers come from the extracted Evidence Frames. The verifier re-checks them against the original text, not against our own extraction."

## 2. The core idea: an apparent contradiction that isn't one (2 min)
Query: **`the DELIVER hazard ratio one`**
- **Supported facts:** the primary result 0.82 (0.73–0.92), full analysis set, registry.
- **Explained differences:**
  - 0.83 is "scope: subpopulation" (LVEF < 60 %);
  - 0.74 / 0.62 / 0.68 are "subgroup: participants with HFimpEF".
- Say: "Rule order: entity → measure/terminology → scope → reporting period → reporting → consistent, and only then genuine contradiction. That order is why 0.82 vs 0.83 is not called a contradiction."
- Optional, terminology: `DAPA-HF reports 0.74 and 0.75 for its composite endpoints. Contradiction?` The answer says that 0.74 and 0.75 are different endpoints.

## 3. Multi-step + missing information (1.5 min)
Query: **`compare DAPA-HF and DELIVER on cardiovascular death`**
- Expand **Plan**: decomposed into 2 retrieval steps, with coverage single vs decomposed.
- Answer is **partial**: DELIVER 0.88 (0.74–1.05) is supported; for DAPA-HF, "no extracted result on cv_death" appears under Missing information.
- Inference: "the interval includes 1 → no statistically significant difference".

## 4. Abstention (45 s)
Optional: `How many participants were randomised in NCT03036124?` The system abstains instead of listing hazard ratios: counts are not Evidence Frames (answer-type check, decided on this dev query).

Query: **`What was the effect of empagliflozin on stroke in EMPEROR-Preserved?`**
- The system abstains. Missing information shows no stroke result, plus the known gap: the FDA review body has no usable text layer.

## 5. Compare retrievers (1 min), Compare tab
Query: **`which trials tested dapagliflozin`**
- Show BM25 vs dense vs graph vs router side by side, with latency and overlap. The graph finds the 5 trials directly.
- Numbers to quote (test, §6.1): router MRR 0.51 vs BM25 0.33 and fixed hybrid 0.32; without the Evidence-Frame list, MRR falls to 0.38.

## 6. Upload (1 min), Upload tab
- Upload a small PDF/TXT/HTML (e.g. a saved abstract). Show the chunks and entities, then ask a question about it.
- Say: "incremental: only the new chunks are added to BM25 and FAISS, no rebuild."

## 7. Results and honesty (1.5 min), Corpus & evaluation tab / report §6–§7
- Template vs Qwen 0.5B / 1.5B / 3B: value accuracy 0.61 / 0.17 / 0.20 / 0.51 on test; final template → 1.5B 0.634. 24–82 % of the raw LLM sentences are unsupported, and the verifier removes them.
- Verifier: the three rules catch 100 % of number, trial, citation and invented-result errors with 4/55 false alarms. NLI is advisory because, as a gate, it rejected 22 correct sentences (decided on dev).
- Main failure: the verifier checks *support*, not *relevance*. T51/T52 (FDA review not in the corpus; sotagliflozin) get cited but irrelevant answers instead of abstaining. Not fixed after seeing test.

**If something breaks:** the generator is already `template` (no model needed); switch dense OFF; the evidence sections still work. **Don't select an `hf:` generator on the Mac:** a question without a cached answer falls back to the template anyway.

**If asked about the LLM:** "On the server the final generator is template-first with Qwen 1.5B for open questions (chosen on dev). On this laptop, loading Qwen crashes the process, so the demo uses the template, which is more accurate on test than any model alone (0.61 vs 0.51 for 3B; template → 1.5B reaches 0.634). The LLM numbers in the report come from the GPU server."
