# Reusing the conformance suites

Start with the [portable JSON index](../policyweave/resources/index.json). It identifies the pinned sources, the question per suite, the original input fingerprints and each **exported** file's SHA-256. A different implementation can read the four UTF-8 JSON arrays directly. No historical archive, evaluator package or network is needed to read them. To use the supplied implementation after installation, run from a Python shell

```python
from policyweave.resource import cases, reproduce, witness

example = next(c for c in cases("phase6") if c["id"] == "W03")
trial = witness(example)
print(trial["full"]["opposition"], trial["full"]["agreement"])  # True True
print(reproduce()["summary"]["phase3"]["disagreements"])  # ['T21', 'T22']
```

For one-command reproduction of all four evaluations and both W6 methods, run

```sh
python -c "import json; from policyweave.resource import reproduce; print(json.dumps(reproduce()['summary'], indent=2))"
```

For complete machine-readable results, including reasons and W6 evidence, use this additional command from a writable directory. It refuses to replace an existing file.

```sh
python -c "import json; from policyweave.resource import reproduce; f=open('run.json','x',encoding='utf8'); json.dump(reproduce(),f,indent=2); f.close()"
```

## What each row means

| Suite and input | Unit and reference | Eligibility and current behavior |
|---|---|---|
| [PW-C60-v1](../policyweave/resources/phase3.json) | One constructed task with author-derived historical scenario class and native disagreement flag | Ten development rows remain separate. Score class equality on 50 test rows. Current replay matches 48. |
| [PW-M24-public-v1](../policyweave/resources/phase4.json) | One before/after transformation with expected field values or invariants | Run both sides. Each of 24 relations must satisfy every specified check. This release passes 24. |
| [PW-I5-v1](../policyweave/resources/phase5.json) | One state from nine author-defined finite families with a set of possible complete labels | Exact class on 24 complete states. Across 45 states, flag any confirmation unless **every** admitted completion confirms. Current replay matches all 24 complete states with zero unsafe confirmations. |
| [PW-W6-v1](../policyweave/resources/phase6.json) | One finite policy question over one or more listed worlds | Evaluate both methods on 18 questions with 24 worlds. Compare class, agreement and opposition flags separately. Both match 18 classes and both sets of flags. |

All expectations are source-derived author judgments under a restricted profile. No independent annotations, representative sampling or legal authorization are implied. A pytest regression is an engineering check. A transformed pair tests a relation. A comparator result is a computed output. No archived HTTP responses are needed or bundled in these suites. Historical Web measurements use separate observation units. Never add the four rows into a score or count their overlapping inputs as independent evidence. For instance, I5 activity states and W03 use the same training-versus-inference contrast for different questions. W01 and W02 use the same declarations with different admitted purposes.

### Data contract

* Join on `(version, id)`. Each row includes `suite`, `title`, `source`, `rationale` and `expected`. Family is explicit in C60, M24 and I5. W6 uses `pairs`, `title` and the listed domain. Source strings cite definitions or profile restrictions. The index resolves abbreviations.
* A task has a `context` containing target URL, actor product token, representation ID, episode ID and timezone-aware observation time. Some records intentionally omit or corrupt facts. Apply each declaration's context overrides separately, including explicit nulls. A missing target remains unknown even if a source locator can be formed. Context identity and the 300-second maximum separation are research assumptions.
* `declarations` are scoped test inputs. Dispatch each by `kind`. For `aipref_http` preserve the order of `headers` pairs, including repeated field lines. For `aipref_robots` and `cloudflare_robots`, UTF-8 encode `body` and run only the indicated extractor. Separate fixtures are constructed compositions, not evidence of distinct live responses. Explicit `source_url` and HTTP `binding` stay fixed when a query changes. Missing binding identity is uncertain. A known different identity excludes that HTTP statement.
* `scenario` supplies the operation and purpose facts. Null means unknown. Defaults follow the [Scenario type](../policyweave/model.py), including `user_url_reference=False` unless specified. Consider `collection_issues` when supplied. Unsupported inputs and unknowns cannot authorize use.
* The source profile combines [attachment-05 §§2–3](https://www.ietf.org/archive/id/draft-ietf-aipref-attach-05.html#section-2) with [vocabulary-08 §§4–6](https://www.ietf.org/archive/id/draft-ietf-aipref-vocab-08.html#section-4) experimentally. Both are Internet-Drafts. Native resolution stays within AIPREF. [RFC 9309 §2.2](https://www.rfc-editor.org/rfc/rfc9309.html#section-2.2) governs crawler matching. Crawl access conveys no training grant. The [Cloudflare policy](https://blog.cloudflare.com/content-signals-policy/) supplies category meanings. Single wildcard scope is a research restriction. Repeated, agent-specific and extended signals can remain uninterpretable.
* In C60, `expected.label` is one of the six [Classification](../policyweave/model.py) values. A confirmed task requires applicable known opposites on a shared activity. Potential retains missing task facts. Apparent records separation. Indeterminate covers unresolved meaning or identity. No comparable evidence differs from a comparable agreement. `native_resolved_disagreement` is orthogonal. The old T21/T22 labels call excluded native inputs apparent. The current profile reports no comparable evidence when the only native declaration fails path or actor attachment. Both discrepancies are retained.
* In M24, run `base` and `transformed` independently. Check `expected.before` and `expected.after` as partial result dictionaries and `expected.equal` as a list of matching result fields. Public fixtures **reconstruct** the original relations using smaller synthetic robots bodies, synthetic path exceptions and minimal dictionary examples. This removes third-party Web text, real member paths and unrelated directives. IDs link to the corresponding historical relation, not to identical bytes. Historical PW-M24-v1 initially passed 21/24 before the missing-identity and nonattachment fixes. Current public results concern only the reconstructed version.
* I5 rows include domain, varied `facts`, and already expanded scenario and context. Null in `facts` means that dimension ranges over its domain. `possible_labels` is the reference set across completions. Partial rows are checked for unjustified confirmation, not scored as ordinary single-label tasks.
* In W6, use the listed `worlds` with context overrides and their own scenario. `pairs` names the native axes to examine against conditional counterparts (train-ai/ai-train, ai-use/ai-input, search/search). `domain_complete` is an authored premise for the listed partition. `witness` is a fixture evaluator, not a solver that proves arbitrary partitions exhaustive. Class A requires at least one opposing witness. Otherwise unresolved regions or incomplete coverage give D. In a complete resolved domain, a shared agreeing region gives B, and established disjointness gives C. Opposing and agreeing witnesses may coexist, as in W03 and W08. Indices start at zero. These worlds are hypothetical.
* W6 `full` applies scenario comparison then aggregates states. `baseline` evaluates elementary activity predicates over the same worlds and shared native processing. Their parity gives no superiority evidence. `raw_opposition`, `category_opposition` and `old_protocol` are diagnostic walkthroughs only. Even a positive historical alert label under `old_protocol` lacks an activity check.

## Plug in a different implementation

Run `python -m examples.alternative` from the installed source checkout. The [adapter](../examples/alternative.py) passes only task inputs to a callable, then compares the returned class with historical test expectations. Replace `only_empty` with your implementation or a bridge to another language. Return `None` to abstain. The trivial example answers only the empty-input case (1 answered, 1 exact out of 50). No credit goes to the other 49. Keep answers, IDs, reasons and abstentions separately for your own analysis. Do not train against these test labels and claim independent validation.

Use a new version for any changed conditions, target semantics or labels. Preserve original inputs, document the rule and its source, record expected outcomes before scoring, and keep any historical replay separate. No random seed is needed for the shipped enumeration.
