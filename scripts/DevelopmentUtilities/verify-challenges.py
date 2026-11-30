#!/usr/bin/env python3
"""Submits every challenge's reference solution (from scripts/SeedData/source/challenges.py) to a running API and checks
that each one is Accepted on all tests, including hidden ones. Proves the seeded challenges are solvable in the sandbox.

Usage: API=http://localhost:5080 EMAIL=admin@example.com PASSWORD='...' python3 scripts/DevelopmentUtilities/verify-challenges.py
The account needs enough daily code-submission quota (or run the API with PlanLimits__*DailyCodeSubmissions raised locally).
"""
import json
import os
import sys
import types
import urllib.error
import urllib.request
import uuid

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "SeedData")
API = os.environ.get("API", "http://localhost:5080").rstrip("/") + "/api/v1"


def reference_programs():
    """Python programs (reading stdin) for regular challenges and the reference query for SQL ones, keyed by challenge key."""
    src = open(os.path.join(ROOT, "source", "challenges.py"), encoding="utf-8").read()
    prefix, rest = src.split("\nCHALLENGES = [", 1)
    sys.modules["seedlib"] = types.SimpleNamespace(write=lambda *a, **k: None)
    ns = {}
    exec(prefix, ns)  # helpers and reference solutions only; nothing is written
    recorded = {}
    ns["challenge"] = lambda key, *a, **kw: recorded.setdefault(key, (a[11], kw.get("sql", False)))
    exec("CHALLENGES = [" + rest.split("\nwrite(")[0], ns)
    helpers = prefix.replace("from seedlib import write", "")
    programs = {}
    for key, (fn, sql) in recorded.items():
        if sql:
            query = next(c.cell_contents for c in fn.__closure__
                         if isinstance(c.cell_contents, str) and c.cell_contents.lstrip().upper().startswith(("SELECT", "WITH")))
            programs[key] = ("sql", query)
        else:
            programs[key] = ("python", helpers + f"\n\nimport sys as _s\n_s.stdout.write({fn.__name__}(_s.stdin.read()) + '\\n')\n")
    return programs


def call(method, path, body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(API + path, data=None if body is None else json.dumps(body).encode(), method=method, headers=headers)
    try:
        return json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as e:
        return json.load(e)


def main():
    token = call("POST", "/auth/login", {"email": os.environ["EMAIL"], "password": os.environ["PASSWORD"]})["data"]["accessToken"]
    keys = {c["title"]: c["key"] for c in json.load(open(os.path.join(ROOT, "challenges.json"), encoding="utf-8"))}
    programs = reference_programs()
    failures = 0
    for c in call("GET", "/challenges?pageSize=100", token=token)["data"]["items"]:
        lang, code = programs[keys[c["title"]]]
        r = call("POST", "/code/submit", {"challengeId": c["id"], "languageCode": lang, "sourceCode": code, "idempotencyKey": str(uuid.uuid4())}, token)
        d = r.get("data") or {}
        ok = d.get("status") == "Accepted"
        failures += not ok
        print(f"{'OK ' if ok else 'BAD'} {d.get('status', r.get('error'))} {d.get('passedCount')}/{d.get('totalCount')} | {c['title']} ({lang})")
    print("all challenges accepted" if failures == 0 else f"{failures} challenge(s) failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
