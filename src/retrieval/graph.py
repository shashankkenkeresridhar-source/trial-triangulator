"""Entity / relation (graph) retrieval (brief 4B: relationship-oriented queries).

The knowledge graph is the `relations` table (built in P2): nodes are trials (NCT ids), drugs, outcomes,
populations, documents; edges are tested_in, compared_with, enrolled, has_primary_outcome, reports_effect_on,
reported_in, reviewed_in, ...

For a query:
  1. Find the query's entities with the same dictionary tagger used at ingestion (so "Jardiance", "empagliflozin"
     and "EMPEROR-Reduced" become canonical ids).
  2. Expand over the graph, one hop:
       drug       -> trials it was tested_in            ("which trials tested empagliflozin")
       population -> trials that enrolled it            ("trials in preserved ejection fraction")
       outcome    -> trials that report_effect_on it
     A query naming several of these keeps the INTERSECTION when it is non-empty
     ("empagliflozin trials in HFpEF" -> EMPEROR-Preserved, EMPERIAL-Preserved).
  3. Score chunks by how many of the target entities they mention (weighted by type), with a bonus for
     chunks that carry an Evidence Frame for a target trial + outcome. A chunk also counts as mentioning a
     trial when its document is about that trial (`members`, P3d): registry results chunks never repeat the
     trial's name, so text mentions alone missed exactly the chunks that hold the numbers.
Each result carries its graph path, e.g. "empagliflozin -tested_in-> NCT03057951", shown in the UI.
"""
from __future__ import annotations

import sqlite3
from collections import defaultdict

from src.ingest.entities import DictionaryTagger, canonical_outcome

TYPE_WEIGHT = {"TRIAL": 3.0, "OUTCOME": 2.0, "POPULATION": 1.0, "DRUG": 1.0, "ANALYSIS_SET": 0.5}
FRAME_BONUS = 2.0


class GraphRetriever:
    def __init__(self, conn: sqlite3.Connection, tagger: DictionaryTagger):
        self.conn, self.tagger = conn, tagger

    def _trials_for(self, pred: str, obj: str, subject_is_trial: bool) -> set[str]:
        if subject_is_trial:
            rows = self.conn.execute("SELECT DISTINCT subj FROM relations WHERE pred=? AND obj=?", (pred, obj))
        else:
            rows = self.conn.execute("SELECT DISTINCT obj FROM relations WHERE pred=? AND subj=?", (pred, obj))
        return {r[0] for r in rows if r[0].startswith("NCT")}

    def analyse(self, query: str) -> dict:
        ents = self.tagger.tag(query)
        by_label = defaultdict(set)
        for e in ents:
            by_label[e.label].add(e.canonical)
        outcome, _ = canonical_outcome(query, self.tagger)
        if outcome:
            by_label["OUTCOME"] = {outcome}
        paths, candidate_sets = [], []
        for drug in by_label["DRUG"] - {"placebo"}:
            t = self._trials_for("tested_in", drug, subject_is_trial=False)
            if t:
                candidate_sets.append(t)
                paths += [f"{drug} -tested_in-> {x}" for x in sorted(t)]
        for pop in by_label["POPULATION"]:
            t = self._trials_for("enrolled", pop, subject_is_trial=True)
            if t:
                candidate_sets.append(t)
                paths += [f"{x} -enrolled-> {pop}" for x in sorted(t)]
        ql = query.lower()                    # P7d: "which trials were sponsored by AstraZeneca" (relation existed, no path)
        for (sp,) in self.conn.execute("SELECT DISTINCT obj FROM relations WHERE pred='sponsored_by'").fetchall():
            if sp and sp.lower() in ql:
                t = {r[0] for r in self.conn.execute("SELECT DISTINCT subj FROM relations WHERE pred='sponsored_by' AND obj=?", (sp,))}
                candidate_sets.append(t)
                paths += [f"{x} -sponsored_by-> {sp}" for x in sorted(t)]
        if not by_label["TRIAL"] and by_label["OUTCOME"]:
            for out in by_label["OUTCOME"]:
                t = self._trials_for("reports_effect_on", out, subject_is_trial=True)
                if t:
                    candidate_sets.append(t)
                    paths += [f"{x} -reports_effect_on-> {out}" for x in sorted(t)]
        expanded: set[str] = set()
        if candidate_sets:
            inter = set.intersection(*candidate_sets)
            expanded = inter if inter else set.union(*candidate_sets)
        targets = dict(by_label)
        targets["TRIAL"] = set(by_label["TRIAL"]) | expanded
        return {"entities": {k: sorted(v) for k, v in by_label.items() if v}, "target_trials": sorted(targets["TRIAL"]),
                "targets": targets, "paths": paths[:20]}

    def search(self, query: str, k: int = 10, allowed: set[int] | None = None,
               members=None) -> tuple[list[tuple[int, float]], dict]:
        info = self.analyse(query)
        targets = info["targets"]
        if not any(targets.values()):
            return [], info
        scores: dict[int, float] = defaultdict(float)
        for label, values in targets.items():
            if label not in TYPE_WEIGHT or not values:
                continue
            if label == "TRIAL":             # per trial: mentioned in the text OR document about it (counted once)
                for t in values:
                    hit = {r[0] for r in self.conn.execute(
                        "SELECT DISTINCT chunk_id FROM entities WHERE label='TRIAL' AND canonical=?", (t,))}
                    if members is not None:
                        hit |= members(t)
                    for cid in hit:
                        scores[cid] += TYPE_WEIGHT["TRIAL"]
                continue
            q = f"SELECT chunk_id, COUNT(DISTINCT canonical) FROM entities WHERE label=? AND canonical IN ({','.join('?' * len(values))}) GROUP BY chunk_id"
            for cid, n in self.conn.execute(q, (label, *values)):
                scores[cid] += TYPE_WEIGHT[label] * n
        trials, outcomes = targets.get("TRIAL", set()), targets.get("OUTCOME", set())
        if trials:
            q = f"SELECT DISTINCT chunk_id FROM frames WHERE chunk_id IS NOT NULL AND trial_id IN ({','.join('?' * len(trials))})"
            params: list = list(trials)
            if outcomes:
                q += f" AND outcome_canonical IN ({','.join('?' * len(outcomes))})"
                params += list(outcomes)
            for (cid,) in self.conn.execute(q, params):
                if cid in scores:
                    scores[cid] += FRAME_BONUS
        ranked = [(c, s) for c, s in scores.items() if allowed is None or c in allowed]
        ranked.sort(key=lambda x: -x[1])
        return ranked[:k], info
