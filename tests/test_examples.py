"""Built in examples: they replay offline, send nothing, and show the intended statuses."""
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

from refcheck import examples as X  # noqa: E402
from refcheck.config import load_settings  # noqa: E402
from refcheck.extract import extract_references  # noqa: E402
from refcheck.pipeline import build_outputs, default_decisions, run_matching  # noqa: E402
from refcheck.privacy import workspace  # noqa: E402
from refcheck.pubmed import PubMedClient  # noqa: E402
from refcheck.sources import evidence_from_settings  # noqa: E402

EXPECTED = {1: "CORRECTED", 2: "DOI_MISMATCH", 3: "CORRECTED", 4: "METADATA_ERROR", 5: "VERIFIED",
            6: "CORRECTED", 7: "RETRACTED", 8: "NOT_FOUND_IN_PUBMED", 9: "NON_PUBMED_SOURCE", 10: "DUPLICATE",
            11: "DOI_MISMATCH", 12: "NOT_FOUND_IN_PUBMED", 13: "NOT_FOUND_IN_PUBMED"}
# The language model list, as recorded on 12 December 2026 (1, 4 and 13 are the real references)
EXPECTED_AI = {1: "VERIFIED", 2: "NOT_FOUND_IN_PUBMED", 3: "NOT_FOUND_IN_PUBMED", 4: "CORRECTED", 5: "DOI_MISMATCH",
               6: "PMID_MISMATCH", 7: "PMID_MISMATCH", 8: "NOT_FOUND_IN_PUBMED", 9: "UNRESOLVED", 10: "UNRESOLVED",
               11: "NOT_FOUND_IN_PUBMED", 12: "NOT_FOUND_IN_PUBMED", 13: "VERIFIED", 14: "UNRESOLVED",
               15: "NOT_FOUND_IN_PUBMED"}


def test_both_examples_available():
    shown = set(X.available().values())
    assert {"example_manuscript.docx", "example_references.txt"} <= shown <= set(X.EXAMPLES.values())
    assert X.recorded_date()


def _run(label, tmp_path):
    s = load_settings()
    s.cache_path, s.offline, s.sources = X.replay_cache(str(tmp_path)), True, list(X.recorded_sources())
    s.retraction_watch_csv = ""
    c = PubMedClient(X.EXAMPLE_EMAIL, settings=s)
    name, data = X.load(label)
    with workspace({name: data}) as d:
        ex = extract_references(d / name, None, workdir=d)
        res = run_matching(ex["refs"], c)
        out = build_outputs(ex, ex["refs"], res, default_decisions(ex["refs"], res), c, d / "o", "ex",
                            evidence=evidence_from_settings(s, c, X.EXAMPLE_EMAIL),
                            annotate=bool(ex.get("docx_path")))
    return out, c


def test_examples_replay_offline_with_expected_statuses(tmp_path):
    same_list = [k for k, v in X.available().items() if v in ("example_manuscript.docx", "example_references.txt")]
    for i, label in enumerate(same_list):
        out, c = _run(label, tmp_path / str(i))
        got = {k: v["status"] for k, v in out["integrity"].items()}
        assert {k: got[k] for k in EXPECTED} == EXPECTED, label
        # references 11 to 13 (fabricated) exist once the 13 reference example is recorded
        for k in set(got) - set(EXPECTED):
            assert got[k] not in ("VERIFIED", "VERIFIED_WITH_WARNINGS", "CHECK_ERROR"), (label, k, got[k])
        assert c.audit.summary()["network_requests"] == 0
        assert out["sent_summary"]["network_requests"] == 0


def test_app_loads_example_without_email():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(HERE.parent / "app.py"), default_timeout=120)
    at.run()
    at.sidebar.text_input[0].set_value("").run()
    next(b for b in at.button if b.label == "Load example").click().run()
    go = next(b for b in at.button if "Check all references" in b.label)
    assert not go.disabled
    go.click().run()
    assert not at.exception
    m = {x.label: x.value for x in at.metric}
    assert m["Matched"] == "8" and m["Errors"] == "0"


def test_ai_example_flags_every_invented_reference(tmp_path):
    """Runs once examples/make_examples.py --record has covered the language model list."""
    import pytest
    label = next(k for k, v in X.EXAMPLES.items() if v == "example_ai_references.txt")
    if label not in X.available():
        pytest.skip("language model example not recorded yet")
    sys.path.insert(0, str(HERE.parent / "examples"))
    from make_examples import AI_REAL
    out, c = _run(label, tmp_path)
    got = {k: v["status"] for k, v in out["integrity"].items()}
    ok = ("VERIFIED", "VERIFIED_WITH_WARNINGS", "CORRECTED")
    assert all(got[k] in ok for k in AI_REAL), got
    assert not [k for k, v in got.items() if k not in AI_REAL and v in ("VERIFIED", "CHECK_ERROR")], got
    assert got == EXPECTED_AI
    assert c.audit.summary()["network_requests"] == 0
