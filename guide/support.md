# Protocol support and comparison scope

Atharv Bhatt · 0.3.0rc1 · [PolicyWeave](../README.md)

## Implementation boundary

Two usage mechanisms are compared. One of them has two carriers. REP supplies acquisition context. The published protocol inventory is broader than the code.

| Source and exact baseline | Parsing | Effective meaning and limitations | Cross-mechanism use |
|---|---|---|---|
| [RFC 9309](https://www.rfc-editor.org/rfc/rfc9309.html) §§1, 2.2–2.2.3, 5.1 | Restricted robots groups, exact product tokens, merged matches, wildcard fallback, access prefixes, wildcard/end anchors and encoded paths | Crawl decision only. Potentially decision-changing malformed restrictions can produce uncertainty. Leading-slash grammar and §5.1 example differ. No claim of complete REP behavior. | Determines whether robots AIPREF can attach. Never a training signal. |
| [AIPREF attach-05](https://www.ietf.org/archive/id/draft-ietf-aipref-attach-05.html) §§2, 3.1–3.3, 6.1, 19 August 2026 | HTTP response `Content-Usage` occurrences and robots `Content-Usage`. The latter supports literal path prefixes. | HTTP fields concern message content. Robots attachment depends on actor, crawlability, longest applicable path and fetch episode. Equal-path statements remain separate. No inherited values from shorter matches. | Only through the experimental vocabulary profile below. No assumption that one carrier overrides the other. |
| [AIPREF vocab-08](https://www.ietf.org/archive/id/draft-ietf-aipref-vocab-08.html) §§2, 3, 4.1–4.3, 5.1, 6, 14 September 2026 | Structured Fields dictionary. Tokens `y` and `n` for `train-ai`, `ai-use`, `search`. Missing or wrong type yields unknown. | Separate applicable statements use disallow before allow before unknown, absent another resolution. Dictionary duplicates instead retain the last value. Parser or scope uncertainty can block resolution. | Three conditional pairs below. Never apply this resolution order to other mechanisms. |
| [Cloudflare Content Signals Policy](https://blog.cloudflare.com/content-signals-policy/), 24 September 2025, section “The Cloudflare Content Signals Policy” | Robots `Content-Signal`, one wildcard-only declaration with supported lowercase keys and `yes` or `no`. | Same-origin interpretation is a research restriction. Omission has no polarity. Agent-specific lines, repetitions, paths, duplicate keys and extensions abstain. A valid fragment may still appear in evidence. | Three conditional pairs only. No inferred precedence, publisher authority or universal malformed-input rule. |
| [RFC 9651](https://www.rfc-editor.org/rfc/rfc9651.html) §§3.2, 3.3.4, 4.2.2 and [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html) §§5.2, 8.1–8.2 | Typed dictionary parsing via `http-sf` and ordered field combination | Supporting syntax and representation model. HTTP field locations refer to supplied occurrences, robots spans to body bytes. | Neither is a separate preference. |
| [AI.TXT draft-car-ai-txt-wellknown-00](https://www.ietf.org/archive/id/draft-car-ai-txt-wellknown-00.html) §§2–4, 12 June 2026 | No | Dossier only. Individual draft version expired 14 December 2026. | None. |
| [TDMRep](https://www.w3.org/community/reports/tdmrep/CG-FINAL-tdmrep-20240510/) §§5–7, 10 May 2024 | No | Community Group Report, outside W3C Standards Track. Literal header sightings do not implement reservation or offer processing. | None. No ODRL or license reasoning. |

All Internet-Drafts are work in progress. A05 §6.1 cites [vocab-07](https://www.ietf.org/archive/id/draft-ietf-aipref-vocab-07.html), which lacks the separate V08 `ai-use` category. References in A05 §§3.1–3.2 to vocabulary §7.1/§7 are stale even for V07. The runtime deliberately combines A05 attachment and V08 §5.1 resolution. Only V08 has runtime category semantics.

The dated vendor publication has no numbered revision. [Managed robots documentation](https://developers.cloudflare.com/bots/additional-configurations/managed-robots-txt/) is mutable. Its 2 November 2026 version, “Content use signal”, describes `use=reference` as an experimental reuse option. Abstention here reflects the pinned three-key scope. It does not establish that the extension is universally invalid or undocumented.

## What a result means

* **Training** needs a supported generative parameter update outside exclusively nongenerative tasks and qualifying search. This is a shared activity for `train-ai` and `ai-train`.
* **Inference** compares `ai-use` and `ai-input` for indirect generative input outside training and qualifying search. User-supplied content is distinct. URL-reference directness remains unresolved.
* **Search** compares `search` with `search` for conventional linked selection with relevance excerpts and no generated summaries. V08 §4.3 gives search priority within AIPREF. The profile tests exclusive search use and abstains on unresolved internal processing.

Evidence identity, source spans and relevant uncertainties accompany the comparison. A common episode and a maximum 300-second observation interval are study conventions. Missing required identity can block comparability. An opposing pair with missing activity facts may yield a potential disagreement. A raw mix of values or a native disagreement resolved by V08 alone is insufficient. Conditional agreement applies only to the declared domain. A valid finite witness proves possibility under supplied assumptions, never an observed action. The implementation cannot infer arbitrary missing bindings or solve unrestricted symbolic questions.

