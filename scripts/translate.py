import argparse, hashlib, os, struct, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORK = ROOT / 'upstream/switch'
ISO = '111fc8e7a472aa15305c7cb47b5da780bead2ea031de21ed05bc200984fa9568'
ELF = '6158fca347910b7947470af3757fe338825908bbd3e1a302477fda7e4a513144'
BOOT = 'SLPM_550.96'
GAME = FORK / 'games/tf6'
ROUTE = ["240:circle","420:circle","700:circle","940:start","1200:circle","1500:start","1800:circle","2100:start","2350:circle","2550:start","2750:circle","3050:circle","3300:start","3600:circle","3900:circle","4200:circle","4600:start","5000:circle","5500:circle","6100:cross:8400","6200:circle:180","7400:up:40","7800:down:40","8500:square:90","9250:circle:30","9800:right:30","10300:left:45","11000:triangle:90","13300:circle","13700:circle","14200:circle"]

def digest(path):
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def require(ok, why):
    if not ok:
        raise RuntimeError(why)

def checked(path, expected):
    require(digest(path) == expected, f'Input mismatch: {path}')

def entries(elf):
    checked(elf, ELF)
    data = elf.read_bytes()
    ph = struct.unpack_from('<I', data, 28)[0]
    kind, offset, va, _, size, _, flags, _ = struct.unpack_from('<8I', data, ph)
    table = 0x28ec60
    require(kind == 1 and flags & 1 and va <= table < va+size-279, 'Invalid LOAD')
    values = struct.unpack_from('<70I', data, offset+table-va)
    require(values[-1] == 0 and len(set(values)) == 70, 'Invalid table')
    require(all(va <= p < table and not p % 4 for p in values[:-1]), 'Invalid code address')
    # Stage 5 dispatches a second callback through the script at 0x1db97c.
    # The small tail-call wrapper is not reached by the normal explorer.
    require(struct.unpack_from('<3I',data,offset+0x1d7d00-va)==(0x3c05001d,0x0804fa78,0x24a575f0),'Wrong stage 5 callback')
    return set(values[:-1]) | {0x1d7d00}

def translate(iso, frames=15000):
    checked(iso, ISO)
    GAME.mkdir(parents=True, exist_ok=True)
    disc = GAME/'disc.iso'
    if disc.exists():
        checked(disc, ISO)
    # Use a local copy even when a hard link to the original would work.
    else:
        import shutil
        shutil.copyfile(iso, disc)
        checked(disc, ISO)
    subprocess.run([sys.executable, '-I', 'scripts/disc.py', 'extract', disc, GAME/'disc', 'SYSTEM.CNF', BOOT], cwd=FORK, check=True)
    addrs = entries(GAME/'disc'/BOOT)
    path = GAME/'entries.txt'
    if path.exists():
        addrs.update(int(v,16) for v in path.read_text().split())
    path.write_text(''.join(f'{p:x}\n' for p in sorted(addrs)), encoding='ascii')
    bash = Path(os.environ['ProgramFiles'])/'Git/bin/bash.exe'
    cmd = [bash,'scripts/port.sh','tf6',iso.as_posix(),'--native-only','--frames',str(frames),'--rounds','12']
    for press in ROUTE:
        cmd.extend(['--press',press])
    print(subprocess.list2cmdline(cmd), flush=True)
    subprocess.run(cmd, cwd=FORK, check=True)
    require(f'stopped after {frames} frames' in (GAME/'explore.log').read_text(errors='replace'), 'Explore incomplete')

if __name__ == '__main__':
    translate(Path(sys.argv[1]).resolve())
