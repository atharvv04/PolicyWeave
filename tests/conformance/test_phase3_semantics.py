"""Regression expectations from explicit identity requirements, not gold benchmark."""
from dataclasses import replace
import pytest
from policyweave.model import Classification
from policyweave.semantics import compare
from tests.conformance.test_semantics import TRAINING, evidence


@pytest.mark.parametrize('field', ['url','agent','representation','episode','observed_at'])
@pytest.mark.parametrize('side', ['aipref','cloudflare'])
def test_missing_relevant_identity_is_indeterminate(field,side):
    rows=evidence()
    rows=[replace(e,context=replace(e.context,**{field:None})) if e.mechanism==side else e for e in rows]
    assert compare(rows,TRAINING).classification==Classification.INDETERMINATE


@pytest.mark.parametrize('field', ['url','agent','representation','episode','observed_at'])
def test_empty_relevant_identity_is_indeterminate(field):
    rows=evidence()
    rows=[replace(e,context=replace(e.context,**{field:''})) if e.mechanism=='cloudflare' else e for e in rows]
    assert compare(rows,TRAINING).classification==Classification.INDETERMINATE


def test_global_category_diagnostics_are_not_conflicts():
    r=compare(evidence('train-ai=n','ai-train=no, search=yes, ai-input=yes'),TRAINING)
    assert r.raw_opposition and not r.scenario_category_opposition
    assert not r.category_raw_opposition['train-ai']
    assert r.classification==Classification.NONE


def test_opposite_named_agent_group_is_inapplicable_not_conflict():
    from policyweave.robots import extract_aipref,parse_robots
    from tests.conformance.test_semantics import CTX
    rows=evidence('train-ai=n','ai-train=no')
    rows+=extract_aipref(parse_robots(b'User-agent: DifferentBot\nContent-Usage: train-ai=y\n','named'),
                        replace(CTX,observation_id='named')).evidence
    r=compare(rows,TRAINING)
    assert r.scenario_category_opposition and not r.native_resolved_disagreement
    assert r.classification==Classification.NONE


def test_missing_irrelevant_identity_does_not_contaminate():
    from policyweave.aipref import extract_http
    from tests.conformance.test_semantics import CTX
    rows=evidence()+extract_http([('Content-Usage','ai-use=n')],replace(CTX,url=None,agent=None,representation=None,episode=None,observed_at=None,observation_id='irrelevant')).evidence
    assert compare(rows,TRAINING).classification==Classification.CONFIRMED


@pytest.mark.parametrize('path,expected', [('/figure.gif',None),('/index.html',True)])
def test_rfc_example_abnf_tension_retains_conservative_profile(path,expected):
    from policyweave.robots import parse_robots,crawl_decision
    d=parse_robots(b'User-agent: *\nDisallow: *.gif$\n','r')
    assert crawl_decision(d,'StudyBot','https://example.test'+path)[0] is expected


@pytest.mark.parametrize('rules,path,expected',[
    ('Disallow: /archive/*\nAllow: /archive/open$','/archive/open',True),
    ('Disallow: /archive/*\nAllow: /archive/open$','/archive/open/more',False),
    ('Disallow: /literal%2A$','/literal*',False),
    ('Disallow: /literal%24$','/literal$',False),
    ('Disallow: /caf%C3%A9','/café',False),
    ('Disallow: /bad%xx\nAllow: /','/bad',None),
])
def test_specificity_literals_and_malformed_profile(rules,path,expected):
    from policyweave.robots import parse_robots,crawl_decision
    d=parse_robots(('User-agent: *\n'+rules+'\n').encode(),'r')
    assert crawl_decision(d,'StudyBot','https://example.test'+path)[0] is expected
