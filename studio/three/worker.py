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
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from studio.three.models import PALETTE, BUILD
from mathutils import Vector

bpy.data.objects.remove(bpy.data.objects['Cube'],do_unlink=True)
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.035,.06,.09,1)
for loc,power in [((3,-4,7),850),((-4,1,5),600),((0,5,7),850)]:
    bpy.ops.object.light_add(type='AREA',location=loc)
    lamp=bpy.context.object
    lamp.rotation_euler=(-lamp.location).to_track_quat('-Z','Y').to_euler()
    lamp.data.energy=power*(.42 if spec["kind"]=="architecture" else 1)
    lamp.data.size=9
materials={}
for name,rgb in PALETTE.items():
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*rgb,1)
    m.metallic=.68 if name in ('copper','steel') else .05
    m.roughness=.31
    materials[name]=m

objects={}
def draw(p):
    key=p['name']
    if key not in objects:
        if p['shape']=='box':
            bpy.ops.mesh.primitive_cube_add(size=1)
        else:
            bpy.ops.mesh.primitive_cylinder_add(vertices=6 if p['shape']=='bolt' else 64,radius=.5,depth=1)
        ob=objects[key]=bpy.context.object
        ob.name=key
        bevel=ob.modifiers.new('Edge','BEVEL')
        bevel.width=.025
        bevel.segments=3
    ob=objects[key]
    ob.location=p['xyz']
    ob.scale=p['size']
    ob.rotation_euler=p['rotation']
    ob.active_material=materials[p['color']]
    ob.hide_render=False

from studio.three.camera import pose,size
scene.render.resolution_x,scene.render.resolution_y=size(spec)
scene.camera.data.type="ORTHO"
scene.cycles.samples={"draft":4,"hd":12,"full":24}[spec.get("quality","draft")]
scene.cycles.seed=0
for i in map(int,sys.argv[sys.argv.index("--")+2:]):
    scene.frame_set(i)
    t=i/max(1,spec['frames']-1)
    for ob in objects.values():
        ob.hide_render=True
    for p in BUILD[spec['kind']](spec,t):
        draw(p)
    target,direction,scale=pose(spec,t)
    scene.camera.location=Vector(target)+Vector(direction)*50
    scene.camera.rotation_euler=(-Vector(direction)).to_track_quat("-Z","Y").to_euler()
    scene.camera.data.ortho_scale=scale
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    points={}
    for key,ob in objects.items():
        if not ob.hide_render:
            anchor=ob.matrix_world.translation.copy()
            if key.startswith("room"):
                anchor.z=objects["wall0"].scale.z+.06
            v=world_to_camera_view(scene,scene.camera,anchor)
            points[key]=[v.x*scene.render.resolution_x,(1-v.y)*scene.render.resolution_y]
    (root/f"{i:05}.json").write_text(json.dumps(points))
    scene.render.filepath=str(root/f'{i:05}.png')
    bpy.ops.render.render(write_still=True)
