"""RFC 9309 §§2.2.1–2.2.3, A05 §3; restricted C profile tests."""
from dataclasses import replace

import pytest

from policyweave.model import Applicability, Context, Value
from policyweave.robots import (crawl_decision, extract_aipref, extract_cloudflare,
                               matches, parse_robots)
from policyweave.semantics import resolve_aipref

CTX = Context("robots1", "https://example.test/robots.txt", "https://example.test/docs/x",
              "ExampleBot", "2026-10-24T00:00:00Z", "rep1", "episode1")


def parse(text):
    return parse_robots(text.encode("utf-8"), "robots1")


def test_agent_specific_groups_combined_no_wildcard_inheritance():
    doc = parse("User-agent: *\nDisallow: /\nContent-Usage: train-ai=n\n"
                "User-agent: examplebot\nAllow: /\nContent-Usage: train-ai=y\n"
                "User-agent: EXAMPLEBOT\nContent-Usage: ai-use=n\n")
    assert crawl_decision(doc, CTX.agent, CTX.url)[0] is True
    ex = extract_aipref(doc, CTX)
    assert resolve_aipref(ex.evidence, "train-ai").value == Value.ALLOW
    assert resolve_aipref(ex.evidence, "ai-use").value == Value.DISALLOW
    assert crawl_decision(doc, "OtherBot", CTX.url)[0] is False


def test_longest_aipref_statement_not_categorywise_inheritance():
    doc = parse("User-agent: *\nAllow: /\nContent-Usage: train-ai=n, ai-use=n\n"
                "Content-Usage: /docs/ train-ai=y\n")
    ex = extract_aipref(doc, CTX)
    assert resolve_aipref(ex.evidence, "train-ai").value == Value.ALLOW
    assert resolve_aipref(ex.evidence, "ai-use").value == Value.UNKNOWN


def test_identical_path_statements_native_deny_combination():
    ex = extract_aipref(parse("User-agent: *\nContent-Usage: /docs/ train-ai=y\n"
                             "Content-Usage: /docs/ train-ai=n\n"), CTX)
    resolved = resolve_aipref(ex.evidence, "train-ai")
    assert resolved.value == Value.DISALLOW
    assert resolved.native_resolved_disagreement is True
    assert any("§5.1" in t for t in resolved.trace)


def test_disallowed_path_no_usage_preference():
    ex = extract_aipref(parse("User-agent: *\nDisallow: /docs/\nContent-Usage: train-ai=y\n"), CTX)
    assert all(e.applicability == Applicability.INAPPLICABLE for e in ex.evidence)
    assert resolve_aipref(ex.evidence, "train-ai").value == Value.UNKNOWN


def test_allow_on_equal_access_path_and_more_specific_disallow():
    doc = parse("User-agent: *\nAllow: /docs/\nDisallow: /docs/\nDisallow: /docs/private\n")
    assert crawl_decision(doc, CTX.agent, CTX.url)[0] is True
    assert crawl_decision(doc, CTX.agent, "https://example.test/docs/private")[0] is False


@pytest.mark.parametrize("pattern,target,expected", [
    ("/a%62", "/ab/x", True), ("/a%2F", "/a/", False),
    ("/café", "/caf%C3%A9", True), ("/*.pdf$", "/a.pdf", True),
    ("/*.pdf$", "/a.pdf?x=1", False), ("/A", "/a", False),
])
def test_path_octets_and_supported_rep_wildcards(pattern, target, expected):
    assert matches(pattern, target) is expected


def test_raw_body_spans_are_byte_offsets_with_nonascii_comment():
    raw = "# café\nUser-agent: *\nContent-Usage: train-ai=n\n".encode()
    ex = extract_aipref(parse_robots(raw, "r"), replace(CTX, observation_id="r"))
    span = ex.evidence[0].spans[0]
    assert raw[span.start:span.end] == b"Content-Usage: train-ai=n\n"
    assert span.line == 3


@pytest.mark.parametrize("content", [
    "Content-Signal: ai-train=no,ai-train=yes\n",
    "Content-Signal: /docs/ ai-train=no\n",
    "Content-Signal: ai-train=maybe\n",
    "Content-Signal: use=reference\n",
    "Content-Signal: ai-train=no\nContent-Signal: search=yes\n",
])
def test_unsupported_cloudflare_abstains(content):
    ex = extract_cloudflare(parse("User-agent: *\n" + content), CTX)
    assert ex.present is True
    assert ex.diagnostics
    assert all(e.applicability == Applicability.UNCERTAIN for e in ex.evidence)


def test_cloudflare_specific_agent_not_invented():
    ex = extract_cloudflare(parse("User-agent: ExampleBot\nContent-Signal: ai-train=no\n"), CTX)
    assert "unsupported_cf_agent_scope" in ex.diagnostics


def test_unambiguous_cloudflare_with_other_rep_bot_groups():
    doc = parse("User-agent: *\nContent-Signal: search=yes, ai-train=no\nAllow: /\n"
                "User-agent: BadBot\nDisallow: /\n")
    ex = extract_cloudflare(doc, CTX)
    assert not ex.diagnostics
    assert {e.category: e.value for e in ex.evidence} == {"search": Value.ALLOW, "ai-train": Value.DISALLOW}
    assert all(e.applicability == Applicability.APPLIES for e in ex.evidence)


def test_comment_only_not_declaration():
    assert extract_cloudflare(parse("# Content-Signal: ai-train=no\nUser-agent: *\nAllow: /\n"), CTX).present is False


def test_unknown_rep_record_does_not_terminate_group():
    doc = parse("User-agent: *\nSitemap: https://example.test/map.xml\nDisallow: /docs/\n")
    assert crawl_decision(doc, CTX.agent, CTX.url)[0] is False


def test_unsupported_aipref_glob_and_ungrouped_abstain():
    for text in ["User-agent: *\nContent-Usage: /* train-ai=n\n", "Content-Usage: train-ai=n\n"]:
        ex = extract_aipref(parse(text), CTX)
        assert resolve_aipref(ex.evidence, "train-ai").value == Value.UNKNOWN
        assert any(e.applicability == Applicability.UNCERTAIN for e in ex.evidence)


def test_cross_origin_scope_not_inferred():
    ctx = replace(CTX, url="https://elsewhere.test/docs/x")
    doc = parse("User-agent: *\nContent-Usage: train-ai=y\nContent-Signal: ai-train=no\n")
    assert all(e.applicability == Applicability.INAPPLICABLE for e in extract_aipref(doc, ctx).evidence)
    assert all(e.applicability == Applicability.UNCERTAIN for e in extract_cloudflare(doc, ctx).evidence)


def test_invalid_path_in_unselected_group_does_not_crash():
    doc = parse("User-agent: *\nContent-Usage: train-ai=y\n"
                "User-agent: OtherBot\nContent-Usage: /invalid% train-ai=n\n")
    assert resolve_aipref(extract_aipref(doc, CTX).evidence, "train-ai").value == Value.ALLOW
