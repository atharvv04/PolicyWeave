"""Expected results follow category relevance, V08 §5.1 and A05 representation scope."""
from dataclasses import replace
import pytest
from policyweave.aipref import extract_http
from policyweave.model import Applicability, Classification, Value
from policyweave.semantics import compare
from tests.conformance.test_semantics import CTX, TRAINING, evidence


@pytest.mark.parametrize("field,value", [("url", "https://other.test/"), ("agent", "OtherBot"),
                                        ("representation", "unrelated"), ("episode", "another-episode"),
                                        ("observed_at", "2000-01-01T00:00:00Z")])
def test_unrelated_category_cannot_contaminate_confirmed_pair(field, value):
    records = evidence()
    ctx = replace(CTX, observation_id="unrelated", **{field: value})
    records += extract_http([("Content-Usage", "ai-use=n")], ctx).evidence
    result = compare(records, TRAINING)
    assert result.classification == Classification.CONFIRMED
    assert result.raw_opposition
    assert not any("unrelated" in x for x in result.relevant_evidence_ids)


def test_unrelated_opposition_cannot_turn_agreement_into_apparent():
    records = evidence("train-ai=y", "ai-train=yes")
    records += extract_http([("Content-Usage", "ai-use=n")], replace(CTX, observation_id="other", representation="other")).evidence
    result = compare(records, TRAINING)
    assert result.raw_opposition
    assert result.classification == Classification.NONE
    assert result.comparable


def test_relevant_uncertain_record_not_dropped_to_force_confirmation():
    records = evidence()
    records[0] = replace(records[0], applicability=Applicability.UNCERTAIN)
    assert compare(records, TRAINING).classification == Classification.INDETERMINATE


def test_relevant_different_representation_prevents_comparison():
    records = evidence()
    records[-1] = replace(records[-1], context=replace(records[-1].context, representation="other"))
    assert compare(records, TRAINING).classification == Classification.APPARENT


def test_missing_policies_are_not_validated_agreement():
    result = compare([], TRAINING)
    assert result.classification == Classification.NO_COMPARABLE
    assert not result.comparable and not result.evaluable


def test_disallowed_attachment_has_no_effect_on_native_resolution():
    records = evidence("train-ai=y", "ai-train=yes")
    extra = replace(records[0], id="blocked", value=Value.DISALLOW,
                    applicability=Applicability.INAPPLICABLE,
                    uncertainty=("crawl_disallowed_no_aipref_attachment",))
    result = compare(records + [extra], TRAINING)
    assert result.classification == Classification.NONE
    assert not result.native_resolved_disagreement
