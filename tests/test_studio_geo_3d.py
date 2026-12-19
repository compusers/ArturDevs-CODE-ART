import json,tempfile,unittest
from pathlib import Path
from studio.contract import sha256
from studio.geo_contract import resolve_geo
from studio.geo_draw import paint
from studio.geo_terrain import elevation
from studio.geo_render import generate
from test_studio_geo import fixture

class Geo3D(unittest.TestCase):
    def test_real_perspective_and_terrain(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);s=fixture(p);f=p/s["dataset"];data=json.loads(f.read_text())
            data["features"].append({"type":"Feature","properties":{"role":"building","height_m":60},"geometry":{"type":"Polygon","coordinates":[[[.01,.01],[.03,.01],[.03,.03],[.01,.03],[.01,.01]]]}})
            f.write_text(json.dumps(data));s["dataset_sha256"]=sha256(f)
            terrain=p/"terrain.json";terrain.write_text(json.dumps({"schema":1,"bbox":[-.1,-.1,.1,.1],"heights_m":[[0,100,200],[50,200,300],[100,300,400]]}))
            s.update(mode="3d",camera=[{"time":0,"center":[0,0],"span":.3,"pitch":15,"heading":0},{"time":.5,"center":[.01,.01],"span":.12,"pitch":55,"heading":25}],terrain={"file":terrain.name,"sha256":sha256(terrain),"metadata":s["metadata"],"exaggeration":2},formats=["horizontal"])
            plan=resolve_geo(s,p);self.assertEqual(elevation(plan["terrain"],(0,0)),400)
            self.assertNotEqual(paint(plan,(320,180),0).tobytes(),paint(plan,(320,180),14).tobytes())
            r=generate(s,p,p/"out");self.assertEqual(r["outputs"]["horizontal"]["frames"],15);self.assertEqual(r["terrain"]["sha256"],sha256(terrain))
            terrain.write_text("{}")
            with self.assertRaisesRegex(ValueError,"hash"):resolve_geo(s,p)
if __name__=="__main__":unittest.main()
