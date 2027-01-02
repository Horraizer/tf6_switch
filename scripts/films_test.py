"""Offline subtitle checks for both languages. Needs local assets and FFmpeg."""
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from build import ART, FORK, ROOT, require

movies = Path(sys.argv[1]).resolve() / 'MEDIA/MOVIE'
env = {k:v for k,v in os.environ.items() if not k.startswith(('TF6_', 'PS2_'))}
with tempfile.TemporaryDirectory(dir=ART, prefix='subtitle-') as name:
    d = Path(name)
    exe = d/'movie.exe'
    sp.run(['clang++','-std=c++20','-O2','-I'+str(FORK/'runtime/include'),
            ROOT/'scripts/movie72_test.cpp','-o',exe],check=True,env=env)
    for lang in ('en','ru'):
        (d/'tf6-language.txt').write_bytes(lang.encode('ascii'))
        for title in ('BEND','NEND','GEND00','GEND01','GEND02','GEND03','STAFF'):
            src = movies/(title+'.SFD')
            n = int(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-count_packets',
                    '-show_entries','stream=nb_read_packets','-of','default=nw=1:nk=1',src],env=env))
            require(n>0, 'Empty stream')
            with sp.Popen(['ffmpeg','-nostdin','-loglevel','error','-i',src,'-an','-vf','settb=1/30,setpts=N','-fps_mode','passthrough','-enc_time_base','1:30',
                           '-pix_fmt','rgb24','-f','rawvideo','pipe:1'],stdout=sp.PIPE,env=env) as proc:
                try:
                    msg = sp.check_output([exe,src.name,str(n)],cwd=d,env=env,stdin=proc.stdout)
                finally:
                    proc.stdout.close()
                require(proc.wait()==0,'Movie decode '+title)
                require((src.name+' pictures '+str(n)+' ').encode() in msg, 'Missing result')
                print(lang,msg.decode().strip(),flush=True)
