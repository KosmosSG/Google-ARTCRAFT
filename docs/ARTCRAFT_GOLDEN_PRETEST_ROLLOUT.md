# Golden Rules pre-test rollout (7 December 2026)

The owner approved applying all ten Golden Rules **before** an owner-ready test APK. No duplicate release, source merge, build cancellation, re-signing, or change to existing public assets is authorized by this rollout.

## Current adoption

- The central test pre-release publisher already rejects missing or mismatched `golden-pretest-evidence.json`.
- The independent [read-only candidate audit](../.github/workflows/golden-pretest-candidate-audit.yml) validates reports for the six registered current integration workflows on successful completion. It can also be manually invoked with an existing successful run ID and the app ID for other owner-controlled candidate workflows. It neither changes APKs nor publishes.
- An audit pass validates report structure and exact APK/source binding, not the truth of measurements or runtime compatibility. Existing package/ABI/certificate checks and owner tablet acceptance remain separate. A raw internal build artifact is not an owner-ready candidate until required preflight evidence is checked.
- Current builds are left intact. App-specific builders must add the pre-upload check on their next deliberate integration change. Existing workflow branches are not merged blindly into main.

| App | Protected stable baseline | Coordination | Next pre-test review focus |
|---|---|---|---|
| PhotoCraft | v0.23.1-android.5 | PR #194; build 47831083784 passed | Retain stripped release profile; compare APK bytes, large layers, rotation, GPU/memory |
| VectorCraft | v0.24.1-android.16 | PR #185; build 47818649860 failed | Diagnose existing failure; first-pan stutter, vector frame time, heavy selections |
| WordCraft | v0.19.1-android.1 | PR #188 | Complete keyboard/modal, font and pagination review; investigate size growth |
| PDFCraft | v0.22.0-android.1 | PR #189; build 47836968936 running at inspection | Stylus button/wheel, input, cache and large PDF handling |
| FilmCraft | v0.20.1-android.8 | PR #191; build 47842962730 running at inspection | D/C/S, shortcuts, theme, hardware video/thermal |
| EffectCraft | v0.24.1-android.6 | Existing v0.26.0 integration; build 47835302781 passed | Existing opt-level 3, thin LTO, strip; review installer and GPU/hover |
| DeckCraft | v0.20.0-android.1 | Next maintenance/upstream candidate | Inspect APK size report, media cache and slides |
| GridCraft | v0.20.0-android.1 | Next maintenance/upstream candidate | Large sheets, calculations, size growth |
| DesignCraft | v0.22.0-android.3 | Already published; no duplicate build | Document rendering, typography, update channel |
| LightCraft | v0.22.0-android.1 | Already published; no duplicate build | Native library extraction/startup, GPU and memory |
| CADCraft | v0.21.0-android.1 | Already published; no duplicate build | Geometry throughput, precision, memory |
| ArtCraft Launcher | v0.1.0-android.10 | Next maintenance candidate | Update dialog, first-install certificate trust, caching |

All twelve are subject to [the ten-rule standard](ARTCRAFT_RELEASE_GOLDEN_RULES.md); current status is not full ten-gate compliance. Physical benchmarks must be measured and not invented.

## Required builder integration

For each next app-scoped workflow: preserve the baseline, conduct best-effort code review and APK size optimization, and perform mandatory security and regression checks, run app-specific checks, build the optimized APK, verify package/version/ABI/ZIP/signature, create the evidence report based on real results, and invoke the shared validator **before** the owner-ready artifact upload. A failed validator must fail the handoff step. Do not generate fictitious reports or relabel internal diagnostics.

Use a trusted pinned checkout of the shared gate (pin the reviewed commit containing the current expedited-policy validator and tests); keep it separate from the app source. Example for an existing candidate job, after its identity and regression checks:

```yaml
- uses: actions/checkout@v4
  with:
    repository: KosmosSG/artcraft-android
    ref: <trusted-reviewed-commit-with-expedited-policy-validator>
    path: golden-standard
    persist-credentials: false
- name: Golden Rules gate before owner-test handoff
  env:
    APP: your-app-id
    APK: candidate/your-optimized.apk
  run: |
    set -euo pipefail
    sha="$(sha256sum "$APK" | awk '{print $1}')"
    python3 golden-standard/tools/golden_pretest_gate.py \
      candidate/golden-pretest-evidence.json "$APK" \
      --app "$APP" --source "$GITHUB_SHA" --sha256 "$sha"
# Existing upload-artifact step must include the validated APK and evidence report.
```

The app workflow must supply actual measurements and findings. An otherwise verified APK may retain its size under standing owner approval; never pass a synthetic report. Keep physical-device-only checks explicitly pending; after owner testing, rerun applicable checks if the candidate changes and follow original permanent signing and exact production acceptance policies.

## 8 December 2026 expedited policy

Code review and APK size optimization are best-effort for all apps. The shared gate permits a documented `best_effort` preflight status only for `code_review` and `apk_size`; retained size no longer requires separate approval. Keep the eight other gates, actual APK binding, empty unresolved blocking findings, and permanent signing checks. Existing pinned workflows must adopt the updated validator before relying on these exceptions. Do not cancel active builds or duplicate completed checks solely to roll out this policy.
