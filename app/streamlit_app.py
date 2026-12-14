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
    st.caption(f"Embedding model: `{config['retrieval']['dense']['embedding_model']}`")
    st.divider()
    st.caption("Mode: **extractive** (no LLM). The answer is the extracted evidence. Conflict classification (4E) "
               "and verified generated answers (4F) are added in later phases.")

if not resolve_path(config, "sqlite_db").exists():
    st.error("No database yet. Build it first: `python -m scripts.build_corpus_db` and `python -m scripts.build_index`.")
    st.stop()
engine = get_engine(use_dense)

tab_inv, tab_cmp, tab_ev, tab_up, tab_tri, tab_corp = st.tabs(
    ["Investigate", "Compare retrievers", "Evidence inspector", "Upload", "Triangulation (preview)", "Corpus & evaluation"])

# ---------------------------------------------------------------- Investigate
with tab_inv:
    ex = dev_examples()
    pick = st.selectbox("Example (development queries)", [""] + ex, index=0)
    query = st.text_input("Question", value=pick, placeholder="e.g. What was the primary outcome hazard ratio in DELIVER?")
    if st.button("Investigate", type="primary") and query.strip():
        st.session_state["inv"] = B.investigate(engine, query.strip(), k)
    res = st.session_state.get("inv")
    if res:
        r = res["router"]
        c1, c2, c3 = st.columns([1, 2, 1])
        c1.metric("Router decision", r.get("intent", "?"))
        c2.write("**Why:** " + "; ".join(r.get("features", [])))
        c3.metric("Retrieval time", f"{res['seconds'] * 1000:.0f} ms")
        with st.expander("Router details: weights, focus trials, graph paths"):
            st.json({"weights": r.get("weights"), "focus_trials": r.get("focus_trials"), "frame_list": r.get("frame_list"),
                     "coverage": r.get("coverage"), "temporal": r.get("temporal"), "graph_paths": res["graph"].get("paths")})
        st.subheader("Supported facts (registry results in the retrieved evidence)")
        if res["facts"]:
            st.dataframe(pd.DataFrame(res["facts"]), hide_index=True, width="stretch")
        else:
            st.info("No structured registry result in the retrieved evidence.")
        if res["candidates"]:
            with st.expander(f"Candidate estimates extracted from publication/FDA text ({len(res['candidates'])}): not reliable yet, read the sentence"):
                st.dataframe(pd.DataFrame(res["candidates"]), hide_index=True, width="stretch")
        st.subheader("Missing information / uncertainty")
        if res["missing"]:
            for m in res["missing"]:
                st.warning(m)
        else:
            st.caption("No gaps found by the simple checks (missing result for a named trial, several estimates for one "
                       "outcome, text-extracted estimates). The full verifier comes in P8.")
        if res.get("coverage"):
            st.markdown("**Sources in the corpus for the trials in this evidence** (0 = missing source type)")
            st.dataframe(pd.DataFrame(res["coverage"]), hide_index=True)
        st.subheader("Evidence passages")
        for p in res["passages"]:
            tags = [p["source_type"]] + (["timepoint match"] if p["timepoint_match"] else []) + \
                   ([f"coverage: {B.label_trial(p['coverage_for'])}"] if p["coverage_for"] else [])
            with st.container(border=True):
                st.markdown(f"**{p['rank']}. `{p['doc_id']}`** · {p['heading'][:90]}  \n*{' · '.join(tags)}* · ranks per retriever: `{p['ranks']}`")
                st.markdown(p["snippet"])
                inspect_button(p["chunk_id"], f"inv_{p['chunk_id']}")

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

# ---------------------------------------------------------------- Triangulation preview
with tab_tri:
    st.markdown("All Evidence Frames for one outcome, side by side across trials and sources. "
                "**Preview:** values are shown as extracted; classifying differences as genuine contradiction vs "
                "scope / terminology / reporting period is the P7 contradiction engine.")
    opts = B.outcome_options(engine)
    if opts:
        oc = st.selectbox("Outcome", opts)
        names = B.trial_names()
        tr = st.selectbox("Trial", ["(all)"] + list(names), format_func=lambda x: x if x == "(all)" else f"{names[x]} ({x})")
        inc = st.checkbox("Include frames extracted from text (publications, FDA reviews; lower precision)", value=False)
        rows = B.triangulation_rows(engine, oc, None if tr == "(all)" else tr, include_text=inc)
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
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
