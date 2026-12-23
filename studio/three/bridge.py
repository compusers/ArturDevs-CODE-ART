"""Offline scenes. Only our worker runs in Blender. Input is declarative."""
import json
import shutil
import subprocess
from pathlib import Path

KINDS = {'model','architecture','crank','flow','balance'}

def validate(scene):
    if not isinstance(scene, dict) or set(scene)-{'kind','frames','format','quality','radius','camera','explode','cutaway','rooms','walls','width','depth','height','mark','label','medium','angle','gain','damping'}:
        raise ValueError('unknown 3D fields')
    if scene.get('kind') not in KINDS:
        raise ValueError('unsupported model')
    n = scene.get('frames')
    if type(n) is not int or not 1 <= n <= 18000:
        raise ValueError('invalid frame count')
    if type(scene.get('radius',.65)) not in (float,int) or not .3 <= scene.get('radius',.65) <= 1: raise ValueError('invalid radius')
    if scene.get('camera','orbit') not in ('orbit','detail','front','plan','follow','reveal'): raise ValueError('invalid camera')
    from .camera import size
    size(scene)
    for k in ['explode','cutaway']:
        if type(scene.get(k,False)) is not bool: raise ValueError(k)
    if scene['kind']=='architecture':
        from .architecture import check
        check(scene)
    if 'mark' in scene:
        from .models import BUILD
        if scene['mark'] not in {p['name'] for p in BUILD[scene['kind']](scene,0)}: raise ValueError('mark')
    if not isinstance(scene.get('label',''),str) or len(scene.get('label',''))>40: raise ValueError('label')
    if scene.get('medium','datos') not in ('eléctrico','hidráulico','datos'): raise ValueError('medium')
    from .architecture import scalar
    for key,lo,hi in [('angle',-60,60),('gain',0,100),('damping',0,20)]:
        if key in scene: scalar(scene[key],lo,hi)
    return scene

def run(scene, output):
    validate(scene)
    binary = shutil.which('blender')
    if not binary:
        raise ValueError('install Blender 4.3')
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    (output/'scene.json').write_text(json.dumps(scene))
    subprocess.run([binary,'-b','--factory-startup','--disable-autoexec','-t','4',
                    '--python-exit-code','1','-P',str(Path(__file__).with_name('worker.py').resolve()),
                    '--',str(output)],check=True,timeout=1800,stdout=subprocess.DEVNULL)
    if scene["kind"]=="balance":
        from .physics import samples
        (output/"telemetry.json").write_text(json.dumps(samples(scene)))
    from .overlay import annotate
    for i in range(scene["frames"]):
        src=output/f"{i:05}.png"
        annotate(src,src,scene,json.loads(src.with_suffix(".json").read_text()),i/max(1,scene["frames"]-1))
    return {'directory':str(output),'frames':scene['frames']}
