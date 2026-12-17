"""Scope/resolution-aware comparator with NO scenario/activity input."""
from datetime import datetime
from .model import Applicability,Value
from .semantics import resolve_aipref,can_affect,raw_opposition

PAIRS=(('train-ai','ai-train'),('ai-use','ai-input'),('search','search'))


def protocol_aware(evidence,collection_issues=()):
    axes=[]
    for akey,ckey in PAIRS:
        aa=[e for e in evidence if e.mechanism=='aipref' and e.category==akey]
        cc=[e for e in evidence if e.mechanism=='cloudflare' and (e.category in (ckey,'__unsupported__') or
             any(i in ('unsupported_cf_syntax','unsupported_cf_multiple_declarations') for i in e.uncertainty))]
        rel=aa+cc;active=[e for e in rel if e.applicability!=Applicability.INAPPLICABLE and can_affect(e)]
        cf=[e for e in active if e.mechanism=='cloudflare' and e.category==ckey]
        result=dict(axis=akey,status='no_comparable_evidence',comparable=False,evidence_ids=[e.id for e in rel],reasons=[])
        # Native-only statements cannot be cross-mechanism conflict alerts.
        if not cc:
            axes.append(result);continue
        native=resolve_aipref(aa,akey)
        if collection_issues or native.uncertainty or any(e.applicability==Applicability.UNCERTAIN for e in active):
            result.update(status='indeterminate_interpretation',reasons=list(collection_issues)+native.uncertainty+['unsupported_or_uncertain_native_input'])
        elif any(not getattr(e.context,k) for e in active for k in ('url','agent','representation','episode','observed_at')):
            result.update(status='indeterminate_interpretation',reasons=['missing_context'])
        else:
            mismatch=any(len({getattr(e.context,k).lower() if k=='agent' else getattr(e.context,k) for e in active})>1 for k in ('url','agent','representation'))
            try:
                times=[datetime.fromisoformat(e.context.observed_at) for e in active]
                badtime=any(t.tzinfo is None for t in times) or (times and (max(times)-min(times)).total_seconds()>300)
            except (ValueError,TypeError):badtime=True
            if mismatch:
                result.update(status='apparent_conflict' if raw_opposition(active) else 'indeterminate_interpretation',reasons=['known_context_separation'])
            elif badtime or len({e.context.episode for e in active})>1:
                result.update(status='indeterminate_interpretation',reasons=['unaligned_episode_time'])
            elif len(cf)>1:
                result.update(status='indeterminate_interpretation',reasons=['multiple_effective_c_values'])
            elif native.value!=Value.UNKNOWN and cf and cf[0].value!=Value.UNKNOWN:
                result.update(status='label_opposition' if native.value!=cf[0].value else 'no_disagreement_established',
                              comparable=True,aipref=native.value,cloudflare=cf[0].value,reasons=['Native resolution and context aligned; activity NOT examined'])
        axes.append(result)
    priority=['label_opposition','no_disagreement_established','indeterminate_interpretation','apparent_conflict','no_comparable_evidence']
    status=next(s for s in priority if any(a['status']==s for a in axes))
    # This mapping is an evaluation alert interpretation, not a shared-activity proof.
    label='confirmed_unresolved_conflict' if status=='label_opposition' else status
    return dict(label=label,status=status,axes=axes,comparable=any(a['comparable'] for a in axes),evaluable=None,
        native_resolved_disagreement=None,reasons=[r for a in axes for r in a['reasons']],raw_opposition=raw_opposition(evidence))
