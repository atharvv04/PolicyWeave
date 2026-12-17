# Hosting the PolicyWeave workbench

Atharv Bhatt · 0.3.0 · [Source](https://github.com/atharvv04/PolicyWeave) · [Public workbench](https://policyweave.onrender.com)

## Render Docker web service

1. Connect the public GitHub repository as a Docker web service. Use the main branch, repository root and ./Dockerfile. Leave the Docker command override empty. The image installs the package and Gunicorn 27.0.1, checks dependencies and runs as a non-root user. No app tokens, persistent storage or external fetch configuration are needed.
2. Use the host-provided PORT. Gunicorn binds to 0.0.0.0 on that port. The default [Render web service port](https://render.com/docs/web-services#port-binding) is 10000. The Docker EXPOSE value documents the 7860 fallback when PORT is unset or empty. Use / for the HTTP health check. Keep the app at the site root.
3. Check the deployed commit in Events, the listening address in logs and the version shown in the header or /api/cases. A source push may not be live yet. If auto-deploy is off, deploy the chosen commit manually. An idle instance may take time to start. Recheck signed out after restart.
4. If the build fails, inspect the first failing install or dependency check. If the server is unreachable, inspect the binding and worker logs, health path and any command override. Avoid logging request bodies. Use the previous verified revision for rollback if necessary.

## Local checks

Install with `python -m pip install .` then use `policyweave demo` at [127.0.0.1:7860](http://127.0.0.1:7860/). The local development server deliberately stays on loopback. Stop with Ctrl+C. To test the container with and without PORT, run each server separately and open its mapped port.

```sh
docker build -t policyweave-demo .
docker run --rm -e PORT=10000 -p 127.0.0.1:10000:10000 policyweave-demo
docker run --rm -p 127.0.0.1:7860:7860 policyweave-demo
```

The existing Docker Spaces README metadata remains compatible with the 7860 fallback. Render is the deployed service. Use only the sanitized software repository for deployment.

## Acceptance checks

- Scenario loads the constructed training opposition. Choose Missing fact to see a potential disagreement. Select Unsupported and inspect the repeated signal diagnostics.
- Clear both policies and run. An error should appear with no previous downloadable result. Enter only public example text.
- Run W03 in Witnesses. Check the agreeing and opposing hypothetical uses, download JSON and compare against `policyweave witness W03`.
- Search for W07 in Case library and inspect its original declarations. Open the Guide. Repeat at a mobile viewport and check keyboard navigation.

## Operating limits

Only local case files and submitted text are processed. The browser submits JSON to the same origin. Application code performs no external fetch, telemetry, user database write or logging of policy bodies. Downloaded JSON contains the submitted text. The hosting service may process network metadata. Do not enter private values, cookies or credentials. The demo accepts at most 16 KiB of JSON, 2,048 characters of Content-Usage lines and 4,096 robots.txt characters in up to 40 lines with at most two asterisks per line. Use local code for longer inputs. Browser downloads and JavaScript must be enabled. To roll back, redeploy the last verified clean release.
