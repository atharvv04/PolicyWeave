"""Native values, provenance, and orthogonal comparison fields."""
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any


class Value(StrEnum):
    ALLOW = "allow"
    DISALLOW = "disallow"
    UNKNOWN = "unknown"


class Applicability(StrEnum):
    APPLIES = "applies"
    INAPPLICABLE = "inapplicable"
    UNCERTAIN = "uncertain"


class Classification(StrEnum):
    CONFIRMED = "confirmed_unresolved_conflict"
    APPARENT = "apparent_conflict"
    POTENTIAL = "potential_conflict"
    INDETERMINATE = "indeterminate_interpretation"
    NONE = "no_disagreement_established"
    NO_COMPARABLE = "no_comparable_evidence"


@dataclass(frozen=True)
class Span:
    observation_id: str
    surface: str  # body or response_field_value; not wire framing
    start: int
    end: int
    line: int | None = None
    header_index: int | None = None


@dataclass(frozen=True)
class Context:
    observation_id: str
    source_url: str
    url: str | None
    agent: str | None
    observed_at: str | None
    representation: str | None
    episode: str | None


@dataclass(frozen=True)
class Evidence:
    id: str
    mechanism: str
    carrier: str
    protocol_version: str
    category: str
    value: Value
    context: Context
    spans: tuple[Span, ...]
    raw: str
    path: str | None = None
    applicability: Applicability = Applicability.APPLIES
    uncertainty: tuple[str, ...] = ()
    parameters: dict[str, str] = field(default_factory=dict)


@dataclass
class Extraction:
    evidence: list[Evidence] = field(default_factory=list)
    diagnostics: list[str] = field(default_factory=list)
    present: bool | None = False


@dataclass
class Resolution:
    category: str
    value: Value
    native_resolved_disagreement: bool
    evidence_ids: list[str]
    trace: list[str]
    uncertainty: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Scenario:
    id: str
    operation: str  # training, inference, search; facts are supplied, never inferred
    generative_model: bool | None = None
    modifies_parameters: bool | None = None
    exclusively_non_generative: bool | None = None
    direct_user_input: bool | None = None
    user_url_reference: bool = False
    primary_search: bool | None = None
    links_to_source: bool | None = None
    relevance_excerpts: bool | None = None
    generated_summaries: bool | None = None
    exclusive_search_use: bool | None = None
    internal_model_processing: bool | None = None


@dataclass
class Result:
    scenario_id: str
    raw_opposition: bool
    native_resolved_disagreement: bool
    classification: Classification
    evaluable: bool
    aipref: Value = Value.UNKNOWN
    cloudflare: Value = Value.UNKNOWN
    candidate_categories: list[str] = field(default_factory=list)
    evidence_ids: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    trace: list[str] = field(default_factory=list)
    relevant_evidence_ids: list[str] = field(default_factory=list)
    comparable: bool = False
    category_raw_opposition: dict[str, bool] = field(default_factory=dict)
    scenario_category_opposition: bool = False


def serializable(obj: Any) -> dict:
    return asdict(obj)
