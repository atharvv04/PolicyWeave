"""Bounded REP/A05 applicability and restricted Content Signals extraction.

This module is not a claim of full REP implementation conformance. Ambiguous
groups, unsupported A05 patterns and unsupported C forms abstain explicitly.
"""
import re
from dataclasses import dataclass, field, replace
from urllib.parse import urlsplit

from .aipref import statement
from .model import Applicability, Context, Evidence, Extraction, Span, Value

CF_VERSION = "cloudflare-policy-2025-09-24/restricted-pilot-v1"
CF_CATEGORIES = ("search", "ai-input", "ai-train")
UNRESERVED = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~"


@dataclass
class Rule:
    name: str
    value: str
    span: Span


@dataclass
class Group:
    agents: list[str] = field(default_factory=list)
    rules: list[Rule] = field(default_factory=list)
    invalid_agents: list[str] = field(default_factory=list)


@dataclass
class Robots:
    groups: list[Group]
    diagnostics: list[str]
    usable: bool = True
    ungrouped: list[Rule] = field(default_factory=list)


def parse_robots(body: bytes, observation_id: str) -> Robots:
    if body.startswith(b"\xef\xbb\xbf") or b"\x00" in body:
        return Robots([], ["unsupported_robots_bom_or_nul"], False)
    try:
        body.decode("utf-8")
    except UnicodeDecodeError:
        return Robots([], ["robots_invalid_utf8"], False)
    groups, ungrouped, diagnostics = [], [], []
    group = None
    offset = 0
    for number, raw in enumerate(body.splitlines(keepends=True), 1):
        value = raw.decode("utf-8").split("#", 1)[0].strip()
        span = Span(observation_id, "body", offset, offset + len(raw), line=number)
        offset += len(raw)
        if not value:
            continue
        if ":" not in value:
            diagnostics.append("ignored_unparseable_line:" + str(number))
            if value.lower().startswith("user-agent"):
                group = Group(invalid_agents=[value])
                groups.append(group)
            continue
        name, val = value.split(":", 1)
        name, val = name.strip().lower(), val.strip()
        if name == "user-agent":
            if group is None or group.rules:
                group = Group()
                groups.append(group)
            if re.fullmatch(r"(?:[A-Za-z_-]+|\*)", val):
                group.agents.append(val.lower())
            else:
                diagnostics.append("isolated_invalid_agent:" + str(number))
                group.invalid_agents.append(val.lower())
        elif name in ("allow", "disallow", "content-usage", "content-signal", "crawl-delay"):
            rule = Rule(name, val, span)
            if group is None:
                ungrouped.append(rule)
            else:
                group.rules.append(rule)
        # Other records do not affect grouping (R §2.2.4).
    return Robots(groups, diagnostics, True, ungrouped)


def ambiguous_groups(doc: Robots, agent: str) -> list[Group]:
    """Recovery restriction, not a normative meaning for malformed identifiers."""
    return [g for g in doc.groups if any(not x or "*" in x or agent.lower() in x.lower()
                                       for x in g.invalid_agents)]


def selected_groups(doc: Robots, agent: str) -> list[Group]:
    exact = [g for g in doc.groups if agent.lower() in g.agents]
    return exact if exact else [g for g in doc.groups if "*" in g.agents]


def encoded_path(path: str, target: bool = False) -> str:
    """R §2.2.2 unreserved decoding and reserved/non-ASCII octet encoding."""
    if re.search(r"%(?![0-9A-Fa-f]{2})", path):
        raise ValueError("invalid_percent_encoding")
    out, i = [], 0
    while i < len(path):
        ch = path[i]
        if ch == "%":
            octet = int(path[i + 1:i + 3], 16)
            out.append(chr(octet) if chr(octet) in UNRESERVED else f"%{octet:02X}")
            i += 3
        else:
            if target and ch in "*$":
                out.append(f"%{ord(ch):02X}")
            elif ord(ch) > 127:
                out.extend(f"%{b:02X}" for b in ch.encode("utf-8"))
            else:
                out.append(ch)
            i += 1
    return "".join(out)


def matches(pattern: str, target: str) -> bool:
    pattern, target = encoded_path(pattern), encoded_path(target, target=True)
    end = pattern.endswith("$")
    if end:
        pattern = pattern[:-1]
    regex = "^" + ".*".join(re.escape(x) for x in pattern.split("*")) + ("$" if end else "")
    return re.search(regex, target) is not None


def url_path(url: str) -> str:
    parsed = urlsplit(url)
    return (parsed.path or "/") + ("?" + parsed.query if parsed.query else "")


def crawl_decision(doc: Robots, agent: str, url: str) -> tuple[bool | None, list[str]]:
    if not doc.usable:
        return None, doc.diagnostics
    if not re.fullmatch(r"[A-Za-z_-]+", agent):
        return None, ["invalid_caller_product_token"]
    target = url_path(url)
    try:
        encoded_path(target, target=True)
    except ValueError:
        return None, ["invalid_target_percent_encoding"]
    if urlsplit(url).path == "/robots.txt":
        return True, ["R9309 §2.2.2: robots.txt implicitly allowed"]
    candidates, uncertain, diagnostics = [], [], []
    if ambiguous_groups(doc, agent):
        return None, ["malformed_agent_may_target_caller"]
    for group in selected_groups(doc, agent):
        for rule in group.rules:
            if rule.name not in ("allow", "disallow") or not rule.value:
                continue
            invalid = (not rule.value.startswith("/") or re.search(r"\s|[\x00-\x1f]", rule.value)
                       or re.search(r"%(?![0-9A-Fa-f]{2})", rule.value)
                       or "$" in rule.value[:-1])
            if invalid:
                # Strict ABNF rejects these records. The extra conservative
                # check asks whether a lenient repair could change this URL.
                prefix = re.split(r"\s|%(?![0-9A-Fa-f]{2})|[\x00-\x1f]", rule.value, maxsplit=1)[0]
                if "$" in prefix[:-1]:
                    prefix = prefix.split("$", 1)[0]
                try:
                    possible = not prefix or matches(prefix, target)
                except ValueError:
                    possible = True
                diagnostics.append(f"invalid_record:{rule.span.line}:{rule.value}")
                if possible:
                    uncertain.append(rule.name == "allow")
                continue
            try:
                if matches(rule.value, target):
                    # Most octets in the normalized pattern; ties choose Allow.
                    candidates.append((len(encoded_path(rule.value).encode("ascii")), rule.name == "allow"))
            except ValueError as exc:
                return None, diagnostics + [str(exc)]
    size = max((n for n, _ in candidates), default=0)
    result = any(allow for n, allow in candidates if n == size) if candidates else True
    if any(allow != result for allow in uncertain):
        return None, diagnostics + ["malformed_rule_could_change_access"]
    return result, diagnostics + [f"R9309 §2.2.2: longest matching rule {size} encoded octets; Allow on tie"]


def extract_aipref(doc: Robots, context: Context) -> Extraction:
    records, diagnostics = [], list(doc.diagnostics)
    identity_missing = not isinstance(context.agent, str) or not context.agent or not context.url
    chosen = selected_groups(doc, context.agent) if not identity_missing else []
    selected = {id(g) for g in chosen}
    ambiguous = {id(g) for g in ambiguous_groups(doc, context.agent)} if not identity_missing else set()
    allowed, trace = crawl_decision(doc, context.agent, context.url) if not identity_missing else (None, ['missing_aipref_attachment_identity'])
    source_origin = (urlsplit(context.source_url).scheme, urlsplit(context.source_url).netloc.lower())
    target_origin = (urlsplit(context.url).scheme, urlsplit(context.url).netloc.lower())
    same_origin = source_origin == target_origin
    diagnostics.extend(trace)
    candidates = []
    for group in doc.groups:
        for rule in group.rules:
            if rule.name != "content-usage":
                continue
            path, raw = "", rule.value
            issues = []
            if raw.startswith("/"):
                parts = re.split(r"[ \t]+", raw, maxsplit=1)
                path = parts[0]
                raw = parts[1] if len(parts) == 2 else ""
                # Pilot supports literal prefixes; wildcard semantics are not invented for A05.
                if "*" in path or "$" in path:
                    issues.append("unsupported_aipref_path_pattern")
            applies = Applicability.APPLIES
            if identity_missing:
                applies = Applicability.UNCERTAIN
                issues.append('missing_aipref_attachment_identity')
            elif same_origin and id(group) in ambiguous:
                applies = Applicability.UNCERTAIN
                issues.append("malformed_agent_may_target_caller")
            elif not same_origin or id(group) not in selected:
                applies = Applicability.INAPPLICABLE
            else:
                try:
                    if path and not matches(path, url_path(context.url)):
                        applies = Applicability.INAPPLICABLE
                except ValueError:
                    issues.append("invalid_percent_encoding")
            ex = statement(raw.encode("utf-8"), context, (rule.span,), "robots", path)
            diagnostics.extend(ex.diagnostics)
            if applies == Applicability.APPLIES and (issues or not doc.usable or allowed is None):
                applies = Applicability.UNCERTAIN
            if allowed is False:
                applies = Applicability.INAPPLICABLE
                issues.append("crawl_disallowed_no_aipref_attachment")
            try:
                size = len(encoded_path(path).encode("ascii")) if not issues else -1
            except ValueError:
                size = -1
                issues.append("invalid_percent_encoding")
                if applies != Applicability.INAPPLICABLE:
                    applies = Applicability.UNCERTAIN
            candidates.append((size, applies, ex.evidence, issues))
    definite = [n for n, app, _, _ in candidates if app == Applicability.APPLIES]
    maximum = max(definite, default=-1)
    for n, app, evidence, issues in candidates:
        if app == Applicability.APPLIES and n < maximum:
            app = Applicability.INAPPLICABLE
            issues = issues + ["less_specific_aipref_path"]
        records.extend(replace(e, applicability=app, uncertainty=e.uncertainty + tuple(issues)) for e in evidence)
    for rule in doc.ungrouped:
        if rule.name == "content-usage":
            ex = statement(rule.value.encode(), context, (rule.span,), "robots")
            records.extend(replace(e, applicability=Applicability.UNCERTAIN,
                                   uncertainty=e.uncertainty + ("ungrouped_content_usage",)) for e in ex.evidence)
    return Extraction(records, diagnostics, bool(records))


def extract_cloudflare(doc: Robots, context: Context) -> Extraction:
    lines = [(g, r) for g in doc.groups for r in g.rules if r.name == "content-signal"]
    lines += [(None, r) for r in doc.ungrouped if r.name == "content-signal"]
    if not lines:
        return Extraction(present=False if doc.usable else None, diagnostics=doc.diagnostics[:])
    issues, records = [], []
    if len(lines) != 1:
        issues.append("unsupported_cf_multiple_declarations")
    for group, rule in lines:
        local = []
        if group is None or group.agents != ["*"]:
            local.append("unsupported_cf_agent_scope")
        parsed = {}
        for part in rule.value.split(","):
            matched = re.fullmatch(r"\s*(search|ai-input|ai-train)\s*=\s*(yes|no)\s*", part)
            if not matched:
                local.append("unsupported_cf_syntax")
                continue
            category, value = matched.groups()
            if category in parsed:
                local.append("unsupported_cf_duplicate_key")
            parsed[category] = Value.ALLOW if value == "yes" else Value.DISALLOW
        issues.extend(local)
        for category, value in parsed.items():
            records.append(Evidence(f"{context.observation_id}:cf:{rule.span.start}:{category}",
                                    "cloudflare", "robots", CF_VERSION, category, value,
                                    context, (rule.span,), rule.value))
        if not parsed:
            records.append(Evidence(f"{context.observation_id}:cf:{rule.span.start}:unsupported",
                                    "cloudflare", "robots", CF_VERSION, "__unsupported__", Value.UNKNOWN,
                                    context, (rule.span,), rule.value))
    if not context.agent or not context.url:
        issues.append('missing_cf_attachment_identity')
    if not doc.usable or (context.agent and ambiguous_groups(doc, context.agent)):
        issues.append("robots_unusable")
    source_origin = (urlsplit(context.source_url).scheme, urlsplit(context.source_url).netloc.lower())
    target_origin = (urlsplit(context.url).scheme, urlsplit(context.url).netloc.lower())
    if source_origin != target_origin:
        issues.append("cf_target_outside_restricted_origin_profile")
    if issues:
        records = [replace(e, applicability=Applicability.UNCERTAIN,
                           uncertainty=tuple(sorted(set(issues)))) for e in records]
    return Extraction(records, sorted(set(issues)), True)
