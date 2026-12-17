"""Raw extraction boundary regressions; existing frozen relations unchanged."""
from dataclasses import replace
import pytest
from policyweave.robots import extract_aipref,parse_robots
from policyweave.semantics import compare
from policyweave.model import Classification,Value
from tests.conformance.test_semantics import CTX,TRAINING,evidence


@pytest.mark.parametrize('missing', ['agent','url'])
def test_missing_raw_robots_identity_remains_uncertain(missing):
    doc=parse_robots(b'User-agent: *\nContent-Usage: train-ai=y\n','raw')
    rows=extract_aipref(doc,replace(CTX,observation_id='raw',**{missing:None})).evidence
    rows+=[e for e in evidence() if e.mechanism=='cloudflare']
    r=compare(rows,TRAINING)
    assert r.classification==Classification.INDETERMINATE
    assert not r.evaluable


def test_unselected_actor_cannot_turn_missing_current_category_into_apparent():
    body=b'User-agent: *\nContent-Usage: train-ai=n\nContent-Usage: /ai-ok/ ai-use=y\nUser-agent: ExampleBot\nContent-Usage: train-ai=y\n'
    ctx=replace(CTX,url='https://example.test/ai-ok/page',agent='StudyBot',observation_id='raw')
    rows=extract_aipref(parse_robots(body,'raw'),ctx).evidence
    rows+=[replace(e,context=replace(e.context,url=ctx.url)) for e in evidence() if e.mechanism=='cloudflare']
    r=compare(rows,TRAINING)
    assert r.aipref==Value.UNKNOWN
    assert r.classification==Classification.NO_COMPARABLE
