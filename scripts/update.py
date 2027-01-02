"""Create and re-read private SD bundles. Do not upload these files."""
import argparse
import hashlib
import zipfile
from build import ART, TITLE, digest, launch, require
from audit import audit

def package(ships):
    out = ART / ('v1-ships' if ships else 'v1-deko')
    audit(out)
    folder = out / 'package'
    rel = 'switch/ps22switch/' + TITLE + '/'
    base = folder / rel
    nro = rel + TITLE + '.nro'
    config = rel + 'launch.txt'
    update = [nro, config]
    if ships:
        update.append(rel + 'tf6-ships.bin')
    files = {p.relative_to(folder).as_posix(): digest(p)
             for p in sorted(folder.rglob('*')) if p.is_file()}
    require(len(files) == 89 + int(ships), 'Unexpected number of files')
    require(all(n.isascii() and (n in update or n.startswith(rel+'assets/'))
                and not n.lower().endswith(('.iso','.log','.sav','.bak','.ps2','.ru','.state'))
                for n in files), 'Unexpected file')
    require(files[nro] == digest(out/'ps2run.nro'), 'Wrong NRO')
    normal = 'play101' if ships else 'play97'
    require((base/'launch.txt').read_bytes() == launch(normal).encode('ascii'), 'Wrong launch profile')
    for flag in ('PS2_CPU_MHZ=0','PS2_GPU_MHZ=0','PS2_MEM_MHZ=0','TF6_FPS=0',
                 'TF6_AA=1','PS2_PRESENT_SKIP=0','TF6_ASSETS=1','TF6_SAVE=1'):
        require(flag in launch(normal).splitlines(), flag)
    dest = out / 'private'
    dest.mkdir(exist_ok=True)
    for label, profile in [('normal',normal), ('diagnostics','measure101' if ships else 'measure97'),
                           ('original','play97')]:
        path = dest / label / 'launch.txt'
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(launch(profile).encode('ascii'))
    bundles = [('SD',list(files)), ('update',update)]
    if ships:
        bundles.append(('from-r101',[nro]))
    sums = []
    for label, names in bundles:
        archive = dest / ('TF6-1.0.0-rc1-' + label + '.zip')
        if not archive.exists():
            with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
                for name in names:
                    z.write(folder/name,name)
        with zipfile.ZipFile(archive) as z:
            require(sorted(z.namelist()) == sorted(names),'Wrong archive layout')
            for name in names:
                with z.open(name) as src:
                    require(hashlib.file_digest(src,'sha256').hexdigest() == files[name],name)
        sums.append(digest(archive)+'  '+archive.name)
        print('PASS',label,len(names),archive.stat().st_size,flush=True)
    (dest/'SHA256.txt').write_bytes(('\n'.join(sums)+'\n').encode('ascii'))

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--ships',action='store_true',help='Verify v1-ships with the optional local pack')
    package(parser.parse_args().ships)
