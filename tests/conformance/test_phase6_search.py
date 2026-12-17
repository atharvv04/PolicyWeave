"""V08 section 4.3: any known failed conjunct defeats qualifying search."""
from dataclasses import replace
import pytest
from policyweave.model import Scenario,Classification
from policyweave.semantics import compare
from tests.conformance.test_semantics import evidence

@pytest.mark.parametrize('operation',['training','inference'])
@pytest.mark.parametrize('failed',[
    {'primary_search':False},{'links_to_source':False},{'relevance_excerpts':False},
    {'generated_summaries':True},{'exclusive_search_use':False}])
def test_known_search_exclusion_preserves_other_supported_activity(operation,failed):
    scene=dict(primary_search=True,links_to_source=True,relevance_excerpts=True,
        generated_summaries=False,exclusive_search_use=True,generative_model=True,
        modifies_parameters=operation=='training',exclusively_non_generative=False,
        direct_user_input=False)
    scene.update(failed)
    rows=evidence('train-ai=y','ai-train=no') if operation=='training' else evidence('ai-use=y','ai-input=no')
    result=compare(rows,Scenario('known-search-exclusion',operation,**scene))
    assert result.classification==Classification.CONFIRMED
    assert result.evaluable and 'outside_qualifying_search' not in result.reasons

@pytest.mark.parametrize('operation',['training','inference'])
def test_unknown_search_conditions_still_prevent_confirmation(operation):
    scene=Scenario('missing-search-conditions',operation,generative_model=True,
        modifies_parameters=operation=='training',exclusively_non_generative=False,
        direct_user_input=False,primary_search=True)
    rows=evidence('train-ai=y','ai-train=no') if operation=='training' else evidence('ai-use=y','ai-input=no')
    result=compare(rows,scene)
    assert result.classification==Classification.POTENTIAL
    assert not result.evaluable
