"""Specification-derived fixtures, not an empirical gold benchmark.

Sources: RFC 9651 §§3.2, 3.3, 4.2.2; V08 §§6.4–6.5.2; A05 §2.
"""
import pytest

from policyweave.aipref import extract_http, parse_preferences
from policyweave.model import Context, Value

CTX = Context("http1", "https://example.test/a", "https://example.test/a",
              "PolicyWeaveResearch", "2026-10-24T00:00:00Z", "rep1", "episode1")


@pytest.mark.parametrize("raw, expected", [
    (b"train-ai=y", Value.ALLOW), (b"train-ai=n", Value.DISALLOW),
    (b'train-ai="n"', Value.UNKNOWN), (b"train-ai=?0", Value.UNKNOWN),
    (b"train-ai", Value.UNKNOWN), (b"train-ai=1", Value.UNKNOWN),
    (b"train-ai=1.5", Value.UNKNOWN), (b"train-ai=:eQ==:", Value.UNKNOWN),
    (b"train-ai=(y)", Value.UNKNOWN), (b"train-ai=Y", Value.UNKNOWN),
    (b"train-ai=yes", Value.UNKNOWN), (b"train-ai=@123", Value.UNKNOWN),
    (b'train-ai=%"hello"', Value.UNKNOWN), (b"", Value.UNKNOWN),
    (b"search=y", Value.UNKNOWN), (b"train-ai=y;scope=n", Value.ALLOW),
    (b"train-ai=y, train-ai=n", Value.DISALLOW),
    (b"train-ai=n, train-ai=y", Value.ALLOW),
    (b"train-ai=y, train-ai", Value.UNKNOWN),
])
def test_typed_preferences(raw, expected):
    assert parse_preferences(raw)[0]["train-ai"] == expected


@pytest.mark.parametrize("raw", [b"Train-AI=n", b"train-ai=", b"train-ai=y,", b"train-ai=\xff", b"train-ai=y garbage"])
def test_failed_dictionary_is_unknown_with_diagnostic(raw):
    values, _, diagnostics = parse_preferences(raw)
    assert set(values.values()) == {Value.UNKNOWN}
    assert any(d.startswith("sf_parse_failure") for d in diagnostics)


def test_unknown_extensions_ignored_and_parameters_retained():
    values, params, diagnostics = parse_preferences(b"train-ai=y;p=42, future=n")
    assert values["train-ai"] == Value.ALLOW
    assert params["train-ai"]["p"] == "42"
    assert "ignored_extension:future" in diagnostics


def test_duplicate_callback_and_last_parameters():
    values, params, diagnostics = parse_preferences(b"train-ai;allow=n, train-ai=y")
    assert values["train-ai"] == Value.ALLOW
    assert params["train-ai"] == {}
    assert any(x.startswith("duplicate_key:") for x in diagnostics)


def test_multiple_http_lines_follow_wire_order_last_key_not_deny_wins():
    ex = extract_http([("Content-Usage", "train-ai=n"), ("CONTENT-USAGE", "train-ai=y, ai-use=n")], CTX)
    assert {e.category: e.value for e in ex.evidence} == {
        "train-ai": Value.ALLOW, "ai-use": Value.DISALLOW, "search": Value.UNKNOWN}
    assert len(ex.evidence[0].spans) == 2
    assert [s.header_index for s in ex.evidence[0].spans] == [0, 1]


def test_field_members_cannot_be_split_across_lines():
    ex = extract_http([("Content-Usage", "train-ai="), ("Content-Usage", "y")], CTX)
    assert all(e.value == Value.UNKNOWN for e in ex.evidence)
    assert any(x.startswith("sf_parse_failure") for x in ex.diagnostics)


def test_absent_header_is_not_collection_failure():
    assert extract_http([], CTX).present is False
    ex = extract_http([], CTX, "timeout")
    assert ex.present is None
    assert all(e.value == Value.UNKNOWN for e in ex.evidence)
    assert all(e.uncertainty == ("collection_failure:timeout",) for e in ex.evidence)
