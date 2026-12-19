"""Bounded offline GeoJSON and camera contract. Coordinates are supplied data, not inferred."""
from pathlib import Path
from studio.contract import fields,number,string,frames,source,sha256,load
from studio.stock_policy import grant,clean_text
MAX_POINTS=60000
ROLES=("land","water","road","route","building","poi")

def point(x):
    if not isinstance(x,list) or len(x) not in (2,3):raise ValueError("invalid longitude/latitude")
    return [number(x[0],-180,180),number(x[1],-90,90)]

def line(x,min_count=2):
    if not isinstance(x,list) or not min_count<=len(x)<=MAX_POINTS:raise ValueError("invalid geographic line")
    pts=[point(p) for p in x]
    if any(abs(a[0]-b[0])>180 for a,b in zip(pts,pts[1:])):raise ValueError("split antimeridian-crossing features before rendering")
    return pts

def polygon(x):
    if not isinstance(x,list) or not 1<=len(x)<=100:raise ValueError("invalid polygon")
    rings=[line(r,4) for r in x]
    if any(r[0]!=r[-1] for r in rings):raise ValueError("polygon rings must be closed")
    return rings

def geometry(x):
    if not isinstance(x,dict):raise ValueError("invalid GeoJSON geometry")
    t=x.get("type");c=x.get("coordinates")
    if t=="Point":return [("point",point(c))]
    if t=="LineString":return [("line",line(c))]
    if t=="Polygon":return [("polygon",polygon(c))]
    if t in ("MultiPoint","MultiLineString","MultiPolygon"):
        if not isinstance(c,list) or not 1<=len(c)<=2000:raise ValueError("invalid multi-geometry")
        fn,kind={"MultiPoint":(point,"point"),"MultiLineString":(line,"line"),"MultiPolygon":(polygon,"polygon")}[t]
        return [(kind,fn(a)) for a in c]
    raise ValueError("unsupported geometry")

def dataset(path):
    obj=load(path)
    if obj.get("type")!="FeatureCollection" or not isinstance(obj.get("features"),list) or len(obj["features"])>1000:raise ValueError("bounded GeoJSON FeatureCollection required")
    features=[];count=0
    for item in obj["features"]:
        if not isinstance(item,dict) or item.get("type")!="Feature":raise ValueError("invalid GeoJSON feature")
        properties=item.get("properties") or {}
        if not isinstance(properties,dict):raise ValueError("invalid feature properties")
        for kind,coords in geometry(item.get("geometry")):
            count+=1 if kind=="point" else len(coords) if kind=="line" else sum(map(len,coords))
            if count>MAX_POINTS or len(features)>=2000:raise ValueError("geographic complexity exceeds limit")
            role=properties.get("role",{"point":"poi","line":"road","polygon":"land"}[kind])
            if role not in ROLES:raise ValueError("unsupported geographic role")
            if role in ("land","water","building") and kind!="polygon" or role in ("road","route") and kind!="line" or role=="poi" and kind!="point":raise ValueError("role does not match geometry")
            name=properties.get("name","")
            if name:clean_text(name,80)
            height=number(properties.get("height_m",0),0,600) if role=="building" else 0
            features.append({"kind":kind,"coords":coords,"role":role,"name":name,"height_m":height})
    return features

def resolve_geo(obj,assets):
    fields(obj,("schema","mode","dataset","dataset_sha256","metadata","title","formats","quality","duration","camera","route_progress","terrain"),("schema","dataset","dataset_sha256","metadata","formats","duration","camera"))
    if type(obj["schema"]) is not int or obj["schema"]!=1 or obj.get("mode","2d") not in ("2d","3d"):raise ValueError("unsupported geo mode")
    mode=obj.get("mode","2d")
    path=source(assets,obj["dataset"],(".geojson",".json"))
    if sha256(path)!=obj["dataset_sha256"]:raise ValueError("geographic dataset changed")
    commercial,_=grant(obj["metadata"],True)
    if not commercial or obj["metadata"]["kind"]!="geo" or obj["metadata"]["provider"] not in ("local","natural-earth","openstreetmap","copernicus"):raise ValueError("geographic licence not eligible for commercial local rendering")
    formats=obj["formats"]
    if not isinstance(formats,list) or not formats or len(set(formats))!=len(formats) or any(f not in ("horizontal","vertical","square") for f in formats):raise ValueError("invalid geo formats")
    quality=obj.get("quality","full-hd")
    if quality not in ("full-hd","preview"):raise ValueError("invalid quality")
    n=frames(number(obj["duration"],.5,30))
    camera=obj["camera"]
    if not isinstance(camera,list) or not 2<=len(camera)<=30:raise ValueError("invalid camera keyframes")
    keys=[]
    for x in camera:
        fields(x,("time","center","span","pitch","heading"),("time","center","span"))
        t=frames(number(x["time"],0,n/30+.02))
        if t>n or keys and t<=keys[-1]["frame"]:raise ValueError("camera keyframes must be ordered")
        center=point(x["center"]);number(center[1],-85,85)
        if mode=="2d" and ("pitch" in x or "heading" in x):raise ValueError("perspective camera requires 3d mode")
        keys.append({"frame":t,"center":center,"span":number(x["span"],.001,360),"pitch":number(x.get("pitch",35 if mode=="3d" else 0),0,60),"heading":number(x.get("heading",0),-180,180)})
    if keys[0]["frame"]!=0 or keys[-1]["frame"]!=n:raise ValueError("camera must cover entire clock")
    if any(abs(a["center"][0]-b["center"][0])>180 for a,b in zip(keys,keys[1:])):raise ValueError("camera antimeridian crossing unsupported")
    progress=obj.get("route_progress",True)
    if type(progress) is not bool:raise ValueError("route_progress must be boolean")
    title=obj.get("title","")
    if title:clean_text(title,90)
    result={"schema":1,"mode":mode,"dataset":path.relative_to(Path(assets).resolve()).as_posix(),"dataset_sha256":obj["dataset_sha256"],"metadata":obj["metadata"],"dataset_metadata":obj["metadata"],"title":title,"formats":formats,"quality":quality,"frames":n,"camera":keys,"route_progress":progress,"features":dataset(path)}
    if "terrain" in obj:
        if mode!="3d":raise ValueError("terrain requires 3d mode")
        from studio.geo_terrain import validate_terrain
        result["terrain"]=validate_terrain(obj["terrain"],assets)
        credits=list(dict.fromkeys(x for x in (result["metadata"]["credit"],result["terrain"]["metadata"]["credit"]) if x))
        credit=" | ".join(credits)
        if len(credit)>180:raise ValueError("combined geo attribution too long")
        result["metadata"]={**result["metadata"],"credit":credit}
    return result
