#!/usr/bin/env python3
"""Read-only official CADCraft stable upstream watcher.

Compares storytold/cadcraft official stable releases against
tools/cadcraft/source-lock.json, writes a JSON report (and optional GitHub
Actions step summary), and optionally opens one deduplicated review issue
when --open-issue is passed with GH_TOKEN set.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UPSTREAM = "storytold/cadcraft"
SUITE = "KosmosSG/artcraft-android"
LOCK_PATH = Path("tools/cadcraft/source-lock.json")
REPORT_PATH = Path("reports/cadcraft-upstream-report.json")
TAG_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
SHA_RE = re.compile(r"^[a-f0-9]{40}$")


def parse_semver_tag(tag: str) -> tuple[int, int, int] | None:
    match = TAG_RE.fullmatch(str(tag or ""))
    if not match:
        return None
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))


def github_request(path: str, token: str | None = None, payload: dict | None = None):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "cadcraft-upstream-watch",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        headers=headers,
        data=data,
        method="POST" if payload is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def resolve_tag_commit(repo: str, tag: str, token: str | None = None) -> str:
    quoted = urllib.parse.quote(tag, safe="")
    obj = github_request(f"/repos/{repo}/git/ref/tags/{quoted}", token=token)["object"]
    if obj.get("type") == "tag":
        obj = github_request(f"/repos/{repo}/git/tags/{obj['sha']}", token=token)["object"]
    sha = str(obj.get("sha") or "")
    if obj.get("type") != "commit" or not SHA_RE.fullmatch(sha):
        raise RuntimeError(f"Unresolved or invalid official release tag: {tag}")
    return sha


def find_latest_stable(releases: list[dict]) -> tuple[tuple[int, int, int], str, dict]:
    stable: list[tuple[tuple[int, int, int], str, dict]] = []
    for entry in releases:
        if entry.get("draft") or entry.get("prerelease"):
            continue
        tag = str(entry.get("tag_name") or "")
        parsed = parse_semver_tag(tag)
        if parsed is not None:
            stable.append((parsed, tag, entry))
    if not stable:
        raise RuntimeError("No official stable CADCraft releases found")
    return max(stable, key=lambda item: item[0])


def compare_lock(lock: dict, latest_tag: str, latest_sha: str, latest_url: str,
                 baseline_commit_matches: bool) -> dict:
    source = lock.get("source") or {}
    if source.get("repository") != UPSTREAM:
        raise RuntimeError("Unexpected source-lock repository")
    pin_tag = str(source.get("tag") or "")
    pin_sha = str(source.get("commit") or "")
    pin_ver = parse_semver_tag(pin_tag)
    latest_ver = parse_semver_tag(latest_tag)
    if pin_ver is None or not SHA_RE.fullmatch(pin_sha):
        raise RuntimeError("Invalid pinned CADCraft tag or commit SHA in source-lock.json")
    if latest_ver is None or not SHA_RE.fullmatch(latest_sha):
        raise RuntimeError("Invalid latest stable CADCraft tag or commit SHA")
    if not baseline_commit_matches:
        raise RuntimeError("Pinned CADCraft tag/commit changed upstream; manual security review required")
    if latest_ver < pin_ver:
        raise RuntimeError("Official stable history is older than pinned CADCraft version")

    newer = latest_ver > pin_ver
    return {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "official_upstream": UPSTREAM,
        "reviewed_source": {"tag": pin_tag, "commit": pin_sha},
        "latest_stable": {"tag": latest_tag, "commit": latest_sha, "url": latest_url},
        "previous_android_baseline": lock.get("previous_published_android_baseline"),
        "new_release_requires_review": newer,
        "source_changed": False,
        "unattended_merge_enabled": False,
        "automatic_apk_build_or_release_enabled": False,
    }


def open_review_issue_if_needed(report: dict, lock: dict, token: str) -> str:
    latest = report["latest_stable"]
    reviewed = report["reviewed_source"]
    title = f"Review CADCraft upstream {latest['tag']} for Android"
    for page in range(1, 101):
        issues = github_request(
            f"/repos/{SUITE}/issues?state=all&per_page=100&page={page}",
            token=token,
        )
        if any(i.get("title") == title and "pull_request" not in i for i in issues):
            return "previously created"
        if len(issues) < 100:
            break
    else:
        raise RuntimeError("Cannot safely search full issue history; refusing duplicate issue")

    checklist = "\n".join(f"- [ ] {item}" for item in (lock.get("review_checklist") or []))
    body = (
        f"New official stable CADCraft release: {latest['url']}\n"
        f"Verified official tag commit: `{latest['commit']}`\n\n"
        f"Previously pinned version: `{reviewed['tag']}` (`{reviewed['commit']}`)\n\n"
        "### Human Review & Golden Rules Checklist\n"
        f"{checklist}\n\n"
        "**Review ticket only. No automatic merge, permanent signing, or public release is authorized.**"
    )
    created = github_request(
        f"/repos/{SUITE}/issues",
        token=token,
        payload={"title": title, "body": body},
    )
    return str(created.get("html_url") or "")


def write_summary(report: dict) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    with open(summary_path, "a", encoding="utf-8") as summary:
        summary.write("### Official CADCraft stable upstream review\n\n")
        summary.write(f"- Latest stable: `{report['latest_stable']['tag']}` (`{report['latest_stable']['commit']}`)\n")
        summary.write(f"- Pinned source: `{report['reviewed_source']['tag']}` (`{report['reviewed_source']['commit']}`)\n")
        summary.write(f"- New release requires human review: **{str(report['new_release_requires_review']).lower()}**\n")
        summary.write("- No automatic code merge, permanent signing, or public release.\n")
        if report.get("issue"):
            summary.write(f"- Review ticket: {report['issue']}\n")


def self_test() -> None:
    assert parse_semver_tag("v0.22.1") == (0, 22, 1)
    assert parse_semver_tag("v0.22.1-rc.1") is None
    assert parse_semver_tag("cadcraft-v0.22.1-android.1") is None

    releases = [
        {"tag_name": "v0.23.0-rc.1", "draft": False, "prerelease": True, "html_url": "https://example.invalid/rc"},
        {"tag_name": "v0.22.1", "draft": False, "prerelease": False, "html_url": "https://example.invalid/221"},
        {"tag_name": "v0.21.0", "draft": False, "prerelease": False, "html_url": "https://example.invalid/210"},
        {"tag_name": "v0.99.0", "draft": True, "prerelease": False, "html_url": "https://example.invalid/draft"},
    ]
    ver, tag, _ = find_latest_stable(releases)
    assert ver == (0, 22, 1) and tag == "v0.22.1"

    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    same = compare_lock(
        lock,
        lock["source"]["tag"],
        lock["source"]["commit"],
        "https://github.com/storytold/cadcraft/releases/tag/v0.22.1",
        baseline_commit_matches=True,
    )
    assert same["new_release_requires_review"] is False
    assert same["unattended_merge_enabled"] is False
    assert same["automatic_apk_build_or_release_enabled"] is False

    newer = compare_lock(
        lock,
        "v0.23.0",
        "a" * 40,
        "https://github.com/storytold/cadcraft/releases/tag/v0.23.0",
        baseline_commit_matches=True,
    )
    assert newer["new_release_requires_review"] is True

    try:
        compare_lock(
            lock,
            "v0.22.1",
            lock["source"]["commit"],
            "https://example.invalid/drift",
            baseline_commit_matches=False,
        )
    except RuntimeError:
        pass
    else:
        raise AssertionError("Expected RuntimeError on pinned tag drift")

    print("CADCraft upstream watcher offline self-tests: PASS")


def main() -> int:
    parser = argparse.ArgumentParser(description="Check official CADCraft stable upstream releases.")
    parser.add_argument("--self-test", action="store_true", help="Run offline unit checks.")
    parser.add_argument("--open-issue", action="store_true", help="Open one review issue if newer stable release exists.")
    parser.add_argument("--lock", type=Path, default=LOCK_PATH, help="Path to CADCraft source-lock.json.")
    parser.add_argument("--output", type=Path, default=REPORT_PATH, help="Path to write JSON report.")
    args = parser.parse_args()

    if args.self_test:
        self_test()
        return 0

    lock = json.loads(args.lock.read_text(encoding="utf-8"))
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if args.open_issue and not token:
        raise RuntimeError("--open-issue requires GH_TOKEN or GITHUB_TOKEN")

    pin_tag = lock["source"]["tag"]
    pin_sha = lock["source"]["commit"]
    actual_pin_sha = resolve_tag_commit(UPSTREAM, pin_tag, token=token)
    releases = github_request(f"/repos/{UPSTREAM}/releases?per_page=100", token=token)
    _, latest_tag, entry = find_latest_stable(releases)
    latest_sha = resolve_tag_commit(UPSTREAM, latest_tag, token=token)

    report = compare_lock(
        lock,
        latest_tag,
        latest_sha,
        str(entry.get("html_url") or ""),
        baseline_commit_matches=(actual_pin_sha == pin_sha),
    )

    if report["new_release_requires_review"] and args.open_issue and token:
        report["issue"] = open_review_issue_if_needed(report, lock, token)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    write_summary(report)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, urllib.error.HTTPError, urllib.error.URLError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
