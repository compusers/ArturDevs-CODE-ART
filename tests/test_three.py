import unittest
from studio.three.bridge import validate

class Technical(unittest.TestCase):
    def test_contract(self):
        for bad in [0,False,18001,3.5]:
            self.assertRaises(ValueError,validate,dict(kind='model',frames=bad))
        self.assertRaises(ValueError,validate,dict(kind='model',frames=3,script='bad'))

    def test_radius(self):
        from studio.three.models import model
        parts=list(model({'radius':.45},0))
        self.assertEqual(parts[2]['size'][0],.9)
        self.assertEqual(len(parts),len({p['name'] for p in parts}))

    def test_camera(self):
        from studio.three.camera import size,pose
        self.assertEqual(size(dict(format='vertical',quality='full')),(1080,1920))
        self.assertNotEqual(pose({},.5),pose({},0))
        self.assertLess(pose({'camera':'detail'},.5)[2],pose({},0)[2])

    def test_explosion(self):
        from studio.three.models import model
        z=lambda t:list(model({'explode':True},t))[4]['xyz'][2]
        self.assertEqual(z(0),z(1))
        self.assertGreater(z(.5),z(0))
        self.assertNotIn('ring1',[p['name'] for p in model({'cutaway':True},.5)])

    def test_plan(self):
        from pathlib import Path
        import json
        from studio.three.models import architecture
        s=validate(json.loads(Path('examples/three/home.json').read_text()))
        self.assertEqual(sum(a*b for _,x,y,a,b in s['rooms']),80)
        self.assertEqual(list(architecture(s,1))[-1]['size'][2],2.7)
        self.assertRaises(ValueError,validate,dict(s,rooms=s['rooms']*2))
        self.assertRaises(ValueError,validate,dict(s,walls=[[0,0,11,3]]))

    def test_link(self):
        from studio.three.models import crank
        from math import hypot
        for i in range(31):
            _,pin,rod,piston,_=crank({},i/30)
            self.assertAlmostEqual(hypot(pin['xyz'][0]-piston['xyz'][0],pin['xyz'][2]-1),rod['size'][0])

    def test_anchor(self):
        validate(dict(kind='crank',frames=10,mark='pin'))
        self.assertRaises(ValueError,validate,dict(kind='crank',frames=10,mark='bad'))

    def test_pulse(self):
        from studio.three.models import flow
        for i in range(101):
            self.assertEqual(sum(p['name']=='pulse' for p in flow({},i/100)),1)

    def test_stability(self):
        from studio.three.physics import trajectory
        self.assertLess(abs(trajectory(180,30,3,24)[-1][0]),.001)
        self.assertGreater(trajectory(180,30,0,0)[-1][0],1)
        self.assertEqual(trajectory(2,0,3,24)[1],(0,0))

    def test_telemetry(self):
        from studio.three.physics import samples
        a=samples(dict(frames=31,angle=22.5))
        self.assertEqual(a[0]['deg'],22.5)
        self.assertLess(a[1]['deg_s'],0)
        self.assertEqual(a[30]['seconds'],1)

    def test_viewer(self):
        from studio.three.interactive import export
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp:
            dest=Path(tmp)/'lab.html'
            export(dict(kind='model',frames=3,label='</script>'),dest)
            self.assertEqual(dest.read_text().count('</script>'),1)

    def test_cache(self):
        from studio.three.render import verified,write,sha256
        from PIL import Image
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as d:
            root=Path(d)
            png=root/'00000.png'
            info=root/'00000.json'
            Image.new('RGB',(10,10)).save(png)
            write(info,{})
            write(root/'00000.ok',[sha256(png),sha256(info)])
            self.assertTrue(verified(root,0,(10,10)))
            self.assertFalse(verified(root,0,(11,10)))
            write(info,{'x':5})
            self.assertFalse(verified(root,0,(10,10)))

    def test_ranges(self):
        from studio.three.bridge import run
        from pathlib import Path
        from unittest.mock import patch
        with patch('shutil.which',return_value='blender'):
            self.assertRaises(ValueError,run,dict(kind='model',frames=5),Path('bad'),start=2,end=1)
