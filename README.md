# Thunder Force VI for Nintendo Switch

[Build from your disc](docs/BUILD.md) | [1.0.0-rc1 checks](docs/RELEASE.md) | [Development](docs/DEVELOPMENT.md)

**1.0.0-rc1** is a source-only release candidate for the Japanese PS2
release SLPM-55096. The game and vector programs are recompiled locally.
The runtime still handles the PS2 execution model, IOP, graphics commands,
audio, timing and device services. Switch rendering uses deko3d.

Bring your own original disc image. This repository excludes the game,
disc assets, BIOS, generated game code, model pack, audio and playable NRO.
Keep builds, SD archives, game states and generated files private.

## Install or upgrade

1. Follow the [Windows build guide](docs/BUILD.md). Close the game and
   back up its entire SD folder, including saves and language settings.
2. Extract **one** local ZIP at the SD root. Merge the switch folder.
   For a new install or an old ISO layout such as R90, use the **SD**
   archive. A launch file alone cannot convert an ISO installation.
   For an existing extracted installation from R97 or later use **update**.
   Keep the original SFD files. The game no longer reads an ISO at runtime.
3. Use hbmenu in **Application Mode**. Existing forwarders can keep
   targeting `sdmc:/switch/ps22switch/thunder-force-vi/thunder-force-vi.nro`.

The standard build uses the original models with enhanced player rendering.
If you already have a compatible local ship pack, use the optional
[ship build](docs/BUILD.md#optional-ship-pack) to retain it. The NRO-only
archive from that build assumes the pack and play101 launch settings are
already installed.

## Language and sound

English is the first-run default. Open **GAME SETTING**, select **LANGUAGE**
on the third row and press Right for Russian or Left for English. Return
to the main menu to apply the choice immediately. The next launch reads
`tf6-language.txt`.

Both choices use original game audio. The six endings and credits have
localized text. In play only the stage names get captions. Boss calls and
1UP do not. Old experimental voice files are ignored.

## Controls

- Press + to start. Use the D-pad, A to confirm and B to go back.
- **BUTTON SETTING** changes actions and vibration.
- Click both sticks to toggle the FPS meter. It starts hidden.
- Hold Minus and press Plus for the quick menu. With a valid ship pack,
  press R there for the gallery. L/R select a ship, arrows change the
  view, A/B return and Plus resumes play. Gallery access does not change
  unlocks.

The normal profiles keep AA, 16:9 projection and the system clock policy.
They request no frame skipping. A sustained 60 FPS lock on stock Switch
hardware remains unverified.

## Saves

The game writes `thunder-force-vi.sav` next to the NRO and keeps the
previous distinct save as `thunder-force-vi.sav.bak`. Leave a legacy
`thunder-force-vi.ps2` in that directory before the first launch to
import it if no native save exists. The original card stays intact.

Enable **AUTO SAVE** in **SAVE/LOAD** and return to the main menu.
With autosave off, save manually. Settings and recorded progress persist.
A stage in progress cannot be resumed. If **SAVE ERROR** appears, preserve
the whole folder including temporary files and the log before recovery.

## Credits and license

Based on [DevCrashDay/ps22switch](https://github.com/DevCrashDay/ps22switch)
and [exoteric33/ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp).
Thanks to Samir Nuri, the PCSX2 team and the upstream contributors.
This independent project is unaffiliated with Sega or Nintendo.
See [notices](NOTICE.md) and [license](LICENSE).
