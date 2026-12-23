import json
import sys
from pathlib import Path
import bpy

root = Path(sys.argv[sys.argv.index('--')+1])
spec = json.loads((root/'scene.json').read_text())
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 4
scene.cycles.use_denoising = False
scene.render.resolution_percentage = 100
scene.render.resolution_x, scene.render.resolution_y = 640,360
scene.render.fps = 30
for i in range(spec['frames']):
    scene.frame_set(i)
    bpy.data.objects['Cube'].rotation_euler.z = i/30
    scene.render.filepath = str(root/f'{i:05}.png')
    bpy.ops.render.render(write_still=True)
