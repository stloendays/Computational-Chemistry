"""Request one private snapshot or open the encrypted log of one owner-run job.

Requires Python 3.9+, OpenSSL 3, and (only for 'check') GitHub CLI.
The temporary report key is never an SSH key or a repository secret.
"""
import argparse
import base64
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

REPO = "stloendays/Computational-Chemistry"
BRANCH = "codex/vanda-status"
CERT = "tools/vanda-status/recipient.pem"
WORKFLOW = ".github/workflows/vanda-status.yml"


def call(args, data=None, timeout=45):
    p = subprocess.run(args, input=data, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, timeout=timeout)
    if p.returncode:
        raise ValueError(f"{args[0]} failed ({p.returncode}). Check access, input and tool version.")
    return p.stdout


def prepare(folder):
    folder.mkdir(mode=0o700, parents=False, exist_ok=False)
    call(["openssl", "req", "-x509", "-newkey", "rsa:3072", "-noenc",
          "-days", "2", "-subj", "/CN=Vanda-read-only", "-keyout",
          str(folder / "report.key"), "-out", str(folder / "recipient.pem")])
    return folder / "recipient.pem"


def read_report(log, folder, sha, run_id, attempt, account, max_age=1800):
    # Require the actual log, not a console screenshot or the echoed workflow source.
    if not re.fullmatch("[0-9a-f]{40}", sha) or not account:
        raise ValueError("A full commit SHA and expected account are required")
    lines = [re.sub(r"^\d{4}-\d\d-\d\dT[0-9:.]+Z ", "", x) for x in log.splitlines()]
    if lines.count("BEGIN PBS CMS") != 1 or lines.count("END PBS CMS") != 1:
        raise ValueError("No unique encrypted response. Queue state is unknown.")
    body = "".join(lines[lines.index("BEGIN PBS CMS")+1:lines.index("END PBS CMS")])
    if not body or len(body) > 2_000_000:
        raise ValueError("Missing or oversize report")
    data = call(["openssl", "cms", "-decrypt", "-binary", "-inform", "DER",
                 "-inkey", str(folder / "report.key")], base64.b64decode(body, validate=True))
    binding, payload = data.split(b"\n", 1)
    if binding != f"{sha} {run_id} {attempt}".encode():
        raise ValueError("Wrong commit, run or attempt")
    doc = json.loads(payload)
    if (not isinstance(doc, dict) or doc.get("version") != 1 or
            doc.get("user") != account or not isinstance(doc.get("jobs"), list)):
        raise ValueError("Wrong account or invalid response")
    when = datetime.strptime(doc["utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    age = (datetime.now(timezone.utc) - when).total_seconds()
    if not -120 <= age <= max_age:
        raise ValueError("Stale or future report. Request a new snapshot.")
    return doc


def api(path, payload=None):
    args = ["gh", "api", "--hostname", "github.com", path]
    if payload is None:
        return json.loads(call(args))
    return json.loads(call(args + ["--method", "PUT", "--input", "-"], json.dumps(payload).encode()))


def check(account):
    # Never retry a write automatically. A failed request may still have committed.
    if api("user")["login"] != REPO.split("/")[0]:
        raise ValueError("Sign in to GitHub CLI as the repository owner")
    prefix = f"repos/{REPO}"
    content = f"{prefix}/contents/"
    here = Path(__file__).resolve().parents[2]
    workflow = api(f"{content}{WORKFLOW}?ref={BRANCH}")
    if base64.b64decode(workflow["content"]) != (here / WORKFLOW).read_bytes():
        raise ValueError("Workflow changed. Review the branch before requesting a report.")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "request"
        cert = prepare(folder)
        old = api(f"{content}{CERT}?ref={BRANCH}")
        request = {"message": "Request a read-only PBS snapshot", "branch": BRANCH,
                   "sha": old["sha"], "content": base64.b64encode(cert.read_bytes()).decode()}
        sha = api(content + CERT, request)["commit"]["sha"]
        print(f"Request commit {sha}", file=sys.stderr)
        deadline = time.monotonic() + 1100
        run = None
        while time.monotonic() < deadline:
            if not run:
                result = api(f"{prefix}/actions/runs?event=push&head_sha={sha}")["workflow_runs"]
                run = next((r for r in result if r["path"] == WORKFLOW and
                            r["head_branch"] == BRANCH and r["head_sha"] == sha), None)
                if run:
                    print(run["html_url"], file=sys.stderr)
            else:
                run = api(f"{prefix}/actions/runs/{run['id']}")
            if run and run["status"] == "completed":
                if run["conclusion"] != "success":
                    raise ValueError("Probe failed. See the run for its connection stage. Job state unknown.")
                jobs = api(f"{prefix}/actions/runs/{run['id']}/jobs")["jobs"]
                status = next(j for j in jobs if j["name"] == "status" and j["conclusion"] == "success")
                log = call(["gh", "api", "--hostname", "github.com",
                            f"{prefix}/actions/jobs/{status['id']}/logs"]).decode()
                return read_report(log, folder, sha, run["id"], run["run_attempt"], account)
            time.sleep(15)
        raise ValueError("No finished check before timeout. Job state unknown.")


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    subs.add_parser("prepare").add_argument("folder", type=Path)
    subs.add_parser("check").add_argument("--account", required=True)
    reader = subs.add_parser("read")
    reader.add_argument("folder", type=Path)
    reader.add_argument("--account", required=True)
    reader.add_argument("--sha", required=True)
    reader.add_argument("--run", type=int, required=True)
    reader.add_argument("--attempt", type=int, default=1)
    args = parser.parse_args()
    if args.action == "prepare":
        print(prepare(args.folder))
        return
    if args.action == "check":
        result = check(args.account)
    else:
        result = read_report(sys.stdin.read(), args.folder, args.sha, args.run, args.attempt, args.account)
    print(json.dumps(result, indent=2, ensure_ascii=True, allow_nan=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.TimeoutExpired, KeyError, TypeError, StopIteration) as exc:
        sys.exit(f"No verified snapshot. {exc}" if type(exc) is ValueError else
                 "No verified snapshot. Check the job status, local files and tools.")
