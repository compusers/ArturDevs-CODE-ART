import json,tempfile,unittest
from pathlib import Path
from studio.contract import sha256
from studio.geo_contract import resolve_geo
from studio.geo_draw import paint,camera_at
from studio.geo_render import generate
from studio.stock_catalog import register
from test_studio_stock import metadata

def fixture(p):
    f=p/"map.geojson"
    data={"type":"FeatureCollection","features":[
      {"type":"Feature","properties":{"role":"land"},"geometry":{"type":"Polygon","coordinates":[[[-1,-1],[1,-1],[1,1],[-1,1],[-1,-1]]]}},
      {"type":"Feature","properties":{"role":"route"},"geometry":{"type":"LineString","coordinates":[[-.5,-.2],[0,.2],[.5,.4]]}},
      {"type":"Feature","properties":{"role":"poi","name":"Punto de prueba"},"geometry":{"type":"Point","coordinates":[.2,.1]}}]}
    f.write_text(json.dumps(data))
    m={**metadata("local","owned-geo","geo","Datos de prueba"),"source_url":"","license_url":""}
    return {"schema":1,"dataset":f.name,"dataset_sha256":sha256(f),"metadata":m,"title":"Mapa de prueba","quality":"preview","formats":["horizontal","vertical"],"duration":.5,"camera":[{"time":0,"center":[0,0],"span":3},{"time":.5,"center":[.2,.1],"span":1.5}]}
class Geo(unittest.TestCase):
    def test_contract_and_visual_motion(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);s=fixture(p);plan=resolve_geo(s,p)
            self.assertNotEqual(paint(plan,(320,180),0).tobytes(),paint(plan,(320,180),14).tobytes())
            self.assertAlmostEqual(camera_at(plan["camera"],15)["span"],1.5)
            for invalid in ({**s,"dataset_sha256":"0"*64},{**s,"camera":[{"time":0,"span":1,"center":[500,0]},s["camera"][1]]},{**s,"mode":"4d"}):
                with self.assertRaises(ValueError):resolve_geo(invalid,p)
    def test_real_dual_export_and_ingest(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);s=fixture(p)
            r=generate(s,p,p/"out",p/"cache")
            self.assertEqual({x["frames"] for x in r["outputs"].values()},{15})
            self.assertEqual(r["outputs"]["horizontal"]["size"],(640,360))
            self.assertEqual(r["outputs"]["vertical"]["size"],(360,640))
            m=json.loads((p/"out/horizontal-metadata.json").read_text())
            a=p/"assets";a.mkdir();rec=register(p/"out/horizontal.mp4",a,a/"cat.json",m)
            self.assertEqual(rec["metadata"]["kind"],"geo")
            r2=generate(s,p,p/"again",p/"cache");self.assertGreaterEqual(r2["reused"],4)
            self.assertEqual(r["outputs"]["horizontal"]["sha256"],r2["outputs"]["horizontal"]["sha256"])
if __name__=="__main__":unittest.main()
