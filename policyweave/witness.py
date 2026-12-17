"""Finite comparison of the packaged PW-W6-v1 examples.

Derived from the frozen Phase 6 evaluator. Both methods share native resolution
and inputs. Completeness is a supplied premise for the listed domain only.
"""

from dataclasses import asdict, replace
from policyweave.model import Context, Scenario, Applicability, Value
from policyweave.aipref import extract_http
from policyweave.robots import parse_robots, extract_aipref, extract_cloudflare
from policyweave.semantics import compare
from policyweave.protocol_baseline import protocol_aware
from policyweave.baselines import raw_opposite_values, category_name_values

from urllib.parse import urljoin


def extract(case, world):
    query = {**case["context"], **world["context"]}
    rows = []
    for i, d in enumerate(case["declarations"]):
        ctx = {**query, **d.get("context", {})}
        url = ctx["url"] or case["context"]["url"]
        source = d.get("source_url") or (
            d.get("binding", {}).get("url", url)
            if d["kind"] == "aipref_http"
            else urljoin(url, "/robots.txt")
        )
        context = Context(case["id"] + ":" + str(i), source, **ctx)
        if d["kind"] == "aipref_http":
            ex = extract_http(d["headers"], context)
            binding = d.get("binding", {})
            missing = any(ctx[k] is None for k in binding)
            different = any(ctx[k] != v for k, v in binding.items())
            if case.get("suite") == "phase5" and missing:
                ex.evidence = [
                    replace(
                        e,
                        applicability=Applicability.UNCERTAIN,
                        uncertainty=e.uncertainty
                        + ("explicit_fixed_HTTP_binding_adapter",),
                    )
                    for e in ex.evidence
                ]
            elif missing or different:
                ex.evidence = [
                    replace(
                        e,
                        applicability=(
                            Applicability.UNCERTAIN
                            if missing
                            else Applicability.INAPPLICABLE
                        ),
                        uncertainty=(
                            e.uncertainty + ("missing_fixed_HTTP_binding_identity",)
                            if missing
                            else e.uncertainty
                        ),
                    )
                    for e in ex.evidence
                ]
        elif d["kind"] in ("aipref_robots", "cloudflare_robots"):
            doc = parse_robots(d["body"].encode(), context.observation_id)
            ex = (
                extract_aipref if d["kind"] == "aipref_robots" else extract_cloudflare
            )(doc, context)
        else:
            raise ValueError("Unknown declaration type")
        rows.extend(ex.evidence)
    return rows, Scenario(case["id"], **world["scenario"])


def all3(values):
    return False if False in values else None if None in values else True


def eligible(s, axis):
    """Independent elementary source predicates, not the full category selector."""
    search = all3(
        [
            s.primary_search,
            s.links_to_source,
            s.relevance_excerpts,
            None if s.generated_summaries is None else not s.generated_summaries,
            s.exclusive_search_use,
        ]
    )
    if search is True and (
        s.operation != "search" or s.internal_model_processing is not False
    ):
        return None
    if axis == "search":
        if s.operation != "search":
            return False
        return search if s.internal_model_processing is False else None
    if axis == "train-ai":
        if s.operation != "training":
            return False
        activity = all3(
            [
                s.generative_model,
                s.modifies_parameters,
                (
                    None
                    if s.exclusively_non_generative is None
                    else not s.exclusively_non_generative
                ),
            ]
        )
    else:
        if s.operation != "inference":
            return False
        if s.user_url_reference:
            return None
        activity = all3(
            [
                s.generative_model,
                None if s.modifies_parameters is None else not s.modifies_parameters,
                None if s.direct_user_input is None else not s.direct_user_input,
            ]
        )
    if activity is False:
        return False
    return activity if search is False else None


def no_native_attachment(rows, axis):
    # A known observed statement is provably outside the query binding/group.
    native = [
        e
        for e in rows
        if e.mechanism == "aipref" and e.category == axis and e.value != Value.UNKNOWN
    ]
    return bool(native) and all(
        e.applicability == Applicability.INAPPLICABLE for e in native
    )


def baseline_world(rows, s, axes):
    native = protocol_aware(rows)
    out = []
    for axis in axes:
        meaning = eligible(s, axis)
        p = next(a for a in native["axes"] if a["axis"] == axis)
        if meaning is False or no_native_attachment(rows, axis):
            state = "disjoint"
        elif meaning is None:
            state = "unknown"
        elif p["status"] == "label_opposition":
            state = "oppose"
        elif p["status"] == "no_disagreement_established":
            state = "agree"
        elif p["status"] == "apparent_conflict":
            state = "disjoint"
        else:
            state = "unknown"
        out.append(dict(axis=axis, state=state, native=p))
    return out


def full_world(rows, s, axes):
    r = compare(rows, s)
    axis = r.candidate_categories[0]
    if r.classification == "indeterminate_interpretation":
        state = "unknown"
    elif axis not in axes:
        state = "disjoint"
    elif r.classification == "confirmed_unresolved_conflict":
        state = "oppose"
    elif r.classification == "no_disagreement_established" and r.evaluable:
        state = "agree"
    elif r.classification == "apparent_conflict" or no_native_attachment(rows, axis):
        state = "disjoint"
    else:
        state = "unknown"
    return dict(state=state, result=asdict(r))


def aggregate(states, complete):
    oppose = [i for i, s in enumerate(states) if s == "oppose"]
    agree = [i for i, s in enumerate(states) if s == "agree"]
    uncertain = not complete or "unknown" in states
    label = "A" if oppose else "D" if uncertain else "B" if agree else "C"
    return dict(
        label=label,
        opposition=bool(oppose),
        agreement=bool(agree),
        opposing_world_indices=oppose,
        agreeing_world_indices=agree,
        unresolved_regions=uncertain,
    )


def witness(case):
    """Evaluate a PW-W6-v1 fixture, without reading its expected answer."""
    if (
        not case["worlds"]
        or not case["pairs"]
        or not set(case["pairs"]) <= {"train-ai", "ai-use", "search"}
    ):
        raise ValueError("Expected a nonempty domain and supported W6 axes")
    worlds = []
    for world in case["worlds"]:
        rows, scenario = extract(case, world)
        full = full_world(rows, scenario, case["pairs"])
        baseline = baseline_world(rows, scenario, case["pairs"])
        states = {a["state"] for a in baseline}
        bstate = next(
            s for s in ("oppose", "unknown", "agree", "disjoint") if s in states
        )
        worlds.append(
            dict(
                input=world,
                full=full,
                baseline=baseline,
                baseline_state=bstate,
                evidence=[asdict(e) for e in rows],
                raw_opposition=raw_opposite_values(rows),
                category_opposition=category_name_values(rows),
                old_protocol=protocol_aware(rows),
            )
        )
    return dict(
        id=case["id"],
        worlds=worlds,
        full=aggregate([w["full"]["state"] for w in worlds], case["domain_complete"]),
        baseline=aggregate(
            [w["baseline_state"] for w in worlds], case["domain_complete"]
        ),
    )
