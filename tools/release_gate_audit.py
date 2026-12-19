"""Read-only ArtCraft Android suite production-release readiness audit.

Fail closed: this workflow only reports readiness; it cannot publish or sign.
"""
import json
from pathlib import Path
import re
import sys
p=Path("configs/release-gates/suite.json")
d=json.loads(p.read_text())
assert d.get("schema_version")==1
assert d.get("public_release_repository")=="KosmosSG/artcraft-android"
assert d.get("enable_unattended_upstream_merges") is False
assert d.get("enable_any_public_release") is False, "Global release switch cannot be enabled without per-app reviewed workflows"
features=d.get("required_android_features", {})
assert features.get("policy_doc")=="docs/ARTCRAFT_ANDROID_SUITE_FEATURE_STANDARD.md"
assert Path(features["policy_doc"]).is_file(), "Suite feature standard missing"
for key in ("apply_to_all_apps", "photocraft_reference", "ttf_otf_import_via_saf",
            "optional_saf_shared_font_folder", "manual_android_github_update_check",
            "opt_in_startup_update_check", "visible_nonfloating_update_status",
            "verified_published_app_apk_only", "preserve_installed_package_signer_data",
            "feature_regression_tests_required",
            "device_test_before_claiming_compatibility",
            "automatically_consider_for_future_apps"):
    assert features.get(key) is True, "Required suite feature missing: "+key
golden=d.get("release_golden_rules",{})
assert golden.get("policy_doc")=="docs/ARTCRAFT_RELEASE_GOLDEN_RULES.md"
assert Path(golden["policy_doc"]).is_file(), "Golden rules document missing"
for key in ("apply_to_all_apps_and_launcher", "apply_to_public_previews_and_hotfixes",
            "code_review_required", "resolve_release_blocking_findings", "commit_bound_review_evidence",
            "apk_size_optimization_required", "measured_candidate_and_final_sizes",
            "compare_previous_public_apk_when_available", "preserve_features_and_performance",
            "owner_approval_for_material_growth_or_exceptions", "artifact_bound_optimization_evidence",
            "fail_closed_on_missing_or_stale_evidence", "existing_release_protections_unchanged",
            "performance_optimization_required", "memory_optimization_required",
            "gpu_optimization_assessment_required", "input_optimization_assessment_required",
            "battery_thermal_optimization_assessment_required", "security_hardening_required",
            "ui_ux_optimization_assessment_required", "regression_feature_verification_required",
            "comparable_workload_measurements_required", "document_not_applicable_and_measurement_limits",
            "no_unverified_device_claims", "all_ten_gates_assessed_each_release",
            "pretest_assessment_required", "optimized_candidate_before_owner_handoff",
            "pretest_commit_and_apk_bound_report_required", "device_only_checks_explicitly_pending",
            "revalidate_after_payload_changes", "central_preview_requires_pretest_evidence"):
    assert golden.get(key) is True, "Required golden rule missing: "+key
assert golden.get("standard_version")==2
assert golden.get("required_gate_ids")==["code_review","performance","memory","gpu","input","battery_thermal","security","ui_ux","apk_size","regression"], "Golden gate set or order changed"
golden_doc=Path(golden["policy_doc"]).read_text()
assert re.findall(r"^## Gate (\d+) — ", golden_doc, re.M)==[str(n) for n in range(1,11)], "Golden rule headings incomplete"
print("PASS: All ten mandatory release quality gates configured; per-release evidence still required.")
naming=d.get("version_naming",{})
assert naming.get("scheme")=="upstream-semver-plus-android-revision-v1", "Unsupported suite naming scheme"
assert naming.get("version_name")=="MAJOR.MINOR.PATCH-android.REVISION"
assert naming.get("release_title")=="DisplayName vMAJOR.MINOR.PATCH-android.REVISION"
assert naming.get("tag")=="appname-vMAJOR.MINOR.PATCH-android.REVISION"
assert naming.get("apk_asset")=="DisplayName-vMAJOR.MINOR.PATCH-android.REVISION-arm64-v8a.apk"
assert naming.get("legacy_releases_immutable") is True, "Never rename old signed release artifacts"
assert naming.get("signing_and_version_codes_unchanged_by_naming") is True
# The PhotoCraft font/update experience is required in every app. This
# read-only suite audit validates the contract but cannot invent verification
# of real production APKs.
from suite_feature_parity import read_contract, APP_IDS, FEATURE_IDS
feature_contract=read_contract()
assert feature_contract['reference_app']=='photocraft'
assert len(feature_contract['app_status'])==len(APP_IDS)==13
assert len(FEATURE_IDS)==11
assert 'update_channel_selection' in FEATURE_IDS

expected=["photocraft","vectorcraft","designcraft","filmcraft","pdfcraft","wordcraft","deckcraft","effectcraft","lightcraft","soundcraft","cadcraft","figcraft","gridcraft"]
apps=d.get("apps",{})
assert sorted(apps)==sorted(expected),"Missing suite app or unreviewed new app"
required=("production_baseline_confirmed","icon_device_verified",
"preserved_all_enhancements","updater_compatible","release_workflow_verified")
reasons=[]
for id in expected:
    item=apps[id]
    if not re.fullmatch("[a-z0-9]+",id):
        raise ValueError("Unsafe app ID")
    cert=item.get("verified_certificate_sha256")
    if cert is not None:
        assert re.fullmatch(r"[a-f0-9]{64}",cert),id+" signer fingerprint"
        assert item.get("private_signing_repository"),id+" private key repository absent"
    missing=[name for name in required if item.get(name) is not True]
    if not item.get("private_signing_repository"): missing.append("own permanent signing repo")
    if not cert:missing.append("verified permanent signing certificate")
    if not item.get("android_package"):missing.append("verified package identifier")
    for key in ("latest_public_approved_apk_sha256","device_tested_sha256"):
        value=item.get(key)
        if value is None:missing.append(key)
        elif not re.fullmatch(r"[a-f0-9]{64}",value):raise ValueError(id+": bad "+key)
    code=item.get("highest_verified_production_version_code")
    if type(code) is not int or code < 1:missing.append("highest verified production versionCode")
    if item.get("public_release_enabled") is True:
        raise SystemExit("STOP: No app may be activated by this read-only manifest; install a distinct, reviewed, signed production publisher: "+id)
    reasons.append((id,sorted(set(missing))))
print("PASS: Suite manifest is complete and fail-closed.")
for id,missing in reasons:
    print(f"{id:13} BLOCKED: {', '.join(missing) if missing else 'Await separate publisher gate and APK validation'}")
print("No app signed, built, published, merged or authorized by this audit.")
