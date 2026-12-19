#!/usr/bin/env python3
"""Validate owner-test handoff evidence; never signs or publishes.
The trusted caller supplies app/source/digest; report data cannot authorize a release.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

GATES = ("code_review", "performance", "memory", "gpu", "input",
         "battery_thermal", "security", "ui_ux", "apk_size", "regression")
CORE = {"code_review", "security", "apk_size", "regression"}
BEST_EFFORT = {"code_review", "apk_size"}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def text(value):
    return isinstance(value, str) and bool(value.strip())

def strings(value, nonempty=False):
    return isinstance(value, list) and (not nonempty or bool(value)) and all(text(x) for x in value)

def positive(value):
    return type(value) is int and value > 0

def validate(report, apk, app, source, sha256):
    require(isinstance(report, dict), "report must be an object")
    require(type(report.get("schema_version")) is int and report["schema_version"] == 1, "invalid schema")
    require(re.fullmatch(r"[a-z][a-z0-9-]*", app) is not None and report.get("app") == app, "app mismatch")
    require(re.fullmatch(r"[0-9a-f]{40}", source) is not None and report.get("source_commit") == source, "source mismatch")
    require(re.fullmatch(r"[0-9a-f]{64}", sha256) is not None and report.get("apk_sha256") == sha256, "digest mismatch")
    apk = Path(apk)
    with apk.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    require(digest == sha256, "actual APK digest mismatch")
    size = apk.stat().st_size
    require(positive(report.get("apk_size_bytes")) and report["apk_size_bytes"] == size, "APK byte count mismatch")
    require(text(report.get("baseline")) and text(report.get("review_method")), "missing baseline or review method")
    require(report.get("blocking_findings") == [], "unresolved or missing blocking findings")
    gates = report.get("gates")
    require(isinstance(gates, dict) and set(gates) == set(GATES), "all ten gates required")
    for gate, record in gates.items():
        require(isinstance(record, dict), f"{gate}: invalid record")
        status = record.get("preflight_status")
        require(status in ("pass", "not_applicable", "best_effort"), f"{gate}: preflight not passed")
        require(text(record.get("method")) and strings(record.get("evidence"), True), f"{gate}: missing method/evidence")
        require(strings(record.get("device_pending")), f"{gate}: missing explicit device status")
        if status == "not_applicable":
            require(gate not in CORE and text(record.get("reason")), f"{gate}: invalid non-applicability")
        if status == "best_effort":
            require(gate in BEST_EFFORT and text(record.get("reason")), f"{gate}: invalid best-effort exception")
    opt = report.get("optimization")
    require(isinstance(opt, dict) and text(opt.get("reason")), "missing optimization comparison")
    reference = opt.get("reference_size_bytes")
    require(reference is None or positive(reference), "invalid optimization reference size")
    decision = opt.get("decision")
    if decision == "reduced":
        require(positive(reference) and size < reference, "reduction not demonstrated")
    elif decision == "retained":
        pass  # Standing owner approval for retained size (8 Dec 2026).
    else:
        raise ValueError("invalid optimization decision")
    return True

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("report", type=Path)
    p.add_argument("apk", type=Path)
    p.add_argument("--app", required=True)
    p.add_argument("--source", required=True)
    p.add_argument("--sha256", required=True)
    args = p.parse_args()
    try:
        require(args.report.stat().st_size <= 512 * 1024, "oversized evidence report")
        validate(json.loads(args.report.read_text()), args.apk, args.app, args.source, args.sha256)
    except (ValueError, OSError, TypeError) as exc:
        p.exit(1, f"STOP: {exc}\n")
    print("PASS: all ten preflight records match candidate APK; best-effort limitations and physical-device evidence remain separate.")

if __name__ == "__main__":
    main()
