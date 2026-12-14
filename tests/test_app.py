"""P4: the Streamlit app renders every tab and runs a query end to end (headless, streamlit.testing.AppTest).
Needs a built database + BM25 index (data/processed). Dense retrieval is switched off by the app when no dense index
or sentence-transformers is present, so this runs without models.

    python tests/test_app.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def run():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=120).run()
    assert not at.exception, at.exception
    assert len(at.tabs) == 6, len(at.tabs)
    at.text_input[0].set_value("Which trials used six-minute walk distance as an endpoint?").run()
    [b for b in at.button if b.label == "Investigate"][0].click().run()
    assert not at.exception, at.exception
    assert any("Intent" in m.label for m in at.metric), [m.label for m in at.metric]
    assert any(h.value.startswith("Answer (generated") for h in at.subheader), "P8 answer section missing"
    at.text_input[1].set_value("win ratio clinical benefit").run()
    [b for b in at.button if b.label == "Compare"][0].click().run()
    assert not at.exception, at.exception
    print("app ok:", len(at.tabs), "tabs; answer section shown; metrics:", [m.label for m in at.metric][:6])


def test_app():
    run()


if __name__ == "__main__":
    run()
