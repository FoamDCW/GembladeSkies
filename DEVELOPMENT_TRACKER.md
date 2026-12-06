# Development Tracker — Gemblade Skies

Scope: title screen only. Original detailed tracker remains in the supplied source archive.

## CI history — 2026-12-06

| Run | Result | Evidence / action |
|---|---|---|
| [47671965104](https://github.com/FoamDCW/GembladeSkies/actions/runs/47671965104) | Failed before compile | sdkmanager not on PATH (127); added Android SDK setup |
| [47672102375](https://github.com/FoamDCW/GembladeSkies/actions/runs/47672102375) | Failed before compile | Removed legacy `tools` package from setup configuration |
| [47672256652](https://github.com/FoamDCW/GembladeSkies/actions/runs/47672256652) | APK assembled; lint failed | SDK and layout verification passed; assembleDebug succeeded; lintDebug: NewApi in styles.xml, 1 error and 13 warnings |
| [47672699921](https://github.com/FoamDCW/GembladeSkies/actions/runs/47672699921) | Build and lint passed; emulator failed | APK artifact 15997775961 and runtime evidence 15997223436; motion checkbox false before save, true after relaunch (UI XML) |
| [47673556763](https://github.com/FoamDCW/GembladeSkies/actions/runs/47673556763) | Queued at last check | Commit b9871034ae106420c0b7dcee2c460322c5f27c63; read actual checked states, synchronous settings commit, add disk verification and retain relaunch assertion |

Run 4 produced a downloadable debug APK, passed lint and launched the app on API 35 emulator. Screenshot obtained; visual review shows noticeable letterboxing seams and insufficient button artwork fidelity versus reference. Full emulator suite, additional viewport renders, rigging, performance and visual acceptance remain pending. Original ZIP unchanged; tracked CI patches applied after extraction. No subsequent screens authorized.
