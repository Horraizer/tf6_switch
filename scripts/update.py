"""Build a small SD update. Include no disc or virtual card."""
from build import *
from audit import audit

DEST=ART/'update-r90'
REL=Path('switch/ps22switch')/TITLE
FILES=(TITLE+'.nro','launch.txt')

def verify_update(archive,source):
    wanted={(REL/name).as_posix():digest(source/name) for name in FILES}
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None and sorted(z.namelist())==sorted(wanted),'Unexpected SD update contents')
        for name,sha in wanted.items():
            require(hashlib.sha256(z.read(name)).hexdigest()==sha,'Damaged update')
    return digest(archive)

def make(kind):
    out=ART/('r90-'+kind)
    meta=json.loads((out/'manifest.json').read_text())
    require(meta['backend']==('dk3d' if kind=='deko' else 'nvk'),'Wrong GPU')
    audit(out)
    pkg=out/'package'/REL
    DEST.mkdir(exist_ok=True)
    archive=DEST/('TF6-r90-'+('deko3d' if kind=='deko' else 'nvk')+'-update.zip')
    if not archive.exists():
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for name in FILES:
                z.write(pkg/name,(REL/name).as_posix())
    print('Verified update',archive.name,verify_update(archive,pkg),flush=True)
    evidence=DEST/'builds'/kind
    evidence.mkdir(parents=True,exist_ok=True)
    for name in ('manifest.json','ps2run.elf'):
        if not (evidence/name).exists():
            shutil.copyfile(out/name,evidence/name)
        checked(evidence/name,digest(out/name))
    profiles={name:launch(name) for name in
              ('play88','play87','particles86','fx85','quick79','intro79','quick','measure84','light79','gpu79','resident')}
    profiles['measure90']=launch('measure84')+'TF6_FX=1\nTF6_PARTICLES=1\nTF6_EFFECT_SHADER=1\nTF6_PALETTES=1\n'
    for profile,settings in profiles.items():
        dest=DEST/'profiles'/profile/'launch.txt'
        dest.parent.mkdir(parents=True,exist_ok=True)
        content=settings.encode('ascii')
        if not dest.exists():
            dest.write_bytes(content)
        require(dest.read_bytes()==content,'Profile mismatch')
    return meta['generated_sha256']

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('kind',choices=['deko','nvk','both'])
    kind=ap.parse_args().kind
    if kind=='both':
        require(make('deko')==make('nvk'),'Different generated sources')
    else:
        make(kind)
