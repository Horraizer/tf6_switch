# Build 1.0.0-rc1 on Windows

Use a local Windows x64 PC with AVX2 and Vulkan support. The tested path
uses Git for Windows, Git Bash, Python 3.12, CMake, Ninja, LLVM MinGW,
WSL2 and Docker in WSL. Use a short, space-free ASCII path on a drive
visible under /mnt in WSL. Keep the ISO outside the source directory.

Use a fresh checkout for 1.0.0-rc1. The runtime patch and the generated
language pages changed since R90. A previous SD installation can be
updated separately after the build. See [1.0.0-rc1 changes](RELEASE.md).

## Inputs

Only the original Japanese PS2 release is supported. The build checks the
disc and boot program before translating them. Supply your own files.

| File | SHA-256 |
| --- | --- |
| ISO, 1902477312 bytes | `111fc8e7a472aa15305c7cb47b5da780bead2ea031de21ed05bc200984fa9568` |
| SLPM_550.96 | `6158fca347910b7947470af3757fe338825908bbd3e1a302477fda7e4a513144` |

Install Git in its default location. The adapter makes one local commit
inside the upstream checkout. If Git has no default author, run
`git -C upstream/switch config user.name "Local Builder"` and
`git -C upstream/switch config user.email "builder@example.invalid"`
after cloning the runtime and before running the adapter.

Ensure `python`, `py -3.12`, `cmake` and `ninja` are on PATH.
The text generator uses the locally installed Arial
Narrow Bold font at `C:/Windows/Fonts/ARIALNB.TTF`.

## Prepare the source

The following commands assume a working Docker daemon inside your WSL2
distribution. The Docker client in WSL must be able to bind mount your
Windows drive. Git Bash runs only the native setup and translation steps.

Run the commands below in PowerShell. Adjust the ISO location and set
TF6_DISTRO to the name shown by `wsl --list --quiet`. Keep these variables
in the same shell for all steps. Stop if any command reports an error.

```powershell
git clone -c core.autocrlf=false --branch v1.0.0-rc1 https://github.com/Horraizer/tf6_switch.git
Set-Location tf6_switch
$env:TF6_DISTRO = 'Ubuntu'
$iso = 'C:/Games/TF6.iso'
wsl -d $env:TF6_DISTRO --exec docker version
py -3.12 -m pip install Pillow==12.3.0
New-Item -ItemType Directory -Force artifacts
git clone -c core.autocrlf=false https://github.com/DevCrashDay/ps22switch.git upstream/switch
git -C upstream/switch switch -c tf6-nx f7b7c20483ada94bd8c04d3c471853e9f2730561
py -3.12 -B scripts/adapt.py
py -3.12 -B scripts/smoke.py
```

The patch step checks the exact parent, applies the runtime changes and
verifies the resulting Git tree before committing locally. The smoke test
requires no ISO, SDK or console. Run the rest only if you have the disc.

## SDK and compiler

The deko3d build still uses the NVK SDK package for port libraries and
headers. The scripts check the pinned SDK archive before use.

```powershell
Invoke-WebRequest 'https://github.com/mstorsjo/llvm-mingw/releases/download/20260908/llvm-mingw-20260908-ucrt-x86_64.zip' -OutFile artifacts/llvm.zip
Invoke-WebRequest 'https://github.com/DevCrashDay/OpenTrickyNX/releases/download/nvk-sdk/mesa-switch-nvk-sdk.zip' -OutFile artifacts/nvk.zip
if ((Get-FileHash artifacts/llvm.zip).Hash -ne '1bcf74d06b724aeecaa6412ca85f5b26fb1da770e7cdcefa9263c9c5c3ad34b6') { throw 'LLVM archive mismatch' }
if ((Get-FileHash artifacts/nvk.zip).Hash -ne '21ce635c10411bf243629df089cd76c1056e171ea0120c93c8c70b9acafa0353') { throw 'SDK archive mismatch' }
Expand-Archive -LiteralPath artifacts/llvm.zip -DestinationPath artifacts
$bin = (Resolve-Path artifacts/llvm-mingw-20260908-ucrt-x86_64/bin).Path
$env:Path = "$bin;$env:Path"
wsl -d $env:TF6_DISTRO --exec docker pull devkitpro/devkita64@sha256:1fc388c3a0d34bd2045a6dadcb1020e069d5f876a187fd705de14b4440c00282
```

## First build

The local explorer validates the boot executable, records VU programs and
translates the game. The next two scripts generate language pages and
configure the Vulkan host. Keep the Windows session active. IOP training
runs on the host and the generated profile must pass a hash check.

```powershell
$env:Path = (py -3.12 -c "import os,sys;print(os.path.dirname(sys.executable))") + ";" + $env:Path
$env:PS2_JOBS = '8'
py -3.12 -B scripts/translate.py $iso
py -3.12 -B scripts/r4.py
py -3.12 -B scripts/prepare_host.py
py -3.12 -B scripts/r5.py
py -3.12 -B scripts/check.py
.\build.cmd --reuse --iso $iso --backend dk3d --profile play97 --jobs 8 --output artifacts/v1-deko
py -3.12 -B scripts/update.py
```

Use --reuse only with the translation generated above. The wrapper repeats
the VU, localization and IOP checks, assembles the private source archive,
builds in a network-disabled container, then extracts the game files from
your ISO. The verifier reconstructs the logical disc hash, checks executable
metadata, linked code and shaders, and reads back every ZIP entry.

If SDL2 development files are missing, run
`bash scripts/setup.sh --native-only` from upstream/switch in Git Bash.
Return to the root and reconfigure the host. If the compiler or profile
check fails, check the exact input and training logs before trying again.
Keep the checks enabled. Each cross-build needs a fresh output directory.
Preserve failed logs and move a previous output aside before retrying.

## Optional ship pack

A standard source build requires no extra models. If you already have
the compatible private pack, put it at `artifacts/r101-dev/tf6-ships.bin`.
The pack and Blender projects are not available from this repository.
The optional export scripts expect Blender 5.1, NumPy and the private
projects in sibling folders ../Phoenix-Blender, ../Rynex-R-Blender and
../Syrinx-Blender, named after their respective ships. Only when rebuilding
the pack locally, run these three commands before testing it.

```powershell
py -3.12 -B scripts/assets91.py $iso artifacts/r91-host/assets
py -3.12 -B scripts/hull_source.py artifacts/r91-host/assets
blender --background --factory-startup --python-exit-code 1 --python scripts/hull_bake.py
```

After the first-build steps through check.py, use the following commands
in place of the standard build and update commands.

```powershell
py -3.12 -B scripts/ships101_test.py
.\build.cmd --reuse --iso $iso --backend dk3d --profile play101 --jobs 8 --output artifacts/v1-ships
py -3.12 -B scripts/update.py --ships
```

## SD layout

Use `artifacts/v1-deko/private/` for standard builds or
`artifacts/v1-ships/private/` for builds with the optional pack.
Close the game, back up the SD folder and extract **one** archive at the
SD root. Allow replacement of matching files. Never delete a save to update.

| Archive suffix | Use |
| --- | --- |
| SD.zip | New install or upgrade from an ISO layout such as R90 |
| update.zip | Existing extracted assets from R97 or later |
| from-r101.zip | NRO only, ship build with matching pack and play101 settings already on the SD |

```text
switch/ps22switch/thunder-force-vi/
    thunder-force-vi.nro
    launch.txt
    assets/
        SLPM_550.96
        disc_manifest.tsv
        disc_meta.bin
        ...
    tf6-ships.bin     (optional)
```

The ISO can remain on your PC. The active launch file must reference
assets/disc_manifest.tsv. An old ISO or disc folder on the SD is ignored.
Existing saves and tf6-language.txt are outside the archive inventory.
The same directory layout is available uncompressed inside package/.
The ELF, NRO, private source.zip, cross.log and manifest.json stay in
the build directory. Do not publish any build output.

## Profiles

Copy one launch.txt next to the NRO and restart. The normal folder
restores play97 or play101, depending on the build. Diagnostics uses
measure97 or measure101. Original uses play97 without the ship pack.
All keep system clocks, smoothing and the FPS meter hidden by default.
Click both sticks to toggle the meter. Use normal for play and collect
diagnostic logs only for repeatable issues. Back up ps2run.log before
another launch. See the [device checks](RELEASE.md).
