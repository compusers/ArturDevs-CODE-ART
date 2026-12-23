"""Offline scenes. Only our worker runs in Blender. Input is declarative."""
import json
import shutil
import subprocess
from pathlib import Path

KINDS = {'model','architecture','crank'}

def validate(scene):
    if not isinstance(scene, dict) or set(scene)-{'kind','frames','format','quality','radius','camera','explode','cutaway','rooms','walls','width','depth','height'}:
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
    return {'directory':str(output),'frames':scene['frames']}
