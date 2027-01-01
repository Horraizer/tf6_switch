# Thunder Force VI for Nintendo Switch

[Build guide](docs/BUILD.md) | [How it works](docs/DEVELOPMENT.md) | [R80 notes](docs/R80.md)

An experimental homebrew port of the Japanese PS2 release of **Thunder Force VI**.
The build translates the game locally into C++ and runs the Switch renderer
through **deko3d**. It still uses the PS2 runtime for hardware services.

**Source only.** Bring your own unmodified SLPM-55096 disc image.
No ISO, game executable, generated game code, music, BIOS or NRO is distributed.
This is an independent project, unaffiliated with Sega or Nintendo.

## Current build

R80 reduces CPU work in matrix transforms, short memory transfers and
IOP code tracking. The [release notes](docs/R80.md) describe the
fallback paths and host test coverage.

| Feature | Default in 0.8.0 |
| --- | --- |
| Renderer | deko3d, edge smoothing, automatic aspect correction |
| Performance | System clock settings, no frame skipping, FPS graph |
| Boot | Straight to the title screen, opening sequence optional |
| Saves | Direct .sav files with one-time memory card import |
| Language | English replacements for selected menus, reports and film text |

60 FPS at stock clocks is the target. R80 has passed host comparisons and
Switch build checks. Real console frame times still need verification.
See [the test scope](docs/DEVELOPMENT.md#test-scope) for details.

## Install your own build

1. Follow the [Windows build guide](docs/BUILD.md).
2. Copy the contents of the generated `package` directory to the SD root.
3. Use hbmenu in Application Mode. Select **Thunder Force VI NX**.
   The executable path is `sdmc:/switch/ps22switch/thunder-force-vi/thunder-force-vi.nro`.
4. Press **+** for Start. Use the D-pad to navigate. Press **L3 + R3**
   together to toggle the FPS display.

When updating, back up the game directory first. Replace only the NRO and
`launch.txt`. Keep your original game data and saves. An existing forwarder
targeting the path above can stay installed.

## Saves and troubleshooting

Keep `thunder-force-vi.ps2` next to the NRO on the first launch.
The game checks the save and imports it into `thunder-force-vi.sav`.
The card is left untouched. Subsequent saves update the new file only.
The previous distinct save is retained as `.sav.bak`. A new profile
starts with autosave enabled.

If **SAVE ERROR** appears, writes have been disabled for this run. Stop
and copy the entire game folder before attempting recovery. Preserve the
temporary file, backup and log. For a graphics issue, try the reference
profile described in [the build guide](docs/BUILD.md#profiles).

## Credits and license

Based on [DevCrashDay/ps22switch](https://github.com/DevCrashDay/ps22switch)
and [exoteric33/ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp).
Thanks to Samir Nuri, the PCSX2 team and the upstream contributors.
See [notices](NOTICE.md) and [license](LICENSE).
