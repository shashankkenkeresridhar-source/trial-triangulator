"""Training data for the query-intent classifier (brief 4C: the fine-tuned transformer component).

The intent decides how a question is answered: which retrievers get weight (router), and whether the system should
decompose (multi_hop) or expect to abstain (unanswerable). Labels (configs/default.yaml nlu.intent.labels):
  exact        a specific number/fact about a named trial, id or outcome
  semantic     paraphrased or lay-language question; meaning over keywords
  temporal     a time point (week 12, 8 months) or a calendar constraint (posted before 2021)
  relational   which trials / sponsors / drugs are linked to something (graph questions)
  multi_hop    needs several pieces of evidence combined: compare, sum, check one source against another
  unanswerable outside the corpus: other drugs, trials, diseases, or questions no document can answer

How the data is made: question TEMPLATES per intent (written for this project, independently of the evaluation set),
filled with slots from configs/domain_terms.yaml (trial names, NCT ids, drugs, outcomes, populations) and a list of
out-of-corpus entities. Each example keeps its template id, so validation can hold out whole templates: a model
that only memorised a template cannot score on held-out ones.
Leakage control (scripts/train_intent.py): any generated question too similar to an evaluation query (test or dev)
is removed before training (embedding cosine > nlu.intent.eval_overlap_max_cosine, plus a TF-IDF check).
"""
from __future__ import annotations

import random
import re

from src.ingest.entities import load_terms

OUT_DRUGS = ["sotagliflozin", "canagliflozin", "ertugliflozin", "sacubitril/valsartan", "vericiguat", "finerenone",
             "semaglutide", "tirzepatide", "spironolactone", "omecamtiv mecarbil"]
OUT_TRIALS = ["SOLOIST-WHF", "SCORED", "CREDENCE", "VERTIS CV", "PARADIGM-HF", "PARAGON-HF", "VICTORIA", "FINEARTS-HF",
              "STEP-HFpEF", "SUMMIT", "GALACTIC-HF", "DAPA-CKD", "EMPA-KIDNEY"]
OUT_TOPICS = ["the price of a monthly pack", "the patent expiry date", "the manufacturer's share price",
              "how to buy it online", "the best diet for heart failure", "the weather in Heidelberg",
              "the recommended dose for children", "its effect in pregnant women", "insurance coverage in Germany",
              "the side effects in dogs"]
TIMEPOINTS = ["week 6", "week 12", "week 16", "day 30", "day 90", "8 months", "12 weeks", "16 weeks", "90 days",
              "6 weeks", "month 8", "15 days"]
YEARS = ["2018", "2019", "2020", "2021", "2022", "2023"]
STATS = ["hazard ratio", "HR", "win ratio", "rate ratio", "median difference", "confidence interval", "p-value",
         "effect estimate", "relative risk"]
SPONSORS = ["Boehringer Ingelheim", "AstraZeneca", "Eli Lilly"]
ENDPOINT_KINDS = ["a win ratio", "a hierarchical composite", "a time-to-first-event analysis", "the 6-minute walk test",
                  "KCCQ", "NT-proBNP", "a recurrent-events analysis"]

TEMPLATES: dict[str, list[str]] = {
    "exact": [
        "What was the {stat} for {outcome} in {trial}?",
        "{trial} {outcome} {stat}",
        "Report the {stat} for the primary endpoint of {nct}.",
        "How many patients were randomised in {nct}?",
        "{nct}: number of participants enrolled",
        "Give the exact {stat} and 95% CI for {outcome} in {trial}.",
        "In study {sponsor_id}, what was the result for {outcome}?",
        "What dose of {drug} was used in {trial}?",
        "Which analysis set did {trial} use for its primary analysis?",
        "p-value of the {outcome} comparison in {trial}",
        "What is the registered primary outcome of {nct}?",
        "{trial}: {stat} for {outcome}, please",
        "Number of {outcome} events in the {drug} arm of {trial}",
        "What was the upper bound of the confidence interval for {outcome} in {trial}?",
    ],
    "semantic": [
        "Does {drug} help people whose heart {lay_condition}?",
        "Is {drug} less useful for {lay_group}?",
        "Did patients on {drug} feel better day to day?",
        "Can {drug} keep people with weak hearts out of hospital?",
        "Do frail older people still benefit from {drug}?",
        "Does it matter how bad someone's kidneys are for whether {drug} works?",
        "Would {drug} make it easier for someone with heart failure to walk around?",
        "Is the benefit of {drug} the same for men and women?",
        "Are people with diabetes helped more by {drug} than those without?",
        "Does taking {drug} make breathlessness and tiredness better?",
        "Is starting {drug} in hospital safe for people admitted with heart failure?",
        "Does blood pressure influence how well {drug} works?",
        "Do the heart failure drugs in these studies cause dangerous side effects?",
        "Does {drug} protect the kidneys of people with heart failure?",
    ],
    "temporal": [
        "What was the change in {outcome} at {timepoint} in {trial}?",
        "{outcome} at {timepoint}",
        "Which trials started in {year}?",
        "Which trials posted results before {year}?",
        "When did {trial} reach its primary completion date?",
        "Which trial finished last?",
        "Results at {timepoint} for {drug}",
        "How did {outcome} change between baseline and {timepoint} in {trial}?",
        "Which studies completed primary data collection in {year}?",
        "When were the results of {nct} first posted?",
        "What happened to {outcome} after {timepoint} of treatment with {drug}?",
        "Which trials had results available by the end of {year}?",
        "What was the start date of {trial}?",
        "Early effect: {outcome} at {timepoint}",
    ],
    "relational": [
        "Which trials tested {drug}?",
        "Which trials were sponsored by {sponsor}?",
        "Which studies enrolled patients with {population}?",
        "Which trials used {endpoint_kind} as the primary endpoint?",
        "List the trials that measured {outcome}.",
        "Which drug was tested in {trial}?",
        "Who sponsored {trial}?",
        "Which trials enrolled {population} patients and tested {drug}?",
        "What population did {trial} enrol?",
        "Which publications report on {trial}?",
        "Which trials have an FDA review in the corpus?",
        "Name the trials that compared {drug} with placebo.",
        "Which trials share a sponsor with {trial}?",
        "Which outcomes did {trial} register as secondary?",
    ],
    "multi_hop": [
        "Compare {outcome} between {trial} and {trial2}.",
        "Did {drug} reduce {outcome} in both {trial} and {trial2}?",
        "How many patients were enrolled across {trial} and {trial2} combined?",
        "Do the registry and the publication agree on the {outcome} result of {trial}?",
        "Is the {stat} for {outcome} in {trial} consistent with the FDA review?",
        "Which of {trial} and {trial2} showed a larger effect on {outcome}?",
        "Compare the primary results of the {drug} trials.",
        "{trial} vs {trial2}: {outcome}",
        "Across all {drug} trials, was {outcome} improved?",
        "Is the subgroup result for {population} in {trial} different from the overall result?",
        "Why does {trial} report two different estimates for {outcome}?",
        "Which trial enrolled more patients, {trial} or {trial2}?",
        "Do the registry and FDA numbers for {trial} contradict each other?",
        "Summarise the evidence on {outcome} from registries, papers and FDA reviews.",
    ],
    "unanswerable": [
        "What was the effect of {out_drug} on {outcome}?",
        "What did {out_trial} show for {outcome}?",
        "How many patients were enrolled in {out_trial}?",
        "What is {out_topic} for {drug}?",
        "Tell me {out_topic}.",
        "Compare {drug} with {out_drug} in {out_trial}.",
        "What did the FDA conclude about {out_drug}?",
        "Which hospital enrolled the most patients in {trial}?",
        "What will the next SGLT2 trial in 2030 find?",
        "What is the name of the principal investigator's dog in {trial}?",
        "Did {out_drug} reduce hospitalisations in {population}?",
        "{out_trial} primary endpoint hazard ratio",
        "Is {out_drug} better than {drug} for {population}?",
        "What does {out_topic} look like for {out_drug}?",
    ],
}
LAY_CONDITIONS = ["still pumps normally", "doesn't pump strongly", "pumps weakly", "got stiff", "is enlarged"]
LAY_GROUPS = ["older patients", "people with weak kidneys", "very sick patients", "women", "people without diabetes",
              "frail patients"]


def _slots(rng: random.Random, terms: dict) -> dict[str, str]:
    trials = terms["trials"]
    ncts = list(trials)
    t1, t2 = rng.sample(ncts, 2)
    name = lambda n: rng.choice([s for s in trials[n] if not re.fullmatch(r"[A-Z]\d{3,}.*|\d+\.\d+", s)] or [n])
    sponsor_ids = [s for n in ncts for s in trials[n] if re.fullmatch(r"D\d{3,}\w+|\d{4}\.\d+", s)]
    drug = rng.choice(["empagliflozin", "dapagliflozin", "Jardiance", "Farxiga", "the SGLT2 inhibitor"])
    outcome = rng.choice([s for syns in terms["outcomes"].values() for s in syns])
    population = rng.choice([s for syns in terms["populations"].values() for s in syns])
    return {"trial": name(t1), "trial2": name(t2), "nct": t1, "sponsor_id": rng.choice(sponsor_ids or ["D169CE00001"]),
            "drug": drug, "outcome": outcome, "population": population, "stat": rng.choice(STATS),
            "timepoint": rng.choice(TIMEPOINTS), "year": rng.choice(YEARS), "sponsor": rng.choice(SPONSORS),
            "endpoint_kind": rng.choice(ENDPOINT_KINDS), "out_drug": rng.choice(OUT_DRUGS),
            "out_trial": rng.choice(OUT_TRIALS), "out_topic": rng.choice(OUT_TOPICS),
            "lay_condition": rng.choice(LAY_CONDITIONS), "lay_group": rng.choice(LAY_GROUPS)}


def generate(per_template: int = 5, seed: int = 42) -> list[dict]:
    """[{text, label, template}] with `per_template` fillings per template (duplicates removed)."""
    rng = random.Random(seed)
    terms = load_terms()
    out, seen = [], set()
    for label, templates in TEMPLATES.items():
        for ti, tpl in enumerate(templates):
            made, tries = 0, 0
            while made < per_template and tries < per_template * 20:
                tries += 1
                text = tpl.format(**_slots(rng, terms))
                text = text[0].upper() + text[1:]
                if text.lower() in seen:
                    continue
                seen.add(text.lower())
                out.append({"text": text, "label": label, "template": f"{label}:{ti}"})
                made += 1
    return out
