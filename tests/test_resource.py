"""Offline distribution checks. No original archive or project tree required."""
import json

import pytest

from policyweave import resource


def test_catalog_contains_only_portable_synthetic_policy_fixtures():
    idx = resource.index()
    assert idx["independent_annotation"] is False
    for suite, meta in idx["suites"].items():
        for case in resource.cases(suite):
            assert case["version"] == meta["version"]
            assert case["source"] and case["rationale"]
            inputs = [case["base"], case["transformed"]] if suite == "phase4" else [case]
            for record in inputs:
                assert record["context"]["url"] is None or any(
                    domain in record["context"]["url"] for domain in (".invalid/", ".example.test/")
                )


def test_package_detects_modified_fixtures(monkeypatch):
    idx = resource.index()
    idx["suites"]["phase6"]["sha256"] = "0" * 64
    monkeypatch.setattr(resource, "index", lambda: idx)
    with pytest.raises(ValueError, match="digest"):
        resource.cases("phase6")
    with pytest.raises(ValueError, match="Unknown suite"):
        resource.cases("../phase6")


def test_report_preserves_historical_differences_and_separate_denominators():
    run = json.loads(json.dumps(resource.reproduce()))
    s = run["summary"]
    assert s["phase3"] == dict(total=60, test=50, exact=48, disagreements=["T21", "T22"])
    assert s["phase4"] == dict(total=24, passed=24, failures=[])
    assert s["phase5"] == dict(total=45, complete=24, complete_exact=24, unsafe_confirmations=[])
    assert s["phase6"]["total"] == 18 and s["phase6"]["worlds"] == 24
    for method in ("full", "baseline"):
        assert s["phase6"][method] == dict(
            exact=18, disagreements=[], flag_mismatches=[], distribution=dict(A=7, B=2, C=3, D=6)
        )


def test_witness_uses_inputs_without_expected_answers():
    case = next(c for c in resource.cases("phase6") if c["id"] == "W03")
    del case["expected"]
    run = resource.witness(case)
    for method in ("full", "baseline"):
        assert run[method]["opposition"] and run[method]["agreement"]
        assert run[method]["opposing_world_indices"] != run[method]["agreeing_world_indices"]
    # Incomplete partitions cannot certify universal agreement.
    case["worlds"] = [case["worlds"][run["full"]["agreeing_world_indices"][0]]]
    case["domain_complete"] = False
    assert resource.witness(case)["full"]["label"] == "D"
    case["worlds"] = []
    with pytest.raises(ValueError):
        resource.witness(case)
