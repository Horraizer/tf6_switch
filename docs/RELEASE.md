# Thunder Force VI NX 1.0.0-rc1

This is a source release candidate. See the [build guide](BUILD.md) for
the pinned runtime, original disc requirements and SD upgrade paths.

## Changes since R90

- The build extracts resources locally and verifies the logical disc.
  The SD installation uses a manifest and asset directory.
- The runtime batches compatible VIF1 transfers and GIF strips. It also
  specializes eligible additive and fog effects. AA remains enabled.
- The player renderer adds hull detail and a selective 2x pass. With a
  locally supplied ship pack, selection and gallery views support three
  detailed ships. The original assets remain available without it.
- Language selection takes effect on returning to the main menu. Common
  screens no longer identify every operation as number 3. Ending captions
  use separate timing for the shorter edits. Audio stays original.
- A clean host setup now checks the current runtime tree. The IOP training
  input accounts for the extra settings row before choosing Exit.
  The generated IOP profile still has to match the original pinned digest.

## Verified off device

A fresh local translation used the pinned PS2 program and a 15000-frame
exploration. The compiler and SDK were provisioned from local caches.
Both deko3d package profiles were cross-compiled, checked and read back
from ZIP. The audit covered the AArch64 ELF, NRO and NACP, 97 EE units,
17 VU1 programs, 56 DKSH payloads, system clock settings, launch file
and extracted disc. Different build timestamps can change NRO build IDs.

The Windows tests exercised the original audio selection with leftover
test files, both text languages, 79 localized pages, both short endings,
the six ending streams and credits, HUD controls, IOP execution, PCM
loops, transfer paths, ship rendering and missing or damaged packs.
The film checks feed decoded pictures in order. They test cue boundaries
and layout, without measuring playback timing on the device.

A local Vulkan replay exercised the source assembled for the cross-build.
Four launches with an isolated test save covered autosave of settings,
backup, reload and English to Russian to English. This does not establish
campaign progress retention on Switch.

### Repeating selected checks

Run after the build, with LLVM MinGW and FFmpeg on PATH. For a ship build
replace v1-deko with v1-ships in the last command. Tests requiring retail
files use only local data. See [development notes](DEVELOPMENT.md) for
the lower-level CPU, GS and controller checks.

```powershell
py -3.12 -B scripts/operation92_test.py
py -3.12 -B scripts/atlas92_test.py
py -3.12 -B scripts/language102_test.py
py -3.12 -B scripts/original105_test.py
py -3.12 -B scripts/pcm92_test.py
py -3.12 -B scripts/hull96_test.py
py -3.12 -B scripts/hires97_test.py
py -3.12 -B scripts/films_test.py artifacts/v1-deko/package/switch/ps22switch/thunder-force-vi/assets
```

## Open Switch checks

- Rynex-R supply carriers at the final boss previously showed grey cargo.
  A Vulkan replay starting before the boss assets loaded showed the colored
  icon at all 11 samples with both profiles. Negative controls with missing
  texture or palette data failed the color check. A separate forced-refresh
  experiment produced the same capture on PC. The reported Switch fault
  is still open. No forced palette refresh is in the gameplay build.
- Start from hbmenu in Application Mode at system clocks. Check three
  cold launches, toggling language, a completed run with autosave and
  reloading the unlocks. Use a backup before any save checks.
- Check Joy-Con and Pro Controller, handheld and docked, focus loss,
  sleep and return during play and a movie. Check sound sync, rumble,
  rendering, quick menu, gallery and the short ending subtitles.
- Run the normal profile first. For a repeatable slowdown collect a
  separate diagnostic log from the same scene. Record stage, boss phase,
  ship, clock settings, sample duration and any thermal throttling.
  Test each stage and the busiest boss transitions. Look at frame times,
  missed refreshes, consecutive misses, long frames, sustained load and
  input response. An FPS counter alone cannot certify display cadence.

A full uninterrupted all-ship pass, device latency, sustained 60 FPS at
stock clocks and the final hardware checks have not been signed off.
Please share only reviewed logs and a description of the scene. Keep
private files, including saves, states and executable outputs, local.
