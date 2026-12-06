# Development Tracker — Gemblade Skies

Scope: title screen only. Original detailed tracker remains in the supplied source archive.

## CI history — 2026-12-06

| Run | Result | Evidence / action |
|---|---|---|
| [47671965104](https://github.com/FoamDCW/GembladeSkies/actions/runs/47671965104) | Failed before compile | sdkmanager not on PATH (127); added Android SDK setup |
| [47672102375](https://github.com/FoamDCW/GembladeSkies/actions/runs/47672102375) | Failed before compile | Removed legacy `tools` package from setup configuration |
| [47672256652](https://github.com/FoamDCW/GembladeSkies/actions/runs/47672256652) | APK assembled; lint failed | SDK and layout verification passed; assembleDebug succeeded; lintDebug: NewApi in styles.xml, 1 error and 13 warnings |
| [47672699921](https://github.com/FoamDCW/GembladeSkies/actions/runs/47672699921) | Queued at last check | Commit baf208f6e5a4652740ace29d315a1809cb80b4c5; deterministic post-extraction theme patch moves API 27 navigation bar item into values-v27; minSdk 26 preserved |

APK assembly verified in run 3, but artifact upload was skipped due to lint failure. Clean lint, downloadable APK, emulator test, screenshot, runtime performance and visual acceptance remain unverified. The original ZIP remains unchanged; CI applies the resource patch before compilation. No subsequent game screens authorized. No changes to original source ZIP or artwork in these CI fixes.
