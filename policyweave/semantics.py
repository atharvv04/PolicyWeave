"""Conservative scenario comparison, with no cross-mechanism precedence."""
from datetime import datetime
from .model import (Applicability, Classification, Evidence, Resolution, Result,
                    Scenario, Value)


def raw_opposition(evidence: list[Evidence]) -> bool:
    return {Value.ALLOW, Value.DISALLOW}.issubset({e.value for e in evidence})


def category_opposition(evidence: list[Evidence]) -> dict[str, bool]:
    """Raw mapped-category diagnostic, ignoring scope/native resolution.

    Aliases are conditional comparison candidates, never equivalence claims.
    Includes inapplicable groups and native-only opposition; NOT a conflict.
    """
    return {a: raw_opposition([e for e in evidence if
            (e.mechanism == 'aipref' and e.category == a) or
            (e.mechanism == 'cloudflare' and e.category == c)])
            for a,c in [('train-ai','ai-train'),('ai-use','ai-input'),('search','search')]}


def can_affect(e: Evidence) -> bool:
    """Absent/wrong-typed native unknown is neutral; uncertain provenance is not."""
    return (e.value != Value.UNKNOWN or e.applicability == Applicability.UNCERTAIN
            or any(x.startswith(("sf_parse_failure", "collection_failure")) for x in e.uncertainty))


def resolve_aipref(evidence: list[Evidence], category: str) -> Resolution:
    candidates = [e for e in evidence if e.mechanism == "aipref" and e.category == category
                  and e.applicability != Applicability.INAPPLICABLE and can_affect(e)]
    applicable = [e for e in candidates if e.applicability == Applicability.APPLIES]
    uncertain = [e.id for e in candidates if e.applicability == Applicability.UNCERTAIN
                 or any(x.startswith(("sf_parse_failure", "collection_failure")) for x in e.uncertainty)]
    if uncertain:
        return Resolution(category, Value.UNKNOWN, False, [e.id for e in candidates],
                          ["Abstain: uncertain applicability or collection/parser failure"], uncertain)
    if any(not getattr(e.context, k) for e in applicable
           for k in ('url', 'agent', 'representation', 'episode', 'observed_at')):
        return Resolution(category, Value.UNKNOWN, False, [e.id for e in candidates],
                          ['Abstain: missing native context identity'], ['missing_native_context'])
    # Callers must not silently aggregate different representation/agent/episode contexts.
    identities = {(e.context.url, e.context.agent.lower(), e.context.representation, e.context.episode)
                  for e in applicable}
    if len(identities) > 1:
        return Resolution(category, Value.UNKNOWN, False, [e.id for e in candidates],
                          ["Abstain: unaligned native statements"], ["native_context_mismatch"])
    values = {e.value for e in applicable}
    result = (Value.DISALLOW if Value.DISALLOW in values else
              Value.ALLOW if Value.ALLOW in values else Value.UNKNOWN)
    opposed = Value.ALLOW in values and Value.DISALLOW in values
    return Resolution(category, result, opposed, [e.id for e in applicable],
                      ["V08 §5.1: disallow > allow > unknown, only within AIPREF",
                       "Inputs: " + ", ".join(e.id + "=" + e.value for e in applicable),
                       f"{category}: {len(applicable)} applicable statements => {result}"])


def _category(s: Scenario) -> tuple[str, str, str, list[str], list[str]]:
    """Return A key, C key, status, reasons and trace; supplied facts are three-valued."""
    trace = []
    search_facts = {"primary_search": s.primary_search, "links_to_source": s.links_to_source,
                    "relevance_excerpts": s.relevance_excerpts,
                    "no_generated_summaries": None if s.generated_summaries is None else not s.generated_summaries,
                    "exclusive_search_use": s.exclusive_search_use}
    qualifying_search = all(v is True for v in search_facts.values())
    if qualifying_search:
        trace.append("V08 §4.3: qualifying search overrides overlapping training/use categories")
        if s.operation != "search" or s.internal_model_processing is not False:
            return "search", "search", "unsupported", ["cf_internal_search_processing_not_resolved"], trace
        return "search", "search", "known", [], trace
    if s.operation == "search":
        if any(v is False for v in search_facts.values()):
            return "search", "search", "distinct", ["not_qualifying_search"], trace
        missing = [k for k, v in search_facts.items() if v is None]
        if s.internal_model_processing is not False:
            missing.append("no_internal_model_processing")
        return "search", "search", "missing", missing, trace
    if s.operation == "training":
        facts = {"generative_model": s.generative_model, "modifies_parameters": s.modifies_parameters,
                 "not_exclusively_non_generative": None if s.exclusively_non_generative is None else not s.exclusively_non_generative}
        if any(v is False for v in facts.values()):
            return "train-ai", "ai-train", "distinct", ["outside_V08_generative_training"], trace
        missing = [k for k, v in facts.items() if v is None]
        # V08 section 4.3 is conjunctive: any known failed requirement
        # establishes non-qualification even when primary purpose is search.
        if not any(v is False for v in search_facts.values()):
            missing.append("outside_qualifying_search")
        return "train-ai", "ai-train", "missing" if missing else "known", missing, trace
    if s.operation == "inference":
        if s.user_url_reference:
            return "ai-use", "ai-input", "unsupported", ["V08_issue249_direct_URL_reference"], trace
        if s.generative_model is False or s.direct_user_input is True or s.modifies_parameters is True:
            return "ai-use", "ai-input", "distinct", ["outside_V08_ai_use"], trace
        facts = {"generative_model": s.generative_model,
                 "not_direct_user_input": None if s.direct_user_input is None else not s.direct_user_input,
                 "not_training": None if s.modifies_parameters is None else not s.modifies_parameters}
        missing = [k for k, v in facts.items() if v is None]
        if not any(v is False for v in search_facts.values()):
            missing.append("outside_qualifying_search")
        return "ai-use", "ai-input", "missing" if missing else "known", missing, trace
    return "", "", "unsupported", ["unsupported_scenario_operation"], trace


def compare(evidence: list[Evidence], scenario: Scenario,
            collection_issues: tuple[str, ...] = ()) -> Result:
    """Select semantic relevance before alignment. Raw opposition is global only."""
    result = Result(scenario.id, raw_opposition(evidence), False,
                    Classification.NO_COMPARABLE, False,
                    evidence_ids=[e.id for e in evidence])
    akey, ckey, status, reasons, trace = _category(scenario)
    result.candidate_categories = [akey, ckey]
    result.category_raw_opposition = category_opposition(evidence)
    result.scenario_category_opposition = result.category_raw_opposition.get(akey, False)
    result.reasons = reasons[:]
    result.trace = trace + ["Select scenario-relevant categories before context alignment"]
    # Unknown CF syntax can affect any category under this restricted profile;
    # known declarations for unrelated categories cannot.
    relevant = [e for e in evidence if
                (e.mechanism == "aipref" and e.category == akey) or
                (e.mechanism == "cloudflare" and (e.category in (ckey, "__unsupported__") or
                 any(x in ("unsupported_cf_syntax", "unsupported_cf_multiple_declarations") for x in e.uncertainty)))]
    # The input/training mapping and internal search interactions are unsettled,
    # not proven distinct. Preserve evidence capable of changing those cases.
    av = {e.value for e in relevant if e.mechanism == "aipref" and e.applicability != Applicability.INAPPLICABLE}
    known_cf_pair = any(e.mechanism == 'cloudflare' and e.category == ckey
                        and e.value != Value.UNKNOWN and e.applicability == Applicability.APPLIES
                        for e in relevant)
    extra = [e for e in evidence if e.mechanism == "cloudflare" and
             ((status == "unsupported" and scenario.primary_search is True) or
              (not known_cf_pair and akey == "train-ai" and e.category == "ai-input" and
               any({e.value, v} == {Value.ALLOW, Value.DISALLOW} for v in av)))]
    relevant = list({e.id: e for e in relevant + extra}.values())
    affecting = [e for e in relevant if can_affect(e) and e.applicability != Applicability.INAPPLICABLE]
    result.relevant_evidence_ids = [e.id for e in affecting]
    a = resolve_aipref(relevant, akey)
    result.aipref = a.value
    result.native_resolved_disagreement = a.native_resolved_disagreement
    result.trace.extend(a.trace)
    if collection_issues:
        result.classification = Classification.INDETERMINATE
        result.reasons.extend(collection_issues)
        return result
    if status == "unsupported" or a.uncertainty or any(e.applicability == Applicability.UNCERTAIN for e in affecting):
        result.classification = Classification.INDETERMINATE
        result.reasons.append("unsupported_or_uncertain_scenario_evidence")
        return result
    if any(not getattr(e.context, k) for e in affecting
           for k in ('url', 'agent', 'representation', 'episode', 'observed_at')):
        result.classification = Classification.INDETERMINATE
        result.reasons.append('missing_relevant_context_identity')
        return result
    for field in ("url", "agent", "representation"):
        values = {getattr(e.context, field) for e in affecting}
        if field == "agent":
            values = {v.lower() for v in values}
        if len(values) > 1:
            result.classification = Classification.APPARENT if raw_opposition(affecting) else Classification.INDETERMINATE
            result.reasons.append("relevant_" + field + "_mismatch")
            return result
    if len({e.context.episode for e in affecting}) > 1 or any(
            e.context.episode is None or e.context.representation is None for e in affecting):
        result.classification = Classification.INDETERMINATE
        result.reasons.append("missing_or_unaligned_relevant_representation_episode")
        return result
    try:
        times = [datetime.fromisoformat(e.context.observed_at) for e in affecting]
        if any(t.tzinfo is None for t in times) or (times and (max(times) - min(times)).total_seconds() > 300):
            raise ValueError("unaligned_time")
    except (ValueError, TypeError):
        result.classification = Classification.INDETERMINATE
        result.reasons.append("invalid_or_unaligned_relevant_observation_time")
        return result
    if status == "distinct":
        if raw_opposition([e for e in relevant if can_affect(e)]):
            result.classification = Classification.APPARENT
        return result
    if extra:
        result.classification = Classification.INDETERMINATE
        result.reasons.append("unsettled_cross_category_mapping")
        return result
    cf = [e for e in affecting if e.mechanism == "cloudflare" and e.category == ckey]
    if len(cf) > 1:
        result.classification = Classification.INDETERMINATE
        result.reasons.append("cf_multiple_effective_statements")
        return result
    result.cloudflare = cf[0].value if cf else Value.UNKNOWN
    result.comparable = Value.UNKNOWN not in (result.aipref, result.cloudflare)
    if not result.comparable:
        # This result concerns the selected actor/resource. Discarded native
        # groups/path statements do not create a candidate for that query.
        # Known separation of active candidates is handled above, separately.
        result.reasons.append("no_known_cross_mechanism_category_pair")
        return result
    opposite = {result.aipref, result.cloudflare} == {Value.ALLOW, Value.DISALLOW}
    result.evaluable = status == "known"
    if opposite:
        result.classification = Classification.CONFIRMED if result.evaluable else Classification.POTENTIAL
        result.trace.append("Cross-mechanism opposition retained without precedence")
    else:
        result.classification = Classification.NONE
    return result
