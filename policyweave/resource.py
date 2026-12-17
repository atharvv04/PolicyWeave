"""Portable author-designed conformance cases. Four questions, no pooled score."""

from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from importlib.resources import files
import json

from .semantics import compare
from .witness import extract, witness

__all__ = ["cases", "index", "reproduce", "witness"]


def index():
    """Return release profiles, questions and file fingerprints."""
    return json.loads(
        files("policyweave").joinpath("resources/index.json").read_bytes()
    )


def cases(suite=None):
    """Load fresh copies of the packaged examples. No network or archive needed."""
    catalog = index()["suites"]
    if suite is not None and suite not in catalog:
        raise ValueError(f"Unknown suite {suite!r}. Choose from {', '.join(catalog)}")
    result = []
    for name, meta in catalog.items():
        if suite is not None and name != suite:
            continue
        data = files("policyweave").joinpath("resources", meta["file"]).read_bytes()
        if sha256(data).hexdigest() != meta["sha256"]:
            raise ValueError(f"Resource digest mismatch for {name}")
        rows = json.loads(data)
        if len(rows) != meta["count"] or len({c["id"] for c in rows}) != len(rows):
            raise ValueError(f"Inconsistent case inventory for {name}")
        result.extend(rows)
    return result


def _scenario(record):
    rows, scenario = extract(record, {"context": {}, "scenario": record["scenario"]})
    return asdict(compare(rows, scenario, tuple(record.get("collection_issues", ()))))


def _relation(case):
    before, after = _scenario(case["base"]), _scenario(case["transformed"])
    expected = case["expected"]
    checks = {
        f"{side}.{key}": actual[key] == value
        for side, actual in (("before", before), ("after", after))
        for key, value in expected.get(side, {}).items()
    }
    for key in expected.get("equal", []):
        checks["equal." + key] = before[key] == after[key]
    return dict(
        id=case["id"],
        before=before,
        after=after,
        checks=checks,
        passed=bool(checks) and all(checks.values()),
    )


def _witness_summary(records, method):
    return dict(
        exact=sum(r[method]["label"] == r["expected"]["label"] for r in records),
        disagreements=[
            r["id"] for r in records if r[method]["label"] != r["expected"]["label"]
        ],
        flag_mismatches=[
            r["id"]
            for r in records
            if any(
                r[method][k] != r["expected"][k] for k in ("opposition", "agreement")
            )
        ],
        distribution=dict(Counter(r[method]["label"] for r in records)),
    )


def reproduce():
    """Evaluate the installed implementation. Return summary plus per-case traces."""
    scenarios = [
        dict(id=c["id"], split=c["split"], expected=c["expected"], result=_scenario(c))
        for c in cases("phase3")
    ]
    test = [c for c in scenarios if c["split"] == "test"]
    mismatch = [
        c["id"] for c in test if c["expected"]["label"] != c["result"]["classification"]
    ]
    relations = [_relation(c) for c in cases("phase4")]
    states = [
        dict(
            id=c["id"],
            complete=c["complete"],
            possible_labels=c["possible_labels"],
            result=_scenario(c),
        )
        for c in cases("phase5")
    ]
    complete = [c for c in states if c["complete"]]
    confirmations = [
        c
        for c in states
        if c["result"]["classification"] == "confirmed_unresolved_conflict"
    ]
    examples = [dict(witness(c), expected=c["expected"]) for c in cases("phase6")]
    summary = dict(
        phase3=dict(
            total=len(scenarios),
            test=len(test),
            exact=len(test) - len(mismatch),
            disagreements=mismatch,
        ),
        phase4=dict(
            total=len(relations),
            passed=sum(c["passed"] for c in relations),
            failures=[c["id"] for c in relations if not c["passed"]],
        ),
        phase5=dict(
            total=len(states),
            complete=len(complete),
            complete_exact=sum(
                [c["result"]["classification"]] == c["possible_labels"]
                for c in complete
            ),
            unsafe_confirmations=[
                c["id"]
                for c in confirmations
                if c["possible_labels"] != ["confirmed_unresolved_conflict"]
            ],
        ),
        phase6=dict(
            total=len(examples),
            worlds=sum(len(c["worlds"]) for c in examples),
            full=_witness_summary(examples, "full"),
            baseline=_witness_summary(examples, "baseline"),
        ),
    )
    return dict(
        summary=summary,
        results=dict(
            phase3=scenarios, phase4=relations, phase5=states, phase6=examples
        ),
    )
