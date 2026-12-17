"""Offline tests of the release demo. No HTTP client or server is needed."""
import io
import json


from policyweave.demo import app, inspect_policy

TRAINING = dict(
    http="Content-Usage: train-ai=y",
    robots="User-agent: *\nContent-Signal: ai-train=no",
    path="/a", actor="UseBot", representation="rep-a", operation="training",
    facts=dict(generative_model=True, modifies_parameters=True,
               exclusively_non_generative=False, primary_search=False),
)


def request(path, data=None, *, size=None):
    body = json.dumps(data).encode() if data is not None else b""
    env = {"REQUEST_METHOD": "POST" if data is not None else "GET",
           "CONTENT_TYPE": "application/json", "PATH_INFO": path,
           "CONTENT_LENGTH": str(len(body) if size is None else size),
           "wsgi.input": io.BytesIO(body)}
    meta = {}
    raw = b"".join(app(env, lambda status, headers: meta.update(status=status, **dict(headers))))
    assert meta["Cache-Control"] == "no-store"
    assert "default-src 'self'" in meta["Content-Security-Policy"]
    assert len(raw) == int(meta["Content-Length"])
    return int(meta["status"][:3]), json.loads(raw) if "json" in meta["Content-Type"] else raw


def test_editor_runs_actual_comparison_and_retains_source():
    status, answer = request("/api/inspect", TRAINING)
    assert status == 200
    assert answer["result"]["classification"] == "confirmed_unresolved_conflict"
    assert answer["evidence"][0]["spans"][0]["header_index"] == 0
    assert answer["evidence"][-1]["spans"][0]["line"] == 2
    assert answer["inputs"] == TRAINING
    assert answer["crawl"]["allowed"] is True


def test_editor_preserves_missing_facts_and_repeated_signals():
    incomplete = dict(TRAINING, facts=dict(TRAINING["facts"], modifies_parameters=None))
    assert inspect_policy(incomplete)["result"]["classification"] == "potential_conflict"
    repeated = dict(TRAINING, robots=TRAINING["robots"] + "\nContent-Signal: ai-train=no")
    assert inspect_policy(repeated)["result"]["classification"] == "indeterminate_interpretation"
    assert "unsupported_cf_multiple_declarations" in inspect_policy(repeated)["diagnostics"]
    assert inspect_policy(dict(TRAINING, actor=""))["result"]["classification"] == "indeterminate_interpretation"


def test_editor_keeps_rep_separate_from_ai_use():
    case = dict(TRAINING, http="", robots=TRAINING["robots"] + "\nContent-Usage: train-ai=y\nDisallow: /a")
    r = inspect_policy(case)
    assert r["crawl"]["allowed"] is False
    assert r["result"]["classification"] == "no_comparable_evidence"
    assert r["result"]["aipref"] == "unknown"


def test_editor_rejects_unsafe_values_without_echoing():
    for bad in [dict(path="//private"), dict(robots="*"*3), dict(http="Cookie: private"),
                dict(facts={"modifies_parameters": "private"}), dict(http="", robots=""),
                dict(robots="a\n"*41), dict(path="/a%xy"), dict(actor="Bot1")]:
        status, err = request("/api/inspect", dict(TRAINING, **bad))
        assert status == 400 and "private" not in err["error"]
    assert request("/api/inspect", TRAINING, size=16385)[0] == 413
    assert request("/../AGENTS.md")[0] == 404


def test_packaged_demo_assets_and_witnesses():
    for path in ["/", "/demo.css", "/demo.js"]:
        status, body = request(path)
        assert status == 200 and len(body) > 100
    status, catalog = request("/api/cases")
    assert status == 200
    assert {c["suite"] for c in catalog["cases"]} == {"phase3", "phase4", "phase5", "phase6"}
    for c in catalog["cases"]:
        if c["suite"] == "phase6":
            status, r = request("/api/witness/" + c["id"])
            assert status == 200
            assert r["full"]["label"] == r["baseline"]["label"] == c["expected"]["label"]
    assert request("/api/witness/W99")[0] == 404
