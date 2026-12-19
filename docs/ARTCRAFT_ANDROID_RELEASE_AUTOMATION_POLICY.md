# ArtCraft Android Suite — guarded automatic public release policy
Updated 8 December 2026. Public distribution is through this repository's
GitHub Releases, not Google Play.

## Policy

1. Follow official stable storyteller upstream source only via pinned, reviewed
   tags or exact commits. New upstream code first undergoes compatibility
   review; never auto-overwrite Android app enhancements.
2. Preserve approved icon assets and Android adaptive icon safe areas, font
   import/shared folders, SAF storage, GPU diagnostics, keyboard shortcuts,
   touch improvements and in-app update checking.
3. Each app gets its own permanently backed-up signing identity and fixed
   Android package ID. Verify certificate fingerprint across every update.
   Every new production versionCode must exceed **all** prior installed and
   published codes. Do not publish ephemeral-signed candidate APKs.
4. CI build, tests, ABI, resources, signer, package/version and APK checksum
   must pass. Owner approval of the optimized test APK must be tied to its
   authenticated build, source and SHA256. A separate final device acceptance
   after permanent signing is **not required** when verified production payload
   equivalence and original signing identity are established.
5. A verified production baseline, documented owner test approval and explicit
   release authorization permit publication of that verified signed payload.
   Signing-only or reviewed package-identity changes do not require a second
   tablet test. Material runtime changes, uncertain equivalence, a failed check,
   missing secret or changed certificate halt publication and require revalidation.
   Never replace existing public releases.
6. Use per-app GitHub release tags and package metadata; never assume that the
   latest repository release belongs to every app. In-app updater logic must
   filter by the app and understand the published version format.

## Mandatory release golden rules (7 December 2026)

Before owner-ready test APK delivery and again before each public release, assess all ten mandatory gates: **code review, performance, memory, GPU, input, battery and thermal, security hardening, UI/UX, APK size optimization, and regression/feature verification**. Require commit-bound review, comparable workload metrics where applicable, documented limitations, and artifact-bound optimization and regression evidence. No arbitrary code changes or invented measurements; resolve release-blocking findings. See [the suite-wide standard](ARTCRAFT_RELEASE_GOLDEN_RULES.md). Apply it to all current/future apps, the launcher, hotfixes and previews. Missing evidence blocks publication; existing signing, device and authorization gates remain in force.

## Implementation progress

- **PhotoCraft:** guarded automatic promotion workflow installed in the
  private KosmosSG/photocraft-signing-private repository, with its original
  signer and existing build workflows intact. Promotion is fail-closed:
  production-baseline.enabled is false until the owner verifies historical
  versions and original signed tablet baseline. The private repo also
  requires an owner-provided public-repository scoped release token and an
  exact tested APK approval. Until then **no public release occurs**.
- **DesignCraft:** candidate builds pass; the private dedicated signing
  bootstrap is prepared, but no permanent DesignCraft identity has been
  confirmed. No public auto-publishing enabled.
- **VectorCraft:** candidate/icon checks available; verify permanent signing
  continuity, device baseline and full feature tests before enabling release.
- **FilmCraft:** separate Java SAF/IME integration failure in an enhanced
  candidate; public release prohibited until that build and device tests pass.
- **PDFCraft, WordCraft, DeckCraft, LightCraft, EffectCraft, GridCraft and the
  other suite apps:** individual workflows, permanent keys, source/feature
  checks, verified icons and authenticated owner test approval are required.
  No app is assumed production-ready from its existence in a branch.
- **PhotoCraft updater constraint:** currently filters only numeric
  photocraft-vMAJOR.MINOR.PATCH tags, ignoring -android.N tags. The guarded
  PhotoCraft release gate therefore accepts numeric versions only until the
  app's updater is enhanced and device-tested.

## Automatic vs manual

The installed PhotoCraft workflow **automatically publishes after the
device-tested signed APK's evidence is committed and all hard checks pass**.
Current upstream review/build workflows are still manual or review-only,
so upstream releases do not yet trigger unattended new production builds.
Do not enable completely unattended upstream merging or publication without
a trustworthy method to test real device behavior and preserve app features.

For each next app, clone the policy, never a secret or keystore: choose the
actual installed package/certificate and version ledger, establish its
private signing/backup, verify its exact built APK, approved test report and signed-payload parity,
and only then enable that app's individually scoped public release job.

Existing releases, signing certificates and APK update chains take priority
over build speed. An invalid or absent gate must always fail closed.

Owner-ready candidates must satisfy the Golden Rules pre-test evidence gate before handoff; physical-device measurements may remain explicitly pending until device testing. Central preview publication rejects missing or mismatched pre-test evidence. All existing stable-release controls remain unchanged.

## Owner update — 8 December 2026

“Tested. Pls publish release. In further, no need final device acceptance for artcraft apk build”. Effective for all ArtCraft apps and the Launcher: remove the redundant second owner device acceptance step after permanent signing; retain the normal optimized candidate device test and explicit per-version publication approval. Prefer signing the approved payload once, without a rebuild. If an isolated test package requires production repackaging or compilation, authenticate both artifacts, compare the native/runtime payload and all ZIP entries, review and verify only expected package-identity differences (manifest, DEX, resources, authorities), preserve monotonic version and original certificate, and stop on unexpected behavioral differences. Record both SHA256 values and the actual testing coverage, never claim the signed APK was tested when it was not. Retain all ten Golden Rules, security, regression, data integrity and signing gates. Existing app-specific automation must be migrated to this rule before relying on it; no global unattended release enablement or blanket waiver of physical measurements.
