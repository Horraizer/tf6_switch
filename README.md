# Thunder Force VI for Nintendo Switch

[Build on Windows](docs/BUILD.md) | [R90 changes](docs/R90.md) | [Development and tests](docs/DEVELOPMENT.md)

**R90 (0.9.0)** is an experimental homebrew port of the Japanese PS2
release. It translates the main game and vector programs locally and
uses deko3d for Switch graphics. The runtime still handles PS2 graphics
commands, IOP execution, audio, timing and device services.

**Source only.** Bring your own unmodified SLPM-55096 disc image.
The repository contains no ISO, BIOS, game executable, generated game
code, soundtrack or playable NRO. This project is unaffiliated with
Sega or Nintendo.

## Install or update

1. Follow the [build guide](docs/BUILD.md) to create your local package.
2. For a first install, copy the contents of `artifacts/r90-deko/package/`
   to the SD root. For an update, close the game, back up its folder and
   extract `artifacts/update-r90/TF6-r90-deko3d-update.zip` at the SD root.
   Replace both `thunder-force-vi.nro` and `launch.txt`. Keep your disc,
   boot file, saves and language preference.
3. Start **Thunder Force VI NX** from hbmenu in Application Mode.
   Existing forwarders can keep using
   `sdmc:/switch/ps22switch/thunder-force-vi/thunder-force-vi.nro`.

## English and Russian

R90 starts in **English** on a fresh install. To switch languages, open
**GAME SETTING**, select the third row **LANG (REBOOT)** and press
**Right** for Russian or **Left** for English. Return to the main menu,
close the game and start it again. An existing Russian choice survives
the update.

The language applies to menus, stage information, reports, ending text
and event captions. The Russian interface uses custom bitmap lettering.
The original voices and decorative lettering remain. See the
[caption coverage](docs/R90.md#captions) for the movies and in-game cues.

## Controls and graphics

- Press **+** to start. Use the D-pad, **A** to confirm and **B** to go back.
- Open **BUTTON SETTING** to change actions or toggle **VIBRATION**.
- Click both sticks together to toggle the FPS meter. It starts hidden.
- The default `play88` profile enables smoothing, aspect correction,
  particle optimizations and palette reuse. It requests no overclock
  and skips no frames. Sustained 60 FPS at stock clocks remains a target.

## Saves

The normal profile writes `thunder-force-vi.sav` beside the NRO and
keeps the previous distinct save as `thunder-force-vi.sav.bak`.
To import an older card, leave `thunder-force-vi.ps2` in that directory
before the first launch. The original card stays intact.

Enable **AUTO SAVE** in **SAVE/LOAD** and return to the main menu to
persist changes. With autosave off, save manually. Checkpoints keep
settings and recorded progress. A stage in progress cannot be resumed.

If **SAVE ERROR** appears, back up the entire directory, including the
log, temporary file and backup, before recovery. For graphics issues,
see [alternate profiles](docs/BUILD.md#profiles).

## Credits and license

Based on [DevCrashDay/ps22switch](https://github.com/DevCrashDay/ps22switch)
and [exoteric33/ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp).
Thanks to Samir Nuri, the PCSX2 team and the upstream contributors.
See [notices](NOTICE.md) and [license](LICENSE).
