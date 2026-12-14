"""TrialTriangulator: Streamlit UI (P4).

    streamlit run app/streamlit_app.py
    (Data Lab: see README, "Run the app": the server port is reached through the Jupyter proxy)

Tabs: Investigate · Compare retrievers · Evidence inspector · Upload · Triangulation (preview) · Corpus & evaluation.
All logic is in src/app/backend.py; this file only draws.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.app import backend as B  # noqa: E402
from src.retrieval.dense import model_slug  # noqa: E402
from src.retrieval.engine import RetrievalEngine  # noqa: E402
from src.utils.config import load_config, resolve_path  # noqa: E402

st.set_page_config(page_title="TrialTriangulator", layout="wide")


@st.cache_resource(show_spinner="Loading indexes and models…")
def get_engine(load_dense: bool) -> RetrievalEngine:
    return RetrievalEngine(load_config(), load_dense=load_dense)


@st.cache_resource(show_spinner="Loading the ingestion pipeline…")
def get_ingestor():
    from src.ingest.pipeline import Ingestor
    return Ingestor(load_config())


def dev_examples() -> list[str]:
    p = ROOT / "eval" / "dev_queries.jsonl"       # dev queries only; test queries are never shown as examples
    return [json.loads(x)["query"] for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def inspect_button(chunk_id: int, key: str):
    if st.button(f"Inspect chunk {chunk_id}", key=key):
        st.session_state["chunk_id"] = int(chunk_id)
        st.toast(f"Chunk {chunk_id} opened in the Evidence inspector tab")


# ---------------------------------------------------------------- sidebar
config = load_config()
_model = config["retrieval"]["dense"]["embedding_model"]
dense_available = ((resolve_path(config, "index_dir") / model_slug(_model) / "ids.npy").exists()
                   and importlib.util.find_spec("sentence_transformers") is not None)
with st.sidebar:
    st.title("TrialTriangulator")
    st.caption("Evidence triangulation across trial registries, publications and FDA reviews (SGLT2 inhibitors in heart failure).")
    use_dense = st.toggle("Semantic (dense) retrieval", value=dense_available, disabled=not dense_available,
                          help="Off = faster start without the embedding model (BM25 + graph only).")
    if not dense_available:
        st.caption("Dense index or sentence-transformers not found: run `python -m scripts.build_index`.")
    k = st.slider("Results per query (top-k)", 3, 15, config["retrieval"]["top_k"])
    use_nli = st.toggle("NLI check for unexplained differences", value=importlib.util.find_spec("sentence_transformers") is not None,
                        help="cross-encoder/nli-deberta-v3-small; only used when two text-extracted results differ and no rule explains why")
    st.caption(f"Embedding model: `{config['retrieval']['dense']['embedding_model']}`")
    st.divider()
    from src.llm.generate import default_generator   # noqa: E402
    _default = default_generator(config)
    gen_opts = list(dict.fromkeys([_default, config["llm"].get("generator", "template"), "template"]
                                  + [f"hf:{m}" for m in config["llm"].get("models", [])]))
    generator = st.selectbox("Answer generator", gen_opts, index=0,
                             help="auto = template first, local Qwen only when the template has nothing (chosen on dev, P9). template = "
                                  "deterministic baseline. hf:… = small local instruction model (no API key; first use downloads "
                                  "it). Every answer is verified claim by claim.")
    st.caption("Every generated sentence is checked against the sources it cites (citation, numbers, trial names, NLI). "
               "Unsupported sentences are removed; if nothing is supported the system retrieves again with a larger k, "
               "then abstains.")

if not resolve_path(config, "sqlite_db").exists():
    st.error("No database yet. Build it first: `python -m scripts.build_corpus_db` and `python -m scripts.build_index`.")
    st.stop()
engine = get_engine(use_dense)

tab_inv, tab_cmp, tab_ev, tab_up, tab_tri, tab_corp = st.tabs(
    ["Investigate", "Compare retrievers", "Evidence inspector", "Upload", "Triangulation", "Corpus & evaluation"])

# ---------------------------------------------------------------- Investigate
with tab_inv:
    ex = dev_examples()
    pick = st.selectbox("Example (development queries)", [""] + ex, index=0)
    query = st.text_input("Question", value=pick, placeholder="e.g. What was the primary outcome hazard ratio in DELIVER?")
    if st.button("Investigate", type="primary") and query.strip():
        with st.spinner("Planning, retrieving, comparing, generating, verifying…"):
            ans = B.answer(engine, query.strip(), k, generator=generator, use_nli=use_nli)
            st.session_state["ans"], st.session_state["inv"] = ans, ans["investigation"]
    res, ans = st.session_state.get("inv"), st.session_state.get("ans")
    if ans:
        st.subheader("Answer (generated, then verified claim by claim)")
        badge = {"answer": "✅ answer", "partial": "⚠️ partial answer", "abstain": "⛔ abstains"}[ans["decision"]]
        g = ans["generation"]
        st.markdown(f"**{badge}** · generator `{ans['generator']}` · {g['latency_s']:.2f} s"
                    + (" (cached)" if g["cached"] else "") + (f" · {g['prompt_tokens']} prompt tokens" if g["prompt_tokens"] else "")
                    + (f" · supported claims {ans['support_rate']:.0%}" if ans["support_rate"] is not None else ""))
        st.info(ans["answer"])
        with st.expander(f"Verification: {len(ans['claims'])} claims · retrieval rounds {len(ans['rounds'])}", expanded=ans["decision"] != "answer"):
            st.dataframe(pd.DataFrame(ans["claims"]), hide_index=True, width="stretch")
            st.dataframe(pd.DataFrame(ans["rounds"]), hide_index=True)
            if ans["raw_answer"] != ans["answer"]:
                st.markdown("**Raw generator output (before removing unsupported claims):**")
                st.code(ans["raw_answer"], language=None, wrap_lines=True)
        with st.expander(f"Sources given to the generator ({len(ans['sources'])})"):
            for s_ in ans["sources"]:
                st.markdown(f"**[{s_['id']}]** `{s_['doc_id']}` · {s_['heading']} · *{s_['kind']}*")
                st.caption(s_["text"])
        st.divider()
    if res:
        pl, r = res["plan"], res["router"]
        c1, c2, c3, c4 = st.columns([1, 1, 2, 1])
        c1.metric("Intent", pl["intent"], f"{pl['intent_source']}" + (f" {pl['intent_confidence']:.2f}" if pl["intent_confidence"] else ""))
        c2.metric("Router decision", r.get("intent", "?"))
        c3.write("**Why (router):** " + "; ".join(r.get("features", [])))
        c4.metric("Retrieval time", f"{res['seconds'] * 1000:.0f} ms")
        with st.expander(f"Plan: {'decomposed into ' + str(len(pl['steps'])) + ' retrieval steps' if pl['decomposed'] else 'one retrieval step'}"
                         + (f" · coverage single {len(pl['coverage']['single'])}/{len(pl['trials'])} vs decomposed "
                            f"{len(pl['coverage']['decomposed'])}/{len(pl['trials'])} trials" if pl["decomposed"] else ""),
                         expanded=pl["decomposed"]):
            st.dataframe(pd.DataFrame(pl["steps"]), hide_index=True, width="stretch")
            st.caption(f"Trials: {', '.join(B.label_trial(t) for t in pl['trials']) or '–'} · outcomes: "
                       f"{', '.join(pl['outcomes']) or '–'} · graph paths: {', '.join(pl['graph_paths'][:5]) or '–'}")
        st.subheader("1 · Supported facts")
        if res.get("graph_answer"):
            st.markdown("**From the knowledge graph** (each link comes from a registry record):")
            st.dataframe(pd.DataFrame(res["graph_answer"]), hide_index=True)
        if res["facts"]:
            st.dataframe(pd.DataFrame(res["facts"]).filter(regex="^[^_]"), hide_index=True, width="stretch")
        else:
            if not res.get("graph_answer"):
                st.info("No extracted result for this question in the retrieved evidence.")
        st.subheader("2 · Conflicting evidence")
        if res["conflicts"]:
            st.error(f"{len(res['conflicts'])} difference(s) that scope, time, measure or reporting cannot explain")
            st.dataframe(pd.DataFrame(res["conflicts"]).filter(regex="^[^_]"), hide_index=True, width="stretch")
        else:
            st.success("No genuine or unexplained conflicts among the extracted results.")
        if res["explained"]:
            with st.expander(f"Apparent conflicts that are explained ({len(res['explained'])}): scope, terminology, reporting, time, different measure, different trial"):
                st.dataframe(pd.DataFrame(res["explained"]).filter(regex="^[^_]"), hide_index=True, width="stretch")
        st.subheader("3 · Inferences")
        for x in res["inferences"] or ["–"]:
            st.markdown(f"- {x}")
        st.caption("Inferences are derived by rules from the facts above (significance from the interval, agreement across trials); they are not quoted from a source.")
        st.subheader("4 · Missing information")
        for m in res["missing"] or []:
            st.warning(m)
        if not res["missing"]:
            st.caption("Nothing missing found by the checks.")
        if res.get("coverage"):
            st.markdown("**Sources in the corpus for the trials in this evidence** (0 = missing source type)")
            st.dataframe(pd.DataFrame(res["coverage"]), hide_index=True)
        st.subheader("5 · Uncertainty")
        for u in res["uncertainty"] or ["–"]:
            st.markdown(f"- {u}")
        st.subheader("Evidence passages")
        for i_p, p in enumerate(res["passages"]):
            tags = [p["source_type"]] + (["timepoint match"] if p["timepoint_match"] else []) + \
                   ([f"coverage: {B.label_trial(p['coverage_for'])}"] if p["coverage_for"] else [])
            with st.container(border=True):
                st.markdown(f"**{p['rank']}. `{p['doc_id']}`** · {p['heading'][:90]}  \n*{' · '.join(tags)}* · ranks per retriever: `{p['ranks']}`")
                st.markdown(p["snippet"])
                inspect_button(p["chunk_id"], f"inv_{i_p}_{p['chunk_id']}")

# ---------------------------------------------------------------- Compare retrievers
with tab_cmp:
    cq = st.text_input("Question to run through every strategy", key="cmp_q",
                       placeholder="e.g. which trials used a win ratio")
    if st.button("Compare", type="primary") and cq.strip():
        st.session_state["cmp"] = B.compare(engine, cq.strip(), k)
    cmp_res = st.session_state.get("cmp")
    if cmp_res:
        S = cmp_res["strategies"]
        st.dataframe(pd.DataFrame([{"strategy": s, "latency (ms)": round(v["seconds"] * 1000, 1), "results": len(v["results"])}
                                   for s, v in S.items()]), hide_index=True)
        cols = st.columns(min(3, len(S)))
        for i, (s, v) in enumerate(S.items()):
            with cols[i % len(cols)]:
                st.markdown(f"#### {s}")
                if v["extra"].get("expansion_terms"):
                    st.caption("expansion: " + ", ".join(v["extra"]["expansion_terms"][:8]))
                if "router" in v["extra"]:
                    st.caption(f"router: {v['extra']['router'].get('intent')} {v['extra']['router'].get('weights')}")
                for x in v["results"]:
                    st.markdown(f"{x['rank']}. `{x['doc_id']}` · {x['heading']}  \n<small>{x['snippet']}</small>", unsafe_allow_html=True)
        st.markdown("**Overlap of top-k (Jaccard of chunk ids)**: low overlap = the strategies find different evidence, which is why fusion helps.")
        st.dataframe(pd.DataFrame(cmp_res["overlap"]))

# ---------------------------------------------------------------- Evidence inspector
with tab_ev:
    cid = st.number_input("Chunk id", min_value=1, step=1, value=int(st.session_state.get("chunk_id", 1)))
    ev = B.evidence(engine, int(cid))
    if not ev:
        st.info("No chunk with this id.")
    else:
        ch = ev["chunk"]
        st.markdown(f"### `{ch['doc_id']}` · {ch['heading']}")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Source type", ch["source_type"])
        m2.metric("Predicted type", f"{ch.get('doc_type_pred') or '–'}", f"conf {ch.get('doc_type_conf') or 0:.2f}" if ch.get("doc_type_conf") else None)
        m3.metric("Section (predicted)", ch.get("section_type_pred") or "–")
        m4.metric("Pages", f"{ch.get('page_start') or '–'}–{ch.get('page_end') or '–'}")
        st.caption(f"Trials: {', '.join(ev['trials']) or '–'} · date {ch.get('doc_date') or '–'} · licence {ch.get('licence') or '–'} · "
                   f"{('source: ' + ch['url']) if ch.get('url') else ''}")
        if ch.get("duplicate_of"):
            st.warning(f"Duplicate ({ch.get('duplicate_kind')}) of chunk {ch['duplicate_of']} in {ev['duplicate_of_doc']}: not searchable, indexed once.")
        elif (ch.get("duplicate_kind") or "").startswith("twin"):
            st.info(f"Same text appears in a record of a different trial ({ch['duplicate_kind']}): kept searchable.")
        st.markdown("**Passage in its document** (the retrieved chunk is highlighted)")
        st.markdown(f"<div style='font-size:0.9em;white-space:pre-wrap'><span style='color:gray'>{ev['before'][-700:]}</span>"
                    f"<mark>{ch['text']}</mark><span style='color:gray'>{ev['after'][:700]}</span></div>", unsafe_allow_html=True)
        e1, e2 = st.columns(2)
        with e1:
            st.markdown("**Entities**")
            st.dataframe(pd.DataFrame(ev["entities"]) if ev["entities"] else pd.DataFrame(columns=["label", "text", "canonical"]),
                         hide_index=True, width="stretch")
        with e2:
            st.markdown("**Relations**")
            st.dataframe(pd.DataFrame(ev["relations"]) if ev["relations"] else pd.DataFrame(columns=["subj", "pred", "obj"]),
                         hide_index=True, width="stretch")
        st.markdown("**Evidence Frames on this chunk**")
        if ev["frames"]:
            st.dataframe(pd.DataFrame([{"trial": B.label_trial(f["trial_id"]), "outcome": f["outcome"], "id": f["outcome_canonical"],
                                        "type": f["outcome_type"], "estimate": B.fmt_frame(f), "analysis set": f["analysis_set"],
                                        "method": f["method"]} for f in ev["frames"]]), hide_index=True, width="stretch")
        else:
            st.caption("none")

# ---------------------------------------------------------------- Upload
with tab_up:
    st.markdown("Add documents **without rebuilding**: each file goes through the full pipeline (format detection, "
                "classification, duplicate check, entities, relations, Evidence Frames) and only its new chunks are indexed.")
    st.caption("Formats: registry JSON (ClinicalTrials.gov API v2), JATS XML, PDF, HTML, TXT/MD, other JSON. "
               "Do not upload confidential or identifiable personal data.")
    files = st.file_uploader("Documents", type=B.UPLOAD_TYPES, accept_multiple_files=True)
    if st.button("Ingest", type="primary", disabled=not files):
        ing = get_ingestor()
        for f in files:
            with st.spinner(f"Ingesting {f.name}…"):
                rep = B.ingest_upload(ing, engine, f.name, f.getvalue())
            status = rep.get("status")
            (st.success if status == "ok" else st.warning)(f"{f.name}: {status}")
            st.json(rep, expanded=False)
        st.caption("The dense index of the default model is updated now; other embedding models at the next "
                   "`python -m scripts.build_index --models all`.")

# ---------------------------------------------------------------- Triangulation
with tab_tri:
    st.markdown("Every extracted result for one outcome, compared across sources by the **contradiction engine**: each "
                "difference gets one category (different trial, different measure, terminology, scope, time point, "
                "reporting, consistent, genuine contradiction, unexplained).")
    opts = B.outcome_options(engine)
    if opts:
        oc = st.selectbox("Outcome", opts)
        names = B.trial_names()
        tr = st.selectbox("Trial", ["(all)"] + list(names), format_func=lambda x: x if x == "(all)" else f"{names[x]} ({x})")
        inc = st.checkbox("Include results extracted from text (publications, FDA reviews)", value=True)
        tri = B.triangulation_view(engine, oc, None if tr == "(all)" else tr, include_text=inc, use_nli=use_nli)
        for g in tri:
            st.markdown(f"#### {g['trial']} · `{g['outcome']}`")
            st.dataframe(pd.DataFrame(g["rows"]), hide_index=True, width="stretch")
        if not tri:
            st.info("No results for this selection.")
    else:
        st.info("No Evidence Frames yet.")

# ---------------------------------------------------------------- Corpus & evaluation
with tab_corp:
    ov = B.corpus_overview(engine)
    for col, (name, n) in zip(st.columns(len(ov["counts"])), ov["counts"].items()):
        col.metric(name, n)
    st.dataframe(pd.DataFrame(ov["documents"]), hide_index=True, width="stretch")
    st.markdown("**Evaluation set**")
    for name, e in ov["eval"].items():
        st.write(f"`{name}`: {e['items']} items, {e['verified']} verified by the student · {e['by_type']}")
    if ov["reports"]:
        rep = st.selectbox("Report", ov["reports"])
        st.markdown((ROOT / rep).read_text(encoding="utf-8"))
