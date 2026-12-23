"""Immutable jobs, independent frame ranges, verified checkpoints, atomic delivery."""
import json
import shutil
import subprocess
from pathlib import Path
from PIL import Image
from .camera import size
from .overlay import annotate
from ..contract import sha256,VERSION

def execute(args,timeout=1800):
    try:
        return subprocess.run(args,check=True,timeout=timeout,stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT,text=True,errors='replace').stdout
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(exc.stdout[-1000:]) from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError('3D process timed out, retry same job') from exc

def write(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,sort_keys=True),encoding='utf8')
    tmp.replace(path)

def verified(folder,i,dimensions):
    png=folder/f'{i:05}.png'
    try:
        data=json.loads(png.with_suffix('.ok').read_text())
        if data!=[sha256(png),sha256(png.with_suffix('.json'))]:
            return False
        with Image.open(png) as im:
            im.verify()
            return im.size==dimensions
    except (OSError,ValueError,SyntaxError):
        return False

def encode(folder,count,dims):
    dest=folder/'scene.part.mp4'
    execute(['ffmpeg','-v','error','-y','-framerate','30','-i',str(folder/'%05d.png'),
             '-frames:v',str(count),'-vf','hqdn3d=5:4:4:3','-pix_fmt','yuv420p',
             '-c:v','libx264','-crf','17','-movflags','+faststart',str(dest)])
    data=json.loads(execute(['ffprobe','-v','error','-count_frames','-select_streams','v:0',
            '-show_streams','-of','json',str(dest)]))['streams'][0]
    if (data['width'],data['height'])!=dims or int(data['nb_read_frames'])!=count:
        raise ValueError('3D delivery verification failed')
    dest.replace(folder/'scene.mp4')

def render(s,output,start=0,end=None,chunk=30,assemble=True):
    binary=shutil.which('blender')
    if not binary:
        raise ValueError('install Blender 4.3')
    n=s['frames']
    end=n if end is None else end
    if not 0<=start<end<=n or not 1<=chunk<=120:
        raise ValueError('invalid range or chunk')
    worker=Path(__file__).with_name('worker.py').resolve()
    info={'version':VERSION,'scene':s,'blender':execute([binary,'-v'],20).splitlines()[0],
          'sources':{p.name:sha256(p) for p in worker.parent.glob('*.py')}}
    root=output.resolve()
    root.mkdir(parents=True,exist_ok=True)
    job=root/'job.json'
    if any(p.is_symlink() for p in root.iterdir()):
        raise ValueError('symlink in job')
    if job.exists():
        if json.loads(job.read_text())!=info or json.loads((root/'scene.json').read_text())!=s:
            raise ValueError('different project or engine, choose a new directory')
    elif any(root.iterdir()):
        raise ValueError('not an empty 3D job')
    else:
        write(root/'scene.json',s)
        write(job,info)
    dims=size(s)
    missing=[i for i in range(start,end) if not verified(root,i,dims)]
    for pos in range(0,len(missing),chunk):
        batch=missing[pos:pos+chunk]
        execute([binary,'-b','--factory-startup','--disable-autoexec','-t','4',
                 '--python-exit-code','1','-P',str(worker),'--',str(root),*map(str,batch)])
        for i in batch:
            src=root/f'{i:05}.png'
            pts=src.with_suffix('.json')
            tmp=root/f'{i:05}.part.png'
            annotate(src,tmp,s,json.loads(pts.read_text()),i/max(1,n-1))
            tmp.replace(src)
            write(src.with_suffix('.ok'),[sha256(src),sha256(pts)])
    if not all(verified(root,i,dims) for i in range(start,end)):
        raise ValueError('invalid segment')
    result={'directory':str(root),'built':len(missing),'reused':end-start-len(missing),'range':[start,end]}
    if assemble and start==0 and end==n:
        if s['kind']=='balance':
            from .physics import samples
            write(root/'telemetry.json',samples(s))
        encode(root,n,dims)
        result.update(video=str(root/'scene.mp4'),sha256=sha256(root/'scene.mp4'))
        write(root/'delivery.json',result)
    return result
