"""Response generation (brief 4F "self-evaluating response generation", 4G model size / context length / latency).

The generator never sees the whole corpus: it gets a small set of NUMBERED SOURCES built from the investigation
(P7): one source per supported fact (a window of the ORIGINAL chunk text around the estimate, not the extracted
frame), the top retrieved passages, and the knowledge-graph links. Each sentence of the answer must cite its
sources as [S1], [S2]. The verifier (src/verification/verifier.py) then checks every sentence against exactly
those source texts.

Generators
  template   deterministic baseline: one sentence per fact / explained difference / missing item, with citations.
             No model, ~1 ms. It can only restate what the extraction found.
  hf:<model> a small local instruction model through transformers (default Qwen/Qwen2.5-0.5B-Instruct; the 4G size
             experiment adds Qwen/Qwen2.5-1.5B-Instruct). Greedy decoding (temperature 0) so runs are repeatable.
             No API key; runs on the Data Lab GPU and on a laptop CPU/MPS.

Cache: every model answer is stored under cache/llm/<sha256 of model+prompt>.json (committed), so the evaluation
and the demo can be replayed without loading the model. A cache hit is reported as such (latency of the original run).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from src.utils.config import REPO_ROOT

NUM_RE = re.compile(r"(?<![\w.])[-−]?\d+(?:\.\d+)?")
STOP = {"the", "a", "an", "of", "in", "on", "for", "and", "or", "to", "what", "was", "were", "is", "did", "does", "which",
        "how", "many", "with", "than", "by", "at", "trial", "trials", "patients", "effect"}

SYSTEM = """You answer questions about clinical trials of SGLT2 inhibitors in heart failure, using only the numbered sources.
Rules:
1. Answer the question directly in 1 to 5 sentences.
2. End every sentence with the id of the source it comes from, written exactly like [S1] or [S2][S3].
3. Copy every number exactly as it is written in the source.
4. If a note says a result is for a subgroup, subpopulation or sensitivity analysis, say so in the sentence.
5. Only if none of the sources is relevant, answer exactly: The sources do not contain this information.

Example
Question: What was the hazard ratio for the primary outcome in TRIAL-X?
Sources:
[S1] (registry:NCT00000000 · Results: primary outcome) Hazard Ratio (HR) 0.80 (95% CI 0.70 to 0.91); p-value 0.001
Answer: In TRIAL-X, the hazard ratio for the primary outcome was 0.80 (95% CI 0.70 to 0.91; p=0.001) [S1]."""


# P10e (decided on DEV query D06 "How many participants were randomised in NCT03036124?"): Evidence Frames are effect
# estimates. A question asking for a COUNT or a DATE cannot be answered by them, so the template must not present
# hazard ratios as the answer ("supported but irrelevant"). It says the asked kind of answer was not extracted instead.
ANSWER_TYPES = {
    "count": re.compile(r"\bhow many\b|\bnumber of (?:participants|patients|subjects|people|trials)\b", re.I),
    "date": re.compile(r"\bwhen (?:did|was|were|is)\b|\bwhich year\b|\bwhat date\b|\bin which year\b", re.I),
}


def answer_type(query: str) -> str | None:
    """count | date | None (None = effect estimates, lists or open questions, which the frames and graph can answer)."""
    for t, rx in ANSWER_TYPES.items():
        if rx.search(query):
            return t
    return None


FIRST_SENTENCE = re.compile(r"(?<=\.)\s+(?=[A-Z])")


@dataclass
class Source:
    sid: str
    doc_id: str
    heading: str
    text: str
    trial_ids: list[str] = field(default_factory=list)
    kind: str = "passage"           # fact | passage | graph


@dataclass
class Generation:
    text: str
    generator: str
    latency_s: float
    prompt_tokens: int | None = None
    output_tokens: int | None = None
    cached: bool = False
    prompt: str = ""


def _clean(text: str) -> str:
    return " ".join(text.split())


def _window(text: str, anchors: list[str], width: int, pos: int | None = None) -> str:
    """A window of `width` characters around `pos`, or around the first anchor found (a query word)."""
    text = _clean(text)
    if len(text) <= width:
        return text
    if pos is None:
        pos = -1
        for a in anchors:
            if a and (pos := text.find(a)) >= 0:
                break
    start = max(0, pos - width // 3) if pos >= 0 else 0
    return ("…" if start else "") + text[start:start + width] + ("…" if start + width < len(text) else "")


def _value_strings(v) -> list[str]:
    if v is None:
        return []
    f = float(v)
    return list(dict.fromkeys([f"{f:.2f}", f"{f:g}", f"{f:.1f}", f"{f:.3f}"]))


def _estimate_pos(text: str, value, ci_low) -> int:
    """Position of THIS estimate in the chunk: the value followed by its lower CI bound (P8b: the first plain
    occurrence of "0.85" was often another number's CI bound, and the window then missed the estimate)."""
    text = _clean(text)
    vals, lows = _value_strings(value), _value_strings(ci_low)
    first = -1
    for vs in vals:
        for m in re.finditer(r"(?<![\d.])" + re.escape(vs) + r"(?!\d)", text):
            first = m.start() if first < 0 else first
            if not lows or any(ls in text[m.end():m.end() + 60] for ls in lows):
                return m.start()
    return first


def build_sources(conn, inv: dict, max_passages: int = 3, context_chars: int = 600) -> tuple[list[Source], list[str]]:
    """Numbered sources + analysis notes from an investigate() result. Fact sources use the ORIGINAL chunk text."""
    sources: list[Source] = []
    by_chunk: dict[int, list[Source]] = {}

    def add(cid, value=None, ci_low=None, words=None, kind="fact"):
        if cid is None:
            return None
        r = conn.execute("SELECT c.text, c.heading, c.doc_id, d.trial_ids FROM chunks c JOIN documents d ON d.doc_id=c.doc_id "
                         "WHERE c.chunk_id=?", (cid,)).fetchone()
        if not r:
            return None
        need = [v for v in _value_strings(value)[:2]] if value is not None else []
        for s_ in by_chunk.get(cid, []):        # reuse a window of this chunk only if it shows this estimate
            if not need or any(n in s_.text for n in need):
                return s_.sid
        pos = _estimate_pos(r[0], value, ci_low) if value is not None else None
        src = Source(f"S{len(sources) + 1}", r[2], r[1] or "", _window(r[0], words or [], context_chars, pos),
                     re.findall(r"NCT\d{8}", r[3] or ""), kind)    # trial_ids stored as "NCT1,NCT2"
        sources.append(src)
        by_chunk.setdefault(cid, []).append(src)
        return src.sid

    notes = []
    for f in inv.get("facts", []):
        sid = add(f.get("chunk_id"), f.get("_value"), f.get("_ci_low"))
        f["_sid"] = sid
        if sid:
            scope = f.get("scope") or "overall"
            notes.append(f"[{sid}] {f['trial']} · {f['outcome id']} · {f['estimate']}"
                         + (f" · {scope} analysis ({f.get('population') or 'see source'})" if scope != "overall" else ""))
    for c in inv.get("explained", []) + inv.get("conflicts", []):
        sid = add(c.get("_chunk_id"), c.get("_value"), c.get("_ci_low"))
        c["_sid"] = sid
        if sid:
            notes.append(f"[{sid}] {c['trial']} · {c['outcome']}: {c['category']} ({c['reason']}) · {c['b']}")
    qwords = [w for w in re.findall(r"[A-Za-z][\w-]{3,}", inv.get("query", "")) if w.lower() not in STOP]
    for p in inv.get("passages", [])[:max_passages]:
        add(p["chunk_id"], words=qwords, kind="passage")
    links = [g["link"] for g in inv.get("graph_answer", [])[:12]]
    if links:     # P8c: ONE source for all graph links, so "trials A, B and C" can cite a single source
        sources.append(Source(f"S{len(sources) + 1}", "registry (knowledge graph)", "knowledge graph links",
                              "; ".join(links), sorted(set(re.findall(r"NCT\d{8}", " ".join(links)))), "graph"))
    notes += [f"Missing: {m}" for m in inv.get("missing", [])]
    return sources, notes


def render_prompt(query: str, sources: list[Source], notes: list[str]) -> str:
    """Notes first, sources next, the question LAST (small models attend most to the end of the prompt)."""
    src = "\n".join(f"[{s.sid}] ({s.doc_id} · {s.heading[:60]}) {s.text}" for s in sources) or "(no sources)"
    nts = "\n".join(f"- {n}" for n in notes) or "- none"
    return (f"Notes from the evidence analysis (help, not sources; do not cite them):\n{nts}\n\n"
            f"Sources:\n{src}\n\nQuestion: {query}\nAnswer:")


def template_answer(inv: dict, sources: list[Source]) -> str:
    """Baseline generator: restates the analysed evidence sentence by sentence, with citations."""
    lines = []
    if answer_type(inv.get("query", "")):          # P10e: asked for a count/date -> effect estimates are not the answer
        return " ".join(["The sources do not contain this information."]
                        + ["Not found: " + FIRST_SENTENCE.split(m)[0] for m in inv.get("missing", [])[:3]])
    for f in inv.get("facts", []):
        if not f.get("_sid"):
            continue
        scope = f.get("scope") or "overall"
        lines.append(f"{f['trial']}: {f['outcome id'].replace('_', ' ')}, {f['estimate']}"
                     + (f" ({scope} analysis)" if scope != "overall" else "") + f" [{f['_sid']}].")
    for c in inv.get("explained", [])[:4]:
        if c.get("_sid"):
            # only this source's own numbers: the comparison reason quotes the OTHER result, which this source lacks
            lines.append(f"{c['trial']}: {c['b'].split(' [')[0]} ({c['category']}) [{c['_sid']}].")
    for g in [s for s in sources if s.kind == "graph"]:
        lines.append(f"Knowledge-graph links: {g.text} [{g.sid}].")
    if not lines:
        lines.append("The sources do not contain this information.")
    lines += ["Not found: " + FIRST_SENTENCE.split(m)[0] for m in inv.get("missing", [])[:3]]   # first sentence only
    return " ".join(lines)


class LLMCache:
    def __init__(self, cache_dir: Path):
        self.dir = cache_dir
        self.dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def key(model: str, prompt: str, max_new_tokens: int) -> str:
        return hashlib.sha256(json.dumps([model, SYSTEM, prompt, max_new_tokens]).encode()).hexdigest()[:24]

    def get(self, k: str) -> dict | None:
        p = self.dir / f"{k}.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    def put(self, k: str, rec: dict) -> None:
        (self.dir / f"{k}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")


class HFGenerator:
    """Local instruction model via transformers (greedy, deterministic)."""
    _loaded: dict[str, tuple] = {}

    def __init__(self, model_name: str = "Qwen/Qwen2.5-0.5B-Instruct", max_new_tokens: int = 220, cache: LLMCache | None = None):
        self.model_name, self.max_new_tokens = model_name, max_new_tokens
        self.cache = cache or LLMCache(REPO_ROOT / "cache" / "llm")

    def _load(self):
        if self.model_name not in self._loaded:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer
            dev = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
            tok = AutoTokenizer.from_pretrained(self.model_name)
            model = AutoModelForCausalLM.from_pretrained(
                self.model_name, dtype=torch.float16 if dev in ("cuda", "mps") else torch.float32).to(dev).eval()
            # float16 on Apple Silicon: Qwen 1.5B needs ~3 GB instead of ~6 GB (an 8 GB Mac otherwise swaps)
            self._loaded[self.model_name] = (tok, model, dev)
        return self._loaded[self.model_name]

    def generate(self, prompt: str, use_cache: bool = True) -> Generation:
        k = self.cache.key(self.model_name, prompt, self.max_new_tokens)
        if use_cache and (hit := self.cache.get(k)):
            return Generation(hit["text"], f"hf:{self.model_name}", hit["latency_s"], hit.get("prompt_tokens"),
                              hit.get("output_tokens"), cached=True, prompt=prompt)
        if sys.platform == "darwin" and os.environ.get("TT_ALLOW_LLM") != "1":
            # P10e: loading Qwen segfaults on the demo Mac (the process dies, so it cannot be caught). Cached answers
            # are still served above; on a cache miss the caller falls back to the template. TT_ALLOW_LLM=1 overrides.
            raise OSError("LLM loading disabled on macOS (set TT_ALLOW_LLM=1 to try)")
        import torch
        tok, model, dev = self._load()
        msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
        enc = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", return_dict=True).to(dev)
        n_in = int(enc["input_ids"].shape[1])
        t0 = time.perf_counter()
        with torch.no_grad():
            out = model.generate(**enc, max_new_tokens=self.max_new_tokens, do_sample=False,
                                 pad_token_id=tok.eos_token_id)
        lat = time.perf_counter() - t0
        new = out[0][n_in:]
        text = tok.decode(new, skip_special_tokens=True).strip()
        rec = {"model": self.model_name, "text": text, "latency_s": round(lat, 3), "prompt_tokens": n_in,
               "output_tokens": int(new.shape[0]), "device": dev, "created": time.strftime("%Y-%m-%dT%H:%M:%S")}
        self.cache.put(k, rec)
        return Generation(text, f"hf:{self.model_name}", lat, n_in, int(new.shape[0]), cached=False, prompt=prompt)


def generate(generator: str, query: str, inv: dict, sources: list[Source], notes: list[str],
             max_new_tokens: int = 220) -> Generation:
    prompt = render_prompt(query, sources, notes)
    if generator == "template":
        t0 = time.perf_counter()
        txt = template_answer(inv, sources)
        return Generation(txt, "template", time.perf_counter() - t0, None, None, prompt=prompt)
    if generator.startswith("auto:"):
        # P9 (decided on DEV): the template restates the verified extraction and was the most accurate on numeric
        # questions; the LLM is only used when the template has nothing to say (open questions answered from passages).
        t0 = time.perf_counter()
        txt = template_answer(inv, sources)
        if not txt.startswith("The sources do not contain"):
            return Generation(txt, "auto→template", time.perf_counter() - t0, None, None, prompt=prompt)
        generator = "hf:" + generator[5:]
    if generator.startswith("hf:"):
        try:
            return HFGenerator(generator[3:], max_new_tokens).generate(prompt)
        except (ImportError, OSError) as e:      # no transformers / no model download possible: say so, use template
            t0 = time.perf_counter()
            return Generation(template_answer(inv, sources), f"template (model unavailable: {e.__class__.__name__})",
                              time.perf_counter() - t0, None, None, prompt=prompt)
    raise ValueError(f"unknown generator {generator!r} (use 'template' or 'hf:<model>')")


def default_generator(config: dict) -> str:
    """The generator the app starts with: TT_GENERATOR if set; on macOS the template (the LLM cannot be loaded on the
    demo Mac, see HFGenerator); otherwise the configured one (auto: template first, Qwen 1.5B, chosen on dev)."""
    if os.environ.get("TT_GENERATOR"):
        return os.environ["TT_GENERATOR"]
    if sys.platform == "darwin":
        return "template"
    return config["llm"].get("generator", "template")


def generation_dict(g: Generation) -> dict:
    d = asdict(g)
    d.pop("prompt", None)
    return d
