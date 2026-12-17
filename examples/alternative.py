"""Score a task classifier on C60 test fixtures. Run with Python after installation."""
from collections import Counter
from copy import deepcopy
import json

from policyweave.resource import cases


def score(predict):
    """predict receives just the controlled input and returns a label or None."""
    totals = Counter(test=0, answered=0, exact=0)
    for case in cases("phase3"):
        if case["split"] != "test":
            continue
        payload = {k: deepcopy(case[k]) for k in
                   ("context", "declarations", "scenario", "collection_issues")}
        answer = predict(payload)
        totals["test"] += 1
        if answer is not None:
            totals["answered"] += 1
            totals["exact"] += answer == case["expected"]["label"]
    return dict(totals)


def only_empty(payload):
    """Trivial independent check. Abstain whenever a policy or acquisition issue exists."""
    if not payload["declarations"] and not payload["collection_issues"]:
        return "no_comparable_evidence"
    return None


if __name__ == "__main__":
    print(json.dumps(score(only_empty)))
