"""Exclusive class invariants: native resolution cannot create a C pair."""
from dataclasses import replace
import pytest
from policyweave.aipref import extract_http
from policyweave.model import Classification
from policyweave.robots import parse_robots,extract_aipref
from policyweave.semantics import compare
from tests.conformance.test_semantics import CTX,TRAINING,evidence


@pytest.mark.parametrize('second,native',[('n',True),('y',False)])
def test_native_only_has_no_cross_mechanism_pair(second,native):
    rows=extract_http([('Content-Usage','train-ai=y')],CTX).evidence
    rows+=extract_aipref(parse_robots(('User-agent: *\nContent-Usage: train-ai='+second+'\n').encode(),'r'),replace(CTX,observation_id='r')).evidence
    r=compare(rows,TRAINING)
    assert r.classification==Classification.NO_COMPARABLE
    assert not r.comparable and r.native_resolved_disagreement==native


@pytest.mark.parametrize('a,c',[('train-ai=y','ai-train=yes'),('train-ai=n','ai-train=no')])
def test_agreement_requires_comparable_pair(a,c):
    r=compare(evidence(a,c),TRAINING)
    assert r.classification==Classification.NONE and r.comparable


def test_absent_native_or_absent_all_does_not_establish_agreement():
    for rows in ([],[e for e in evidence() if e.mechanism=='cloudflare']):
        r=compare(rows,TRAINING)
        assert r.classification==Classification.NO_COMPARABLE and not r.comparable
