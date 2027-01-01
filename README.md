# Thunder Force VI for Nintendo Switch

[Windows build guide](docs/BUILD.md) | [R87 changes](docs/R87.md) | [Development and tests](docs/DEVELOPMENT.md)

This experimental homebrew port translates your own Japanese PS2 disc
image into a Switch build. It uses deko3d for rendering and retains PS2
runtime services for graphics, audio, input and timing.

**Source only.** You need an unmodified SLPM-55096 disc image. This
repository contains no ISO, BIOS, game executable, generated game code,
music or playable NRO. The project is unaffiliated with Sega or Nintendo.

## What's in R87

- Switch button icons in **BUTTON SETTING** and native vibration output.
- The FPS meter starts hidden. Click both sticks together to toggle it.
- Particle caching and specialized shaders for stable effects, with
  edge smoothing and aspect correction enabled.
- Direct saves, automatic checkpoints and optional memory card import.
- English replacements for selected menus, reports and film text.

The default profile uses system clocks and does not skip frames. Sustained
60 FPS at stock clocks remains a target. Switch frame times, controller
feedback and the explosion effect still need hardware verification.

## Install and play

1. [Build locally](docs/BUILD.md). Copy the contents of
   `artifacts/r87-deko/package/` to the root of your SD card.
2. Launch **Thunder Force VI NX** from hbmenu in Application Mode.
3. Press **+** to start. Use the D-pad, **A** to confirm and **B** to
   return. Change actions and toggle **VIBRATION** in **BUTTON SETTING**.

For an existing installation, back up the game folder first. Extract the
small local update from `artifacts/update-r87/` at the SD root. Replace
both the NRO and `launch.txt` to pick up the new FPS default.
Keep the disc, boot file, saves and any forwarder targeting
`sdmc:/switch/ps22switch/thunder-force-vi/thunder-force-vi.nro`.

## Saves

If you have an old card, leave `thunder-force-vi.ps2` next to the NRO for
the first launch. The game can import it into `thunder-force-vi.sav`.
The previous distinct save is kept as `.sav.bak`. The original card is
left untouched in the normal profile.

Enable **AUTO SAVE** in **SAVE/LOAD** and return to the main menu to
persist changes. With autosave off, save manually. Checkpoints preserve
settings and progress recorded by the game. They do not resume a stage
in progress.

If **SAVE ERROR** appears, back up the entire folder including the log,
temporary file and backup before recovery. For graphics troubleshooting,
see [alternate profiles](docs/BUILD.md#profiles).

## Credits and license

Based on [DevCrashDay/ps22switch](https://github.com/DevCrashDay/ps22switch)
and [exoteric33/ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp).
Thanks to Samir Nuri, the PCSX2 team and the upstream contributors.
See [notices](NOTICE.md) and [license](LICENSE).
