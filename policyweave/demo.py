"""Small offline WSGI interface. No URL fetch, uploads, stored sessions or analytics."""
import json
import re
from dataclasses import asdict, fields
from importlib.resources import files
from wsgiref.simple_server import WSGIRequestHandler, make_server

from . import __version__
from .aipref import extract_http
from .model import Context, Scenario
from .robots import parse_robots, extract_aipref, extract_cloudflare, crawl_decision
from .semantics import compare

MAX_REQUEST = 16384
ORIGIN = "https://controlled.invalid"
ASSETS = {"/": ("index.html", "text/html"), "/demo.css": ("demo.css", "text/css"),
          "/demo.js": ("demo.js", "text/javascript")}
FACTS = {f.name for f in fields(Scenario)} - {"operation", "id"}


class InputError(ValueError):
    """Only static, user-safe messages go here."""


def inspect_policy(payload: dict) -> dict:
    """Evaluate one hypothetical co-observation. All inputs are strings except facts."""
    if not isinstance(payload, dict):
        raise InputError("Provide a JSON object.")
    if len(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()) > MAX_REQUEST:
        raise InputError("Use at most 16 KiB of compact UTF-8 JSON.")
    data = dict(payload)
    facts = data.pop("facts", {})
    if not isinstance(facts, dict) or set(facts) - FACTS or any(
        v is not None and type(v) is not bool for v in facts.values()
    ) or facts.get("user_url_reference", False) is None:
        raise InputError("Use true, false or null for facts. URL reference is a binary ambiguity flag.")
    if data.keys() - {"http", "robots", "path", "actor", "representation", "operation"} or any(
        not isinstance(v, str) for v in data.values()
    ):
        raise InputError("Use text for the policy, activity and attachment fields.")
    operation = data.get("operation")
    if operation not in ("training", "inference", "search"):
        raise InputError("Choose training, inference or search.")
    path = data.get("path", "").strip()
    actor = data.get("actor", "").strip()
    rep = data.get("representation", "").strip()
    if path and (not path.startswith("/") or path.startswith("//") or len(path) > 256
                 or re.search(r"[\s#\\\x00-\x1f]|%(?![0-9A-Fa-f]{2})", path)):
        raise InputError("Enter a path beginning with /, up to 256 characters, without a fragment.")
    if actor and not re.fullmatch("[a-zA-Z_-]{1,64}", actor):
        raise InputError("Use up to 64 letters, underscores or hyphens for the crawler.")
    if len(rep) > 64 or (rep and not rep.isprintable()):
        raise InputError("Use up to 64 printable characters for the representation.")
    http = data.get("http", "")
    robots = data.get("robots", "")
    if not http.strip() and not robots.strip():
        raise InputError("Paste a Content-Usage header, robots.txt or both.")
    if len(http) > 2048 or len(robots) > 4096 or len(robots.splitlines()) > 40:
        raise InputError("Use ≤2048 header characters and ≤4096 robots.txt characters across ≤40 lines.")
    # Limit backtracking in the core wildcard matcher before accepting untrusted input.
    if any(line.count("*") > 2 for line in robots.splitlines()):
        raise InputError("The demo accepts at most two * characters per robots.txt line.")
    headers = []
    for line in http.splitlines():
        if line.strip():
            name, sep, value = line.partition(":")
            if not sep or name.lower() != "content-usage":
                raise InputError("Paste only Content-Usage: field lines. Remove all other headers.")
            headers.append((name, value.strip()))
    url = ORIGIN + path if path else None
    context = dict(agent=actor or None, url=url, representation=rep or None,
                   episode="constructed", observed_at="2026-10-26T00:00:00+00:00")
    doc = parse_robots(robots.encode("utf-8"), "robots")
    rc = Context("robots", ORIGIN + "/robots.txt", **context)
    # The editor models the HTTP fields as attached to the selected representation.
    hc = Context("http", url or ORIGIN, **context)
    parts = [extract_http(headers, hc), extract_aipref(doc, rc), extract_cloudflare(doc, rc)]
    evidence = [e for p in parts for e in p.evidence]
    scenario = Scenario("constructed", operation, **facts)
    issues = tuple(doc.diagnostics) if not doc.usable else ()
    result = compare(evidence, scenario, issues)
    access, trace = crawl_decision(doc, actor, url) if actor and url and robots.strip() else (
        None, ["missing_robots_actor_or_path"])
    return dict(version=__version__, inputs=payload, context=context, scenario=asdict(scenario),
                result=asdict(result), evidence=[asdict(e) for e in evidence],
                crawl={"allowed": access, "trace": trace},
                diagnostics=list(dict.fromkeys(d for p in parts for d in p.diagnostics)))


def _route(env):
    path = env["PATH_INFO"]
    method = env["REQUEST_METHOD"]
    if method in ("GET", "HEAD"):
        if path in ASSETS:
            name, mime = ASSETS[path]
            return "200 OK", mime, files("policyweave").joinpath("static", name).read_bytes()
        if path == "/api/cases":
            from .resource import cases
            return "200 OK", "application/json", {"version": __version__, "cases": cases()}
        if re.fullmatch("/api/witness/W[0-9]{2}", path):
            from .resource import cases, witness
            for case in cases("phase6"):
                if case["id"] == path.split("/")[-1]:
                    return "200 OK", "application/json", witness(case)
    if method == "POST" and path == "/api/inspect":
        if env.get("CONTENT_TYPE", "").split(";")[0].lower() != "application/json":
            raise InputError("Expected application/json.")
        raw_size = env.get("CONTENT_LENGTH", "")
        if not re.fullmatch(r"[0-9]{1,6}", raw_size) or not 0 < int(raw_size) <= MAX_REQUEST:
            return "413 Content Too Large", "application/json", {"error": "Use a JSON body up to 16 KiB."}
        body = env["wsgi.input"].read(int(raw_size))
        return "200 OK", "application/json", inspect_policy(json.loads(body.decode("utf-8")))
    return "404 Not Found", "application/json", {"error": "Unknown route or method."}


def app(environ, start_response):
    try:
        status, mime, response = _route(environ)
    except InputError as exc:
        status, mime, response = "400 Bad Request", "application/json", {"error": str(exc)}
    except (ValueError, RecursionError, OverflowError):
        status, mime, response = "400 Bad Request", "application/json", {"error": "Check text encoding and JSON."}
    except Exception:
        # Avoid emitting pasted values to server logs on unexpected parser failures.
        status, mime, response = "500 Internal Server Error", "application/json", {
            "error": "Analysis failed. Try a smaller example or inspect locally."}
    body = response if isinstance(response, bytes) else json.dumps(response).encode()
    start_response(status, [("Content-Type", mime + "; charset=utf-8"),
                            ("Content-Length", str(len(body))),
                            ("Cache-Control", "no-store"),
                            ("X-Content-Type-Options", "nosniff"),
                            ("Referrer-Policy", "no-referrer"),
                            ("Content-Security-Policy", "default-src 'self'; object-src 'none'; "
                             "base-uri 'none'; form-action 'none'; frame-ancestors 'self' https://huggingface.co")])
    return [b"" if environ["REQUEST_METHOD"] == "HEAD" else body]


class _Quiet(WSGIRequestHandler):
    def log_message(self, *args):
        pass


def serve(host="127.0.0.1", port=7860):
    """Local review only. For public hosting see DEPLOY.md."""
    with make_server(host, port, app, handler_class=_Quiet) as server:
        print(f"PolicyWeave at http://{host}:{port}/", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    serve()
