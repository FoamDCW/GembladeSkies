# Development Tracker — Gemblade Skies

Scope: title screen only. Original detailed tracker remains in the supplied source archive.

## CI history — 2026-12-06

| Run | Result | Evidence / action |
|---|---|---|
| [47671965104](https://github.com/FoamDCW/GembladeSkies/actions/runs/47671965104) | Failed before compile | sdkmanager not on PATH (127); added Android SDK setup |
| [47672102375](https://github.com/FoamDCW/GembladeSkies/actions/runs/47672102375) | Failed before compile | Removed legacy `tools` package from setup configuration |
| [47672256652](https://github.com/FoamDCW/GembladeSkies/actions/runs/47672256652) | APK assembled; lint failed | SDK and layout verification passed; assembleDebug succeeded; lintDebug: NewApi in styles.xml, 1 error and 13 warnings |
| [47672699921](https://github.com/FoamDCW/GembladeSkies/actions/runs/47672699921) | Build and lint passed; emulator failed | APK artifact 15997775961 and runtime evidence 15997223436; motion checkbox false before save, true after relaunch (UI XML) |
| [47673556763](https://github.com/FoamDCW/GembladeSkies/actions/runs/47673556763) | Build and lint passed; emulator failed before settings test | APK 15998205064; evidence 15998125723; initial UI XML missing, ParseError, logcat contains game ANR and slow frames; settings fix not yet verified |
| [47674452423](https://github.com/FoamDCW/GembladeSkies/actions/runs/47674452423) | Build and lint passed; emulator failed | APK 15998481653; evidence 15997729508; event log confirms game ANR waiting 5001ms for focus; UI test could not find start_game after launch. Prior rendering change insufficient. |
| [47675266285](https://github.com/FoamDCW/GembladeSkies/actions/runs/47675266285) | Compile failed | TitleScene.java:73 private canAnimate() conflicts with inherited protected ViewGroup.canAnimate(); APK, lint and emulator unverified for this revision. Cached composition and 125ms effect cadence remain untested. |
| [47675464507](https://github.com/FoamDCW/GembladeSkies/actions/runs/47675464507) | Build and lint passed; emulator failed | APK 15997738958; evidence 15998549273 confirms ANR waiting 5001ms for focus; start_game not found. Cached renderer alone did not resolve ANR. |
| [47676195525](https://github.com/FoamDCW/GembladeSkies/actions/runs/47676195525) | **Build and emulator passed** | Commit 6594908e5c20218fa4f3e0990c74b4eea730f61b; APK 15999092202; evidence 15999261247; RESULT.txt confirms controls, persistent motion setting, info dialog, approval gate and three viewport captures. No game am_anr in collected events. Software Canvas retained provisionally; device performance and definitive root cause unverified. |
| [47677617120](https://github.com/FoamDCW/GembladeSkies/actions/runs/47677617120) | **Build and emulator passed** | Commit e52902b5ff9aeadf7c6a7600096f3b20dfbb52f0; APK 15999577260; evidence 16000295569; all current assertions passed, no game am_anr in collected events. Actual captures show opaque gradient buttons; background seams and simplified ornamentation remain. |
| [47678547516](https://github.com/FoamDCW/GembladeSkies/actions/runs/47678547516) | Queued at last check | Commit 5b0b3db4bbc001d6f616a9f347de7f30787fda70; replace mismatched dimmed background outside fit bounds with aligned mirrored edge extension, keeping central composition and controls unchanged. Visual and runtime results pending; mirrored margins are an interim treatment. |

Runs 9 and 10 passed the current emulator suite. Run 10 is the latest verified debug APK baseline and confirms opacity correction in actual captures; visible background seams and simplified frames/icons remain. Run 11 tests an interim margin extension, not final custom artwork. Visual acceptance is not granted. Full parallax/rigging, real device performance, production signing and artwork fidelity remain pending. Original ZIP unchanged; tracked CI patches applied after extraction. No subsequent screens authorized.
