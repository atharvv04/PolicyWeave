"""Deliberately weak comparators. Never use these outputs as labels."""
from .model import Evidence, Value
from .semantics import raw_opposition

NAME_ALIASES = {"train-ai": "training", "ai-train": "training",
                "ai-use": "input", "ai-input": "input", "search": "search"}


def raw_opposite_values(evidence: list[Evidence]) -> bool:
    """Ignores category, applicability, representation and native resolution."""
    return raw_opposition(evidence)


def category_name_values(evidence: list[Evidence]) -> bool:
    """Naive label aliases, without task, scope, or native resolution semantics."""
    values = {}
    for record in evidence:
        name = NAME_ALIASES.get(record.category, record.category)
        values.setdefault(name, set()).add(record.value)
    return any({Value.ALLOW, Value.DISALLOW}.issubset(v) for v in values.values())
