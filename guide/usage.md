# Inspect a task or a finite domain

Atharv Bhatt · [PolicyWeave](../README.md) · 0.3.0rc1

## One task

With an installed package, try this code from the source release root. The HTTP field is attached to the selected representation, and the robots signal is interpreted within the single-wildcard research convention.

```python
import json
from pathlib import Path
from policyweave.demo import inspect_policy

task = json.loads(Path("examples/training.json").read_bytes())
for fact in (True, None, False):
    task["facts"]["modifies_parameters"] = fact
    print(inspect_policy(task)["result"]["classification"])
```

Expect `confirmed_unresolved_conflict`, `potential_conflict`, then `apparent_conflict`. The declarations stay fixed. A missing fact prevents confirmation. Known absence of parameter modification rules out this V08 training witness. None of the three results documents a real event.

The editor and API accept a JSON object like [training.json](../examples/training.json). `http` is text with only Content-Usage lines. `robots` is a UTF-8 string. At least one must be nonblank. Use a path such as /a, a crawler product token and a representation identifier. Blank identity fields mean unknown. The operation is training, inference or search. See [Scenario](../policyweave/model.py) for Boolean facts. Unprovided activity facts are unknown except the URL ambiguity flag, which defaults to false. Set it true if directness is uncertain. Give internally consistent facts. The editor models a common episode at a fixed time on controlled.invalid. It assumes supplied HTTP fields belong to the specified asset. Use fixed-binding W11 to study a different representation. No target is contacted.

## Commands after installation

| Command | Output |
|---|---|
| `policyweave --version` | Package release |
| `policyweave inspect` | Read one JSON task from stdin. Print input, context, scenario, relevant evidence, diagnostics, separate crawl result and comparison. |
| `policyweave cases --suite phase4 --id M17` | JSON array, filter optional. Suite keys are phase3 through phase6. |
| `policyweave witness W03` | Both finite answers, per-world evidence and diagnostic comparators |
| `policyweave reproduce --output run.json` | Summary on stdout and complete traces in a new file. Without the option only stdout is used. |
| `policyweave demo --port 7860` | Loopback only, no external APIs |

Use `Get-Content -Raw examples/training.json | policyweave inspect` in PowerShell or `policyweave inspect < examples/training.json` in a POSIX shell. Invalid inputs give a nonzero CLI exit. The equivalent local HTTP routes are POST /api/inspect (application/json), GET /api/cases and GET /api/witness/W03. Submit only public text. Input goes to the serving process. Downloaded results include the raw submitted fields. Hosting infrastructure may log metadata. The application has no analytics or persistent input store.

16 KiB compact UTF-8 JSON maximum, also 16 KiB raw over HTTP and 32 KiB raw stdin. No more than 2,048 HTTP and 4,096 robots characters, 40 robots lines, two stars per line. The lower-level library is for bounded, trusted fixture inputs. Its pattern matcher uses a regular expression. Do not expose it to arbitrary unbounded patterns. Server deployment requires a production worker and host-level rate and body limits.

## Where to integrate

1. [HTTP extraction](../policyweave/aipref.py) combines field occurrences before Structured Fields parsing. [Robots extraction](../policyweave/robots.py) computes the access trace, native attachment and restricted signal evidence separately. Supply unique observation IDs, exact source URLs and the actual representation binding. HTTP extraction cannot recover a binding that you failed to supply.
2. [Evidence](../policyweave/model.py) records version, location, normalized value, applicability and uncertainty. Robots spans use zero-based half-open UTF-8 byte offsets and one-based lines. Header spans index ordered input field values from zero. They cannot reconstruct HTTP wire framing.
3. [compare](../policyweave/semantics.py) selects relevant categories, resolves applicable native statements, checks identity, episode and time, then tests activity conditions. Read reasons, trace and the evaluable flag. Comparable values can agree with a task still incomplete. Raw opposition alone ignores applicability.
4. [witness](../policyweave/witness.py) enumerates only the supplied W6 domain. The alternative predicate path shares parsers and native processing. [reproduce](../policyweave/resource.py) also evaluates historical scenarios, metamorphic transformations and context variants. See [case format](cases.md). There is no symbolic solver or observed behavior detector.
