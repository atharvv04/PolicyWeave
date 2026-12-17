# Hosting the PolicyWeave workbench

## Local review

Install the unpacked release with `python -m pip install .`. Run `policyweave demo` and open [the loopback site](http://127.0.0.1:7860/). Change the local port with `--port 7861`. Stop with Ctrl+C. The local server is for individual use. A local run does not provide public review access.

## Public review after author approval

Use the **clean release export only**. Never upload the research workspace, credentials, unapproved licenses, archives or deployment logs. Atharv Bhatt approved MIT for project-owned material. Check the content and access rights of the exported tree.

The public server uses [Gunicorn](https://pypi.org/project/gunicorn/27.0.1/), a non-root process, port 7860 and the packaged static assets. A Linux Docker smoke test from the unpacked release directory is:

```sh
docker build -t policyweave-demo .
docker run --rm --publish 127.0.0.1:7860:7860 policyweave-demo
```

1. Sign in to [Hugging Face Spaces](https://huggingface.co/new-space). Create a **public** Space with the Docker SDK and blank template. Select free CPU only if available. Do not select a paid upgrade.
2. In Files, upload the release tree at its root, replacing the template README and Dockerfile. Keep the README front matter with `sdk: docker` and `app_port: 7860`. Include pyproject.toml, LICENSE, NOTICE.md and the full packaged policyweave directory including resources and static assets. No application secrets, external API credentials or persistence are needed. See [Docker Spaces](https://huggingface.co/docs/hub/spaces-sdks-docker).
3. Wait for the build and Running status. Inspect logs for startup errors. Copy the direct HTTPS app URL from the Space. In a signed-out browser use both the direct URL and the public Space page. Verify the actions below. Record the URL, deployed revision and UTC check time before adding availability links to the submission. Check again before review. Free services may sleep or change terms.
4. If hosting elsewhere, use the same container behind a TLS reverse proxy with request throttling, a 16 KiB JSON body limit, timeouts and no request-body logging. Keep the demo at the web root. Check host logging and retention separately.

## Acceptance checks

- Scenario loads the constructed training opposition. Choose Missing fact to see a potential disagreement. Select Unsupported and inspect the repeated signal diagnostics.
- Clear both policies and run. An error should appear with no previous downloadable result. Enter only public example text.
- Run W03 in Witnesses. Check the agreeing and opposing hypothetical uses, download JSON and compare against `policyweave witness W03`.
- Search for W07 in Case library and inspect its original declarations. Open the Guide. Repeat at a mobile viewport and check keyboard navigation.

## Operating limits

Only local case files and submitted text are processed. The browser submits JSON to the same origin. Application code performs no external fetch, telemetry, user database write or logging of policy bodies. Downloaded JSON contains the submitted text. The hosting service may process network metadata. Do not enter private values, cookies or credentials. The demo accepts at most 16 KiB of JSON, 2,048 characters of Content-Usage lines and 4,096 robots.txt characters in up to 40 lines with at most two asterisks per line. Use local code for longer inputs. Browser downloads and JavaScript must be enabled. To roll back, redeploy the last verified clean release.
