# ArtCraft release golden rules — mandatory before test APK delivery and publication

Owner instruction adopted 7 December 2026. Applies to the ArtCraft Launcher, all current and future ArtCraft Android apps, upstream integrations, maintenance/hotfix releases, and publicly distributed previews. These gates add to—not replace—existing signing, versioning, feature preservation, release authorization and device-evidence requirements.

## Gate 1 — code review (best-effort before signing)

When practical, review the pinned official upstream diff and the actual Android integration changes relative to the last approved production baseline. Prioritize Android adapters, Java/JNI/Rust bridges, shared code, patches and dependency changes; do not rewrite upstream merely to tidy code.

- Check correctness, regressions, error handling, resource ownership, concurrency, memory usage, performance and compatibility.
- Review input, stylus/touch/trackpad/keyboard, SAF, fonts, updater and branding where affected. Review permissions, dependency/security risks and APK/update verification.
- Run relevant automated tests, lint/static analysis and compile checks; document coverage and any limitations.
- Record the reviewed source commit, upstream pin, baseline, review findings, fixes and test results. Resolve every release-blocking finding (including critical/high security, data-loss and major regression risks). Re-review any changed source before publication; do not claim independent human review if review was automated.
- Additional code review and external reviewer availability are best-effort, not independent release blockers. Record incomplete review honestly; known release-blocking findings and mandatory security, regression and identity checks still block.

## Gate 2 — performance optimization

Measure cold/warm startup, document open/save, interactive frame times, and representative processing/export throughput. Keep heavy work off UI threads, bound task queues, and avoid redundant work; review thread contention and dependency costs. Use comparable documents, settings, hardware and build profiles. Investigate regressions rather than assuming a smaller APK is faster.

## Gate 3 — memory optimization

Measure peak and steady-state RSS/PSS, resource lifetime and repeated open/edit/close behavior where applicable. Bound caches, undo history and decoded media buffers without removing required functionality. Review Rust ownership, JNI references, GPU resources and lifecycle cleanup; check for out-of-memory and data-loss risks.

## Gate 4 — GPU optimization

Assess rendering frame times, GPU memory, texture upload/readback and shader/pipeline overhead. Reuse resources, cull or invalidate only where correct, and use compatible hardware acceleration. Preserve visual fidelity, color handling, rendering accuracy and safe fallback paths. For non-GPU-intensive apps, document why GPU-specific tests are not applicable.

## Gate 5 — input optimization

Assess touchscreen, multi-touch gestures, stylus hover/button and wheel, trackpad/mouse, keyboard shortcuts, IME and focus/modal behavior where supported. Measure input-to-render latency or frame-time proxy when practical; avoid dropped or duplicated events, stutter, unintended editing on hover, and shortcut conflicts. Preserve all previously approved input features.

## Gate 6 — battery and thermal optimization

Compare representative idle and active workloads with equivalent brightness, duration and settings. Check unnecessary wakeups, redraws, polling, CPU/GPU load, background tasks and thermal throttling. Record actual power/temperature measurements when available; otherwise clearly label proxies and limitations. Never claim a battery improvement from CPU metrics alone.

## Gate 7 — security hardening

Review Android permissions, scoped storage/SAF, JNI boundaries, untrusted document parsing, bounded network I/O, dependencies and vulnerabilities, secret handling, update URL/tag/package/hash/certificate validation and original signing continuity. Run relevant static/dependency/security checks. Block unresolved critical/high security, data-loss and serious integrity risks; do not bypass them for optimization.

## Gate 8 — UI/UX optimization

Review approved branding, light/dark themes, typography, menus, dialogs, safe areas, scaling, accessibility, touch targets and error messages. Preserve established app-specific behavior, shortcuts and layouts; verify representative tablet orientations and keyboard/stylus interactions. Do not redesign unrelated approved UI merely to satisfy this gate.

## Gate 9 — APK size optimization (best-effort before permanent signing)

- Measure the unoptimized or comparable accepted candidate and the previous published APK in bytes; report the final APK bytes and percentage change. First releases may have no prior public APK; record that explicitly.
- Inspect major APK entries/native libraries and dependencies. Use app-appropriate safe size optimizations (ARM64-only when required, stripping debug symbols, appropriate Rust optimization/LTO, resource or dependency reduction only when demonstrably safe).
- Retain required fonts, codecs, artwork, document formats, native input and other approved features. Do not sacrifice runtime performance, stability, security or compatibility for an arbitrary size target. Compare optimized build performance where relevant.
- Pursue safe reductions when practical; report final APK bytes and comparison when available. A retained or larger APK is allowed under the owner's standing approval without an additional approval request or repeated build. Do not delay release solely to obtain a smaller APK.
- Rerun affected regression and build checks after optimization. Verify final APK size, exact payload provenance, package, monotonic versionCode, ABI, permissions, ZIP integrity and certificate. Record the exact signed APK SHA-256; do not substitute a different build.

## Gate 10 — regression and feature verification

Compare the exact pinned integration and optimized artifact against the last accepted production baseline and suite feature contract. Run relevant automated tests before and after optimization; cover document round trips, formats, fonts, SAF, input, artwork, update metadata, and package/certificate/version continuity. Verify every changed area and shared-layer impact; keep unrelated apps protected. Record separately source, artifact and physical-device evidence. Missing tests, unresolved release-blocking regressions, or falsely asserted acceptance block publication. Apply the owner-approved test and verified signed-payload equivalence rule (8 December 2026); any explicitly permitted release-only path must accurately disclose its actual coverage.

## Assessment depth and evidence

All ten gates must be assessed for every release; not all require code changes. Compare against a pinned previous approved release or documented first-release baseline using reproducible scenarios. Choose app-appropriate metrics and acceptance thresholds before measuring. Record baseline/candidate results, method, environment, unit, regression tolerance and findings for applicable metrics. Never invent measurements; an unavailable hardware measurement is a limitation, not a pass. An app-specific not-applicable decision must identify why, what was checked and supporting evidence. Missing mandatory checks or unresolved blockers halt publication; incomplete best-effort code review and size optimization do not. For nonblocking measurements outside Gates 1 and 9, follow existing exception rules; never waive security/signing/data-integrity gates or claim unperformed tests.

### App-specific priorities

| App | Primary workload checks (in addition to all ten gates) |
|---|---|
| PhotoCraft | Large images, layers, GPU canvas and image processing |
| VectorCraft | Complex vector paths, zoom/pan, selection and stylus |
| DesignCraft | Large multi-page documents, typography, layout and wheel |
| PDFCraft | Large PDF page rendering, cache bounds and annotation input |
| FilmCraft | Hardware video decode/encode, playback, timeline and export |
| EffectCraft | GPU effects, preview frame time and render fidelity |
| LightCraft | GPU rendering, preview and memory/resource lifetime |
| CADCraft | Complex geometry, precision, large drawings and navigation |
| WordCraft | Pagination, typing latency, IME, text rendering and fonts |
| GridCraft | Formula calculation, large sheets and scrolling |
| DeckCraft | Slide rendering, media caching and presentation |
| SoundCraft | Audio latency, playback/recording, underruns and background lifecycle |
| FigCraft | Complex vector canvas, interaction and rendering |
| ArtCraft Launcher | Startup, release-feed caching, update latency and background network use |
| Future apps | Define workload-specific scenarios from the approved baseline |

## Pre-test APK gate (owner instruction, 7 December 2026)

Perform all ten assessments and appropriate safe optimizations **before handing the owner a normal installable test APK**, not after owner testing. Internal compilation, measurement and diagnostic artifacts may be necessary to complete preflight; keep them distinct from owner-ready candidates. No separate preliminary unoptimized owner test APK by default.

1. Pin the production baseline and upstream source; review code and resolve release-blocking findings.
2. Assess every gate, apply justified optimizations, preserve features and run available source/host/Android automated tests. No known release-blocking finding may be deferred to the owner.
3. Build the optimized candidate and verify its actual APK identity, size, digest, ABI, ZIP and appropriate test signing. Complete the automated regression checks on that candidate. Use a separate package for disposable signers; never replace the production signing identity.
4. Record a commit- and artifact-bound `golden-pretest-evidence.json` before handing over the test APK. For each gate record assessment, method, evidence, preflight result, and remaining physical-device checks. Runtime measurements requiring the tablet (e.g. GPU, input latency, battery, thermal, memory) can remain **device pending**, not device verified. Any applicable available preflight check must pass; unresolved blocking findings or missing evidence stop handoff.
5. Owner tests the already optimized candidate. Verify outstanding device behavior and compare baseline metrics. Fix findings and repeat applicable gates before another handoff. If later permanent signing/repackaging changes the tested APK, verify exact payload equivalence, original certificate and production authorization; no redundant final device acceptance is required when the equivalence gate passes. Do not silently substitute a rebuilt binary.

### Pre-test evidence format (v1)

Use `tools/golden_pretest_gate.py` with the candidate APK and expected app, source commit and digest from trusted build provenance. The report is data, not executable code. Include:
- `schema_version: 1`, `app`, `source_commit`, `apk_sha256`, `apk_size_bytes`, `baseline` (prior approved release or documented first-release baseline), `review_method`, and `blocking_findings: []`.
- `gates`: exactly the ten canonical IDs below; each record has `preflight_status` ("pass", defensible "not_applicable", or "best_effort" for Gates 1 and 9 only), `method`, nonempty `evidence` list, and `device_pending` list. "not_applicable" and "best_effort" require `reason`; security and regression may not be skipped. Use "best_effort" to disclose incomplete optional work, never to conceal findings. A pass denotes preflight only, never physical-device certification.
- `optimization`: `reference_size_bytes` (measured comparable pre-optimization candidate when available; required for "reduced"), `decision` ("reduced" or "retained"), and `reason`. Retained size or growth has standing owner approval; record the comparison if available.

Central automatic test preview publication verifies this report against the authenticated run commit and exact downloaded APK; it does not independently prove the truth of every measurement. App-scoped workflows must create the report from real checks and invoke the validator before upload/handoff. A release-only fix may omit owner test handoff only when already authorized under existing release policy; preflight remains mandatory.

## Release sequence

Pin upstream → preserve baseline → code review and findings resolution → assess and safely optimize performance, memory, GPU, input, battery/thermal, security and UI/UX → optimize APK → automated regression checks and candidate identity verification → pre-test evidence gate → deliver optimized test APK → owner device checks and fixes/revalidation → permanent signing and exact artifact verification → signed-payload equivalence verification and release authorization → publish unchanged verified assets.

No separate device-test APK is implied by this policy if the owner explicitly authorizes a release-only fix; that authorization never waives assessment of the ten golden rules or automated gates, and does not itself replace the normal approved test artifact or its required equivalence evidence. Do not misrepresent test status. Keep prior releases, app data and permanent signing identity protected.

## Required release evidence

Each app's publication workflow must check commit-bound evidence of the review performed or its best-effort limitation, assessment of all ten named gates, and APK-bound size and regression evidence before publishing. Record reviewer/method, reviewed commit and upstream pin, baseline, findings and resolution, tests, optimization methods, candidate/prior/final sizes, exceptions and approval where applicable, final artifact checksum and signing/verification outcomes. Fail closed if evidence is absent, stale or mismatched. The central suite audit checks the policy configuration; it is not a substitute for the individual publication workflow enforcing these gates. Existing workflows and independent private signers require adoption of these checks before their next publication. Existing public artifacts are not changed retroactively.

The canonical gate IDs, in order, are `code_review`, `performance`, `memory`, `gpu`, `input`, `battery_thermal`, `security`, `ui_ux`, `apk_size`, `regression`. The suite manifest and audit verify the required set and policy headings. Per-app and private signing workflows must still enforce real release evidence; passing this central audit alone is not publication authorization.

## Owner update — no duplicate final acceptance (8 December 2026)

After successful testing of the optimized candidate and owner release approval, permanent signing and verified equivalent production packaging no longer require a second owner device-acceptance message. The app-specific publisher must bind the tested and final signed APK digests, source/build provenance, original certificate, payload equivalence and release authorization. A package-only difference requires documented review and verification of the manifest, DEX and resources; any unexpected or material runtime change requires renewed testing. Preserve all ten assessments, applicable checks and explicit disclosure/approval of any permitted nonblocking measurement exception. This change does not waive initial owner testing, security checks, permanent signing, regression verification, or authorization for each release.

## Owner update — expedited release policy (8 December 2026)

Applies immediately to the ArtCraft Launcher and every current and future ArtCraft Android app. Gates 1 (additional code review) and 9 (APK size optimization) are best-effort: external review failures, unavailable optional review, no measurable size reduction, or larger APKs alone do not block a release. Record actual work, limitations, final size and known findings. Do not restart successful builds or duplicate equivalent validation simply to meet these optional goals. Preserve the remaining eight assessments and mandatory build, security, data-integrity, regression, package/ABI/version, original permanent certificate, artifact provenance/equivalence, and release authorization checks. Never claim a failed or unperformed check passed. Use the updated shared validator and propagate this policy to per-app and private signing workflows at their next applicable revision. This update does not retroactively modify published assets.
