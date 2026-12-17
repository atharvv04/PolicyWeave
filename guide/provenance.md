# Observation provenance and release boundary

Atharv Bhatt · [PolicyWeave](../README.md) · 0.3.0rc1

The [derived audit ledger](archive-provenance.json) is background for this software. The conformance tests and demo use authored inputs. Raw archived Web pages, response bodies, cookie headers, network addresses, historical credentials, source mirrors, full request data and the private study pipeline are outside the release. Redistribution rights and privacy were not established for raw captures. This ledger allows recounting and later hash comparison by anyone already holding a capture. A checksum cannot recover a body, validate its interpretation or prove that a live site is unchanged. No intact Web dataset is offered.

Run `python examples/recount.py` from the release root. Each row identifies a policy origin within an entry and episode. Join observations on episode, frame, origin and observation ID together. Origin plus /robots.txt identifies the initial policy surface. Status, timestamps, length and SHA-256 describe the stored response where available. Redirect records stay with the initial authority. Null presence means retrieval insufficient. False means the selected signal was not observed on that complete surface. Neither grants permission. A and C flags record literal AIPREF Content-Usage and Content-Signal presence, including unsupported values. Pair counts are combinations of known mapped values before establishing shared scope.

| Episode, October 2026 | Origin rows | Complete robots 200 | Both A and C observed | Raw pairs | Supported pairs |
|---|---:|---:|---:|---:|---:|
| A original | 40 | 34 | 0 | 0 | 0 |
| A follow-up | 62 | 54 | 0 | 0 | 0 |
| B eligible discovery subset | 12 | 12 | 1 | 4 | 0 |
| B study | 12 | 12 | 1 | 4 | 0 |

The original convenience frame of 40 was revisited with redirect handling. New authorities raised the row count to 62. B was deliberately enriched for signal presence. Its eligible verification and study rows repeat the same twelve origins. Do not pool them, count repeated templates as independent operators, or estimate prevalence. The historical crawler checked robots before selected content with a bounded request profile. Early discovery searches preceded the later protocol freeze. Follow-up A and discovery together used up to six workers despite a three-worker global plan. The audit found no common destination origins during that overlap. Failed later discovery attempts add no observed deployments. No collection is needed for this resource.

**Vinted** is a useful reason for abstention. The two candidate-02 episodes share a 3,281-byte body hash. The root query for PolicyWeaveResearch selects the wildcard group for AIPREF (lines 70–71), excluding the named group (82–83). Two of four raw combinations therefore fail native attachment. The other two lack supported Content Signals combination and group scope. All training values are negative. Other positive categories cannot establish training opposition. The homepage response was 403. Even conditioning on a common future asset for both robots statements leaves the earlier ambiguity. This is no established deployed disagreement, agreement or evidence of a downstream task.
