"""Local elevation grid with explicit provenance; no remote terrain and no invented heights."""
import math
from pathlib import Path
from studio.contract import fields,number,source,sha256,load
from studio.stock_policy import grant

def validate_terrain(spec,assets):
    fields(spec,("file","sha256","metadata","exaggeration"),("file","sha256","metadata"))
    p=source(assets,spec["file"],(".json",))
    if sha256(p)!=spec["sha256"]:raise ValueError("terrain hash mismatch")
    commercial,_=grant(spec["metadata"],True)
    if not commercial or spec["metadata"]["kind"]!="geo" or spec["metadata"]["provider"] not in ("local","natural-earth","openstreetmap","copernicus"):raise ValueError("terrain licence not eligible")
    obj=load(p);fields(obj,("schema","bbox","heights_m"),("schema","bbox","heights_m"))
    if obj["schema"]!=1 or not isinstance(obj["bbox"],list) or len(obj["bbox"])!=4:raise ValueError("invalid terrain bounds")
    a,b,c,d=[number(x,-180 if i%2==0 else -85,180 if i%2==0 else 85) for i,x in enumerate(obj["bbox"])]
    if not a<c or not b<d or c-a>10 or d-b>10:raise ValueError("terrain supports bounded regional grids")
    h=obj["heights_m"]
    if not isinstance(h,list) or not 2<=len(h)<=41 or not isinstance(h[0],list) or not 2<=len(h[0])<=41 or any(not isinstance(r,list) or len(r)!=len(h[0]) for r in h):raise ValueError("invalid terrain grid shape")
    grid=[[number(v,-500,9000) for v in row] for row in h]
    return {"file":p.relative_to(Path(assets).resolve()).as_posix(),"sha256":spec["sha256"],"metadata":spec["metadata"],"bbox":[a,b,c,d],"heights_m":grid,"exaggeration":number(spec.get("exaggeration",1),.1,8)}

def elevation(terrain,p):
    if terrain is None:return 0
    a,b,c,d=terrain["bbox"];x,y=p
    if not a<=x<=c or not b<=y<=d:return 0
    h=terrain["heights_m"];nx=len(h[0]);ny=len(h)
    u=(x-a)/(c-a)*(nx-1);v=(y-b)/(d-b)*(ny-1)
    i=min(nx-2,math.floor(u));j=min(ny-2,math.floor(v));u-=i;v-=j
    return ((h[j][i]*(1-u)+h[j][i+1]*u)*(1-v)+(h[j+1][i]*(1-u)+h[j+1][i+1]*u)*v)*terrain["exaggeration"]

def cells(terrain):
    h=terrain["heights_m"];a,b,c,d=terrain["bbox"];nx=len(h[0]);ny=len(h)
    for j in range(ny-1):
        for i in range(nx-1):
            pts=[(a+(c-a)*u/(nx-1),b+(d-b)*v/(ny-1),h[v][u]*terrain["exaggeration"]) for u,v in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
            yield pts
