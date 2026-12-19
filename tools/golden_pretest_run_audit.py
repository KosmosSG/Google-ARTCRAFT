#!/usr/bin/env python3
"""Read-only candidate handoff audit. Never signs, builds, executes candidate code or publishes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from golden_pretest_gate import validate, require

CONFIG = Path(__file__).resolve().parents[1] / "configs/release-gates/pretest-rollout.json"
REPO = "KosmosSG/artcraft-android"

def authenticate(run, run_id, manual_app="", config=None):
    config = config if config is not None else json.loads(CONFIG.read_text())
    require(type(run_id) is int and run_id > 0 and run.get("id") == run_id, "run identity mismatch")
    require(run.get("repository", {}).get("full_name") == REPO, "wrong repository")
    require(run.get("head_repository", {}).get("full_name") == REPO, "fork run rejected")
    require(run.get("actor", {}).get("login") == "KosmosSG", "not owner-controlled")
    require(run.get("event") in ("push", "workflow_dispatch"), "unsupported source event")
    require(run.get("status") == "completed" and run.get("conclusion") == "success", "candidate build has not succeeded")
    require(re.fullmatch(r"[0-9a-f]{40}", run.get("head_sha", "")) is not None, "invalid source commit")
    known = config["automatic_workflows"].get(run.get("name"))
    if known:
        require(run.get("path") == known["path"] and run.get("head_branch") == known["branch"], "workflow/branch provenance mismatch")
        require(not manual_app or manual_app == known["app"], "manual app mismatch")
        return known["app"]
    require(manual_app in config["manual_apps"], "unregistered automatic candidate; explicit manual app required")
    require(re.fullmatch(r"\.github/workflows/[A-Za-z0-9_.-]+\.ya?ml", run.get("path", "")) is not None, "invalid workflow path")
    return manual_app

def audit(run, app, artifacts):
    root = Path(artifacts).resolve()
    require(root.is_dir(), "missing candidate artifacts")
    apks = [p for p in root.rglob("*.apk") if p.is_file()]
    reports = [p for p in root.rglob("golden-pretest-evidence.json") if p.is_file()]
    require(len(apks) == 1, "expected exactly one installable candidate APK")
    require(len(reports) == 1, "missing or ambiguous ten-rule pre-test evidence; not ready for owner handoff")
    apk, report = apks[0], reports[0]
    require(all(not p.is_symlink() and p.resolve().is_relative_to(root) for p in (apk, report)), "unsafe artifact path")
    require(report.stat().st_size <= 512 * 1024, "oversized evidence report")
    with apk.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    validate(json.loads(report.read_text()), apk, app, run["head_sha"], digest)
    return {"app":app, "candidate_run":run["id"], "source_commit":run["head_sha"],
            "apk_sha256":digest, "apk_size_bytes":apk.stat().st_size,
            "pretest_evidence_validated":True, "device_acceptance_separate":True,
            "production_publication_authorized":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("--run-id", type=int, required=True)
    p.add_argument("--manual-app", default="")
    p.add_argument("--artifacts", type=Path)
    args=p.parse_args()
    try:
        run=json.loads(args.run.read_text())
        app=authenticate(run,args.run_id,args.manual_app)
        if args.artifacts:
            result=audit(run,app,args.artifacts)
            print(json.dumps(result,indent=2))
        else:
            print("PASS: authenticated owner-controlled candidate run for "+app)
    except (ValueError, OSError, TypeError, KeyError) as exc:
        p.exit(1, f"STOP: {exc}\n")

if __name__ == "__main__":
    main()
