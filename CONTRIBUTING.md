# Maintaining PolicyWeave

Atharv Bhatt · 0.3.0 · [MIT](LICENSE)

Use [GitHub Issues](https://github.com/atharvv04/PolicyWeave/issues). Give the software version, suite ID, platform, a minimal synthetic input, observed and expected behavior and a primary-source section. Omit real user data, authentication material and private hosts. For sensitive reports use the host's private security channel if enabled. Do not post exploitable details or credentials publicly.

A proposed change should include an offline regression, documentation and a note distinguishing a source rule from a research assumption. Run `python -m pytest -q` and `policyweave reproduce`. For semantic changes compare the full trace, explain each changed ID, preserve the original files under their version and publish a separately identified profile. Submit contributions under the project's MIT terms only if you have the rights.

**Proposed release practice.** The author reviews pull requests and tags releases subject to capacity. Before a release, check dependencies and security advisories, rebuild in a clean environment, compare versioned results, smoke-test the demo signed out and publish checksums. Use patch versions for compatible fixes, minor versions for additive interfaces, and major versions for incompatible interfaces. Version suites and draft profiles independently. Record changing vendor pages by date and hash. Check protocol revisions at release time and when issues flag a change. Do not silently replace a pinned draft. Prefer immutable source releases with a DOI mirror if available. Preserve CLI reproduction if hosting lapses. No service-level guarantee or institutional backing is asserted.
