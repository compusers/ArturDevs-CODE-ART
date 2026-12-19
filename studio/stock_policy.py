"""Conservative, provider-specific catalogue contract for local audiovisual production."""
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from studio.contract import fields, boolean, string, load, source, sha256, FORMATS

VIDEO_EXTENSIONS=(".mp4",".mov",".mkv",".webm",".m4v")
# Explicitly supported grants only. A licence name is not proof of rights.
GRANTS={
 ("local","owned"): (True,False,"original"),
 ("local","owned-geo"): (True,False,"geo"),
 ("pixabay","pixabay-content"): (True,False,"stock"),
 ("pexels","pexels"): (True,False,"stock"),
 ("videezy","videezy-standard"): (True,True,"stock"),
 ("mixkit","mixkit-free"): (True,False,"stock"),
 ("mixkit","mixkit-restricted"): (False,False,"stock"),
 ("wikimedia","cc0"): (True,False,"stock"),
 ("wikimedia","cc-by-4.0"): (True,True,"stock"),
 ("natural-earth","public-domain"): (True,False,"geo"),
 ("openstreetmap","odbl-1.0"): (True,True,"geo"),
 ("copernicus","sentinel-open"): (True,True,"geo"),
 ("google-earth","google-earth-film"): (False,True,"geo"),
}
DEFAULT={"external":True,"geo":True,"native_orientation":True,"purpose":"commercial","budget":"free"}

def safe_url(value):
    value=string(value,500)
    u=urlsplit(value)
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.port not in (None,443) or u.query or u.fragment:
        raise ValueError("license evidence URL must be public HTTPS without credentials/query")
    return value

def clean_text(value,limit):
    value=string(value,limit)
    if any(ord(c)<32 or c in "{}\\" for c in value):
        raise ValueError("unsafe attribution or metadata text")
    return value

def grant(metadata,component=False):
    keys=("provider","license","kind","asset_id","author","source_url","license_url","reviewed","review_date","credit","tags","rights_confirmed","cost")
    fields(metadata,keys+("components",),keys)
    if component and "components" in metadata:raise ValueError("nested provenance components unsupported")
    provider=clean_text(metadata["provider"],40); licence=clean_text(metadata["license"],40)
    rule=GRANTS.get((provider,licence))
    if not rule or rule[2]!=metadata["kind"]:raise ValueError("unsupported or ambiguous licence")
    commercial,required,_=rule
    for k in ("asset_id","author"):clean_text(metadata[k],120)
    if metadata["cost"]!="free":raise ValueError("only free resources are supported")
    if not boolean(metadata["reviewed"]) or not boolean(metadata["rights_confirmed"]):
        raise ValueError("licence and relevant third-party rights require explicit review")
    try:date.fromisoformat(metadata["review_date"])
    except (ValueError,TypeError):raise ValueError("invalid review date") from None
    if provider=="local":
        if metadata["source_url"]!="" or metadata["license_url"]!="":raise ValueError("owned local media has no provider URL")
    else:
        safe_url(metadata["source_url"]);safe_url(metadata["license_url"])
    credit=metadata["credit"]
    if credit!="":clean_text(credit,180)
    if required and not credit:raise ValueError("required attribution missing")
    if provider=="openstreetmap" and ("OpenStreetMap" not in credit or "openstreetmap.org/copyright" not in credit):raise ValueError("OSM attribution and licence link required")
    if provider=="videezy" and "Videezy" not in credit:raise ValueError("Videezy attribution missing")
    if provider=="google-earth" and "Google Earth" not in credit:raise ValueError("Google Earth attribution missing")
    tags=metadata["tags"]
    if not isinstance(tags,list) or len(tags)>50:raise ValueError("invalid tags")
    for tag in tags:clean_text(tag,80)
    if "components" in metadata:
        items=metadata["components"]
        if not isinstance(items,list) or not 1<=len(items)<=4:raise ValueError("invalid provenance components")
        for item in items:
            fields(item,("sha256","metadata"),("sha256","metadata"))
            if not isinstance(item["sha256"],str) or not re.fullmatch("[0-9a-f]{64}",item["sha256"]):raise ValueError("invalid component hash")
            cc,cr=grant(item["metadata"],True);commercial=commercial and cc;required=required or cr
            if cr and item["metadata"]["credit"] not in credit:raise ValueError("component attribution missing")
    return commercial,required

def policy(obj,root):
    fields(obj,(*DEFAULT,"catalog"),("catalog",))
    p={**DEFAULT,**obj}
    for k in ("external","geo","native_orientation"):boolean(p[k])
    if p["purpose"] not in ("commercial","educational","entertainment") or p["budget"]!="free":
        raise ValueError("unsupported asset use or budget")
    path=source(root,p["catalog"],(".json",))
    p["catalog"]=path.relative_to(Path(root).resolve()).as_posix()
    return p

def display_dimensions(v):
    w,h=v["width"],v["height"]
    rotation=next((x.get("rotation",0) for x in v.get("side_data_list",[]) if x.get("side_data_type")=="Display Matrix"),v.get("tags",{}).get("rotate",0))
    try:r=float(rotation)
    except (TypeError,ValueError):raise ValueError("invalid display rotation") from None
    if r % 90:raise ValueError("nonorthogonal display rotation unsupported")
    if int(r)%180:w,h=h,w
    sar=v.get("sample_aspect_ratio","1:1")
    if sar not in ("1:1","0:1","N/A",None):raise ValueError("strict orientation requires square pixels")
    return w,h

def orientation(v):
    w,h=display_dimensions(v)
    # Strict aspect ratio, not simply landscape/portrait; no cross-format crop.
    for name,(x,y) in FORMATS.items():
        if w*y==h*x:return name
    return "other"

def catalog(path):
    doc=load(path);fields(doc,("schema","entries"),("schema","entries"))
    if type(doc["schema"]) is not int or doc["schema"]!=1 or not isinstance(doc["entries"],list) or len(doc["entries"])>500:
        raise ValueError("invalid media catalogue")
    result={}
    for row in doc["entries"]:
        fields(row,("file","sha256","bytes","metadata"),("file","sha256","bytes","metadata"))
        name=clean_text(row["file"],250)
        if name in result or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or type(row["bytes"]) is not int or row["bytes"]<=0:
            raise ValueError("invalid or duplicate asset record")
        grant(row["metadata"])
        result[name]=row
    return result

def validate(plan,root,inventory):
    from studio.media import probe,stream
    p=plan["media_policy"];path=source(root,p["catalog"],(".json",)); rows=catalog(path)
    names={c["file"] for c in plan["clips"]}
    if not names<=set(rows):raise ValueError("every video clip requires a catalogue record")
    for name in sorted(names):
        row=rows[name];m=row["metadata"];commercial,_=grant(m)
        if p["purpose"]=="commercial" and not commercial:raise ValueError("licence incompatible with commercial production")
        if m["kind"]=="stock" and not p["external"] or m["kind"]=="geo" and not p["geo"]:
            raise ValueError("asset kind disabled by project policy")
        # Google Earth is import-only, cannot be used as advertising or export raw mapping data.
        if m["provider"]=="google-earth" and p["purpose"]=="commercial":raise ValueError("Google Earth not allowed for promotion")
        if inventory[name]["sha256"]!=row["sha256"] or (Path(root)/name).stat().st_size!=row["bytes"]:
            raise ValueError("media catalogue hash or size mismatch")
        v=stream(probe(Path(root)/name),"video")
        actual=orientation(v) if p["native_orientation"] else None
        if p["native_orientation"] and any(f!=actual for f in plan["formats"]):
            raise ValueError("native orientation mismatch; use separate EDLs per format")
        inventory[name].update({"media_metadata":m,"native_orientation":actual})
    inventory[p["catalog"]]={"kind":"media_catalogue","sha256":sha256(path)}
    return inventory
