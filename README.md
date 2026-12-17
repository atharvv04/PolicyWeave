---
title: PolicyWeave
sdk: docker
app_port: 7860
license: mit
---

# PolicyWeave

**Atharv Bhatt** · 0.3.0 · [MIT](LICENSE) · [Citation](CITATION.cff)

Why can the same two policies disagree on training and agree on another use? PolicyWeave lets you trace an answer from HTTP fields and robots.txt through attachment, native preference resolution and the facts of a hypothetical task. You can also ask whether **any** supported use in a listed set would expose opposition.

For implementers, try the [portable cases](policyweave/resources/index.json) with your own parser. For standards and measurement researchers, change one assumption in the workbench, then inspect the native values and the reason a comparison succeeds or stops.

**[Open the live demo](https://policyweave.onrender.com)** · [Source repository](https://github.com/atharvv04/PolicyWeave) · [Case guide](guide/cases.md). [Deployment instructions](DEPLOY.md). The workbench may take a moment to wake. Use only public policy text. Once installed, the examples run locally without an account, API key or network access.

## Quick start

Download the [source archive](https://github.com/atharvv04/PolicyWeave/archive/refs/heads/main.zip) for the current branch or choose a versioned release for reproducible work. Extract it, use Python 3.13 and open a terminal in the directory containing pyproject.toml. Create a clean environment with `python -m venv .venv`. Activate with `source .venv/bin/activate` on POSIX or `.\.venv\Scripts\Activate.ps1` in PowerShell. In Windows Command Prompt use `.venv\Scripts\activate.bat`. Then run

```sh
python -m pip install . -r requirements-review.txt
policyweave demo
```

Open [127.0.0.1:7860](http://127.0.0.1:7860/). Training opens with opposing hypothetical values. Select **Missing fact**. The same inputs now lack evidence of parameter modification and only support a potential disagreement. In **Witnesses**, select W03 to see agreeing and opposing uses of the same record. Use **Download JSON** to inspect source positions. Stop the local server with Ctrl+C.

## Reproduce from the release root

```sh
policyweave reproduce
python -m pytest -q
policyweave witness W03
python examples/alternative.py
```

The first command replays all four published suites and both finite-domain methods. For per-case traces, use `policyweave reproduce --output run.json` with a new filename. [Case definitions and comparison rules](guide/cases.md) explain why these denominators stay separate. These commands target the sanitized release. The private development checkout also has historical collection tests requiring the original lock file and archive.

| Question | Expected check in this version |
|---|---|
| Match a historical task label? | 48/50 test cases, with T21 and T22 retained as differences |
| Preserve the specified relation under a change? | 24/24 pairs using reconstructed public fixtures |
| What if context is partial? | 24/24 complete states, no unsupported confirmations in 45 states under the finite rubric |
| Any opposing use in the domain? | Both methods match 18/18 authored classes over 24 listed uses |

These are author-designed checks with overlapping examples. They establish neither independent accuracy nor superiority. A previous purposive study yielded zero supported co-applicable pairs. The [derived provenance](guide/provenance.md) documents that limitation. The software does not include the underlying Web archive.

## Minimal Python example

```python
from policyweave.resource import cases, witness

case = next(c for c in cases("phase6") if c["id"] == "W03")
answer = witness(case)["full"]
print(answer["opposition"], answer["agreement"])  # True True
```

[CLI, API and design](guide/usage.md) · [Protocol matrix](guide/support.md) · [Case format and external adapter](guide/cases.md) · [Release notes](CHANGELOG.md) · [Data and rights](NOTICE.md) · [Maintenance and contributions](CONTRIBUTING.md)

The runtime combines AIPREF attach-05 and vocab-08 experimentally with a restricted 2025 Cloudflare Content Signals profile. Both drafts are works in progress. It uses a bounded RFC 9309 access check. Crawl access never grants AI use. It leaves unknowns unresolved, gives neither mechanism priority, and does not implement AI.TXT, TDMRep, rights verification or legal advice.

Cite Atharv Bhatt, *PolicyWeave*, software version 0.3.0, with the suite identifier and the exact release or commit URL. [Report issues](https://github.com/atharvv04/PolicyWeave/issues) with a minimal synthetic input.
