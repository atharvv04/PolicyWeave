"""Source-reasoned boundaries, not independent annotations or performance data."""
from dataclasses import replace

from policyweave.aipref import extract_http
from policyweave.baselines import category_name_values, raw_opposite_values
from policyweave.model import Classification, Context, Scenario, Value
from policyweave.robots import extract_aipref, extract_cloudflare, parse_robots
from policyweave.semantics import compare

CTX = Context("h", "https://example.test/", "https://example.test/", "ExampleBot",
              "2026-10-24T00:00:00Z", "rep1", "episode1")
TRAINING = Scenario("known-generative-training", "training", generative_model=True,
                    modifies_parameters=True, exclusively_non_generative=False, primary_search=False)


def evidence(a="train-ai=y", c="ai-train=no"):
    a_records = extract_http([("Content-Usage", a)], CTX).evidence
    rctx = replace(CTX, observation_id="r", source_url="https://example.test/robots.txt")
    c_records = extract_cloudflare(parse_robots(("User-agent: *\nContent-Signal: " + c + "\n").encode(), "r"), rctx).evidence
    return a_records + c_records


def test_opposite_declarations_genuinely_shared_training():
    result = compare(evidence(), TRAINING)
    assert result.classification == Classification.CONFIRMED
    assert result.raw_opposition and result.evaluable
    assert result.aipref == Value.ALLOW and result.cloudflare == Value.DISALLOW


def test_missing_scenario_facts_is_potential_not_confirmed():
    result = compare(evidence(), Scenario("unobserved", "training"))
    assert result.classification == Classification.POTENTIAL
    assert not result.evaluable
    assert "generative_model" in result.reasons


def test_exclusively_nongenerative_ranker_is_apparent():
    result = compare(evidence(), replace(TRAINING, generative_model=False, exclusively_non_generative=True))
    assert result.classification == Classification.APPARENT


def test_native_resolution_orthogonal_to_result_class_case10():
    robots = parse_robots(b"User-agent: *\nContent-Usage: train-ai=n\n", "r")
    records = extract_http([("Content-Usage", "train-ai=y")], CTX).evidence
    records += extract_aipref(robots, replace(CTX, observation_id="r")).evidence
    result = compare(records, TRAINING)
    assert result.raw_opposition and result.native_resolved_disagreement
    assert result.aipref == Value.DISALLOW
    assert result.classification == Classification.NO_COMPARABLE
    assert not result.comparable  # Native resolution is an orthogonal flag.


def test_native_resolution_before_cross_comparison():
    records = evidence()
    records += extract_aipref(parse_robots(b"User-agent: *\nContent-Usage: train-ai=n\n", "r2"),
                             replace(CTX, observation_id="r2")).evidence
    result = compare(records, TRAINING)
    assert result.native_resolved_disagreement
    assert result.classification == Classification.NONE
    assert category_name_values(records) is True  # deliberately false-positive comparator


def test_different_activities_apparent_and_raw_baseline_overcalls():
    records = evidence("train-ai=n", "search=yes")
    result = compare(records, TRAINING)
    # No training pair exists. Raw opposition still exposes the naive overcall,
    # but does not assign a scenario class to an unrelated search declaration.
    assert result.classification == Classification.NO_COMPARABLE
    assert raw_opposite_values(records) is True
    assert category_name_values(records) is False


def test_representation_mismatch():
    records = evidence()
    records[-1] = replace(records[-1], context=replace(records[-1].context, representation="different"))
    result = compare(records, TRAINING)
    assert result.classification == Classification.APPARENT
    assert not result.evaluable


def test_missing_representation_is_indeterminate():
    records = evidence()
    records[-1] = replace(records[-1], context=replace(records[-1].context, representation=None))
    assert compare(records, TRAINING).classification == Classification.INDETERMINATE


def test_collection_failure_indeterminate():
    assert compare([], TRAINING, ("robots_timeout",)).classification == Classification.INDETERMINATE


def test_wrong_type_is_unknown_not_opposition_case16():
    result = compare(evidence('train-ai="n"', "ai-train=yes"), TRAINING)
    assert result.classification == Classification.NO_COMPARABLE
    assert not result.raw_opposition and not result.evaluable


def test_search_override_selects_search_not_train_ai():
    search = Scenario("linked-search", "search", primary_search=True, links_to_source=True,
                      relevance_excerpts=True, generated_summaries=False,
                      exclusive_search_use=True, internal_model_processing=False)
    result = compare(evidence("search=y, train-ai=n", "search=yes"), search)
    assert result.aipref == Value.ALLOW
    # The selected search values agree; irrelevant train-ai=n is diagnostic only.
    assert result.classification == Classification.NONE
    assert any("overrides" in x for x in result.trace)


def test_no_cloudflare_search_override_invented_for_internal_training():
    search = Scenario("search-internal-training", "training", generative_model=True,
                      modifies_parameters=True, exclusively_non_generative=False,
                      primary_search=True, links_to_source=True, relevance_excerpts=True,
                      generated_summaries=False, exclusive_search_use=True, internal_model_processing=True)
    result = compare(evidence("search=y, train-ai=n", "ai-train=no"), search)
    assert result.aipref == Value.ALLOW  # native search choice still explained
    assert result.classification == Classification.INDETERMINATE


def test_user_url_reference_semantic_ambiguity():
    scenario = Scenario("url-input", "inference", user_url_reference=True)
    assert compare(evidence("ai-use=n", "ai-input=yes"), scenario).classification == Classification.INDETERMINATE


def test_supported_inference_shared_witness_and_direct_upload_separation():
    scenario = Scenario("service-input", "inference", generative_model=True,
                        modifies_parameters=False, direct_user_input=False, primary_search=False)
    records = evidence("ai-use=n", "ai-input=yes")
    assert compare(records, scenario).classification == Classification.CONFIRMED
    assert compare(records, replace(scenario, direct_user_input=True)).classification == Classification.APPARENT


def test_inference_cannot_skip_unobserved_search_exception():
    scenario = Scenario("possible-search-input", "inference", generative_model=True,
                        modifies_parameters=False, direct_user_input=False, primary_search=True)
    assert compare(evidence("ai-use=n", "ai-input=yes"), scenario).classification == Classification.POTENTIAL


def test_unsupported_cloudflare_never_becomes_negative():
    result = compare(evidence(c="ai-train=no, use=reference"), TRAINING)
    assert result.classification == Classification.INDETERMINATE


def test_cf_training_input_ambiguity_is_not_proved_different_activity():
    result = compare(evidence("train-ai=y", "ai-input=no"), TRAINING)
    assert result.classification == Classification.INDETERMINATE


def test_unsupported_cf_form_not_ignored_for_other_category():
    result = compare(evidence("train-ai=n", "search=yes, use=reference"), TRAINING)
    assert result.classification == Classification.INDETERMINATE


def test_observation_time_alignment_not_assumed_from_episode_string():
    records = evidence()
    records[-1] = replace(records[-1], context=replace(records[-1].context, observed_at="2026-10-24T01:00:00Z"))
    assert compare(records, TRAINING).classification == Classification.INDETERMINATE
