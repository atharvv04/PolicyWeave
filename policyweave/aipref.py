"""RFC 9651 library-backed parsing; experimental A05/V08 semantics only."""
from dataclasses import replace

import http_sf

from .model import Applicability, Context, Evidence, Extraction, Span, Value

PROFILE = "experimental-attach05-vocab08"
CATEGORIES = ("train-ai", "ai-use", "search")


def parse_preferences(raw: bytes) -> tuple[dict[str, Value], dict, list[str]]:
    """V08 §§6.4–6.5.2. The library, not a custom tokenizer, owns SF syntax."""
    diagnostics = []
    try:
        parsed = http_sf.parse(raw, tltype="dictionary",
                               on_duplicate_key=lambda *args: diagnostics.append("duplicate_key:" + ":".join(args)))
    except (ValueError, http_sf.StructuredFieldError) as exc:
        return dict.fromkeys(CATEGORIES, Value.UNKNOWN), {}, ["sf_parse_failure:" + type(exc).__name__]
    values, parameters = {}, {}
    for category in CATEGORIES:
        item = parsed.get(category)
        values[category] = Value.UNKNOWN
        if item is None:
            diagnostics.append("category_absent:" + category)
            continue
        bare, params = item
        parameters[category] = {k: repr(v) for k, v in params.items()}
        if isinstance(bare, http_sf.Token) and str(bare) in ("y", "n"):
            values[category] = Value.ALLOW if str(bare) == "y" else Value.DISALLOW
        else:
            diagnostics.append("unknown_value:" + category)
    diagnostics.extend("ignored_extension:" + k for k in parsed if k not in CATEGORIES)
    return values, parameters, diagnostics


def statement(raw: bytes, context: Context, spans: tuple[Span, ...], carrier: str,
              path: str | None = None) -> Extraction:
    values, params, diagnostics = parse_preferences(raw)
    blocking = tuple(x for x in diagnostics if x.startswith("sf_parse_failure"))
    records = [Evidence(f"{context.observation_id}:{carrier}:{spans[0].start if spans else 0}:{cat}",
                        "aipref", carrier, PROFILE, cat, value, context, spans,
                        raw.decode("utf-8", errors="replace"), path,
                        uncertainty=blocking + tuple(x for x in diagnostics if x.endswith(":" + cat)),
                        parameters=params.get(cat, {})) for cat, value in values.items()]
    return Extraction(records, diagnostics, True)


def extract_http(headers: list[tuple[str, str]], context: Context,
                 collection_error: str | None = None) -> Extraction:
    """Combine ordered field lines before SF parsing (RFC 9110 §5.2; RFC 9651 §4.2)."""
    if collection_error:
        ex = statement(b"", context, (), "http")
        ex.present = None
        ex.diagnostics = ["collection_failure:" + collection_error]
        ex.evidence = [replace(e, applicability=Applicability.UNCERTAIN,
                               uncertainty=("collection_failure:" + collection_error,)) for e in ex.evidence]
        return ex
    selected = [(i, value) for i, (name, value) in enumerate(headers) if name.lower() == "content-usage"]
    if not selected:
        return Extraction(diagnostics=["http_content_usage_absent"])
    try:
        chunks = [v.encode("latin-1") for _, v in selected]
    except UnicodeEncodeError:
        return extract_http([], context, "non_latin1_header")
    spans = tuple(Span(context.observation_id, "response_field_value", 0, len(chunk), header_index=i)
                  for (i, _), chunk in zip(selected, chunks))
    ex = statement(b", ".join(chunks), context, spans, "http")
    ex.diagnostics.append("field_lines_combined:" + str(len(chunks)))
    return ex
