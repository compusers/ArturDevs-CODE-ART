"""Local SCORM 1.2 candidate packaging and offline xAPI statement conversion."""
import json
import tempfile
import zipfile
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET
from studio.academy import validate, export
from studio.captions import srt
from studio.contract import cues, sha256, number, string, load
from studio.media import verify,probe,duration
from studio.checkpoint import atomic_json

IMS="http://www.imsproject.org/xsd/imscp_rootv1p1p2"
ADL="http://www.adlnet.org/xsd/adlcp_rootv1p2"
ET.register_namespace("",IMS);ET.register_namespace("adlcp",ADL)

def manifest(title,ident,files):
    def sub(parent,tag,attrs=None,text=None):
        node=ET.SubElement(parent,f"{{{IMS}}}{tag}",attrs or {})
        if text is not None:node.text=text
        return node
    root=ET.Element(f"{{{IMS}}}manifest",{"identifier":"CODEART-"+ident[:32],"version":"1.0"})
    metadata=sub(root,"metadata")
    sub(metadata,"schema",text="ADL SCORM");sub(metadata,"schemaversion",text="1.2")
    orgs=sub(root,"organizations",{"default":"ORG"})
    org=sub(orgs,"organization",{"identifier":"ORG"});sub(org,"title",text=title)
    item=sub(org,"item",{"identifier":"LESSON","identifierref":"SCO"});sub(item,"title",text=title)
    resources=sub(root,"resources")
    resource=sub(resources,"resource",{"identifier":"SCO","type":"webcontent","href":"lesson.html",f"{{{ADL}}}scormtype":"sco"})
    for file in sorted(files):sub(resource,"file",{"href":file})
    return ET.tostring(root,encoding="utf-8",xml_declaration=True)

def package(delivery,output,format_name=None):
    delivery,output=Path(delivery).resolve(),Path(output).resolve()
    if output.exists() or output.is_relative_to(delivery) or output.suffix.lower()!=".zip":
        raise ValueError("LMS package requires new ZIP outside delivery")
    report=load(delivery/"render-report.json")
    plan=report["plan"]; seconds=number(plan["duration"],.1,600)
    academy=validate(plan["academy"],seconds); words=cues(plan["captions"],seconds)
    name=format_name or plan["formats"][0]
    if name not in ("horizontal","vertical","square") or name not in plan["formats"]:
        raise ValueError("invalid lesson video format")
    video=delivery/(name+".mp4"); recorded=report["outputs"][name]
    if video.is_symlink() or sha256(video)!=recorded["sha256"]:
        raise ValueError("lesson video hash mismatch")
    size=tuple(recorded["size"]); frames=recorded["frames"]
    if type(frames)!=int or abs(frames/30-seconds)>.001 or not all(type(v)==int and 1<=v<=1920 for v in size):
        raise ValueError("invalid delivery clock or dimensions")
    verified=verify(video,size,frames,bool(recorded["audio_hash"]))
    if verified["sha256"]!=recorded["sha256"] or verified["audio_hash"]!=recorded["audio_hash"]:
        raise ValueError("delivery verification mismatch")
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix="studio-lms-") as folder:
        root=Path(folder); stage=root/"lesson";stage.mkdir()
        shutil.copyfile(video,stage/video.name)
        if sha256(stage/video.name)!=verified["sha256"]:raise ValueError("source changed during copy")
        if words:(stage/"captions.srt").write_text(srt(words),encoding="utf-8")
        export(academy,stage,name,words,seconds)
        source=Path(__file__).parent/"web"
        shutil.copyfile(source/"lesson-lms.js",stage/"lesson-lms.js")
        page=stage/"lesson.html"
        page.write_text(page.read_text(encoding="utf-8").replace('<script defer src="lesson-state.js">','<script defer src="lesson-lms.js"></script><script defer src="lesson-state.js">'),encoding="utf-8")
        payload=(stage/"lesson-data.js").read_text(encoding="utf-8")
        ident=json.loads(payload.removeprefix("window.STUDIO_LESSON = ").rstrip(";\n"))["lesson_id"]
        files=[p.name for p in stage.iterdir()]
        (stage/"imsmanifest.xml").write_bytes(manifest(academy["title"],ident,files))
        path=root/"package.zip"
        with zipfile.ZipFile(path,"w",allowZip64=True) as z:
            for p in sorted(stage.iterdir()):
                z.write(p,p.name,compress_type=zipfile.ZIP_STORED if p.suffix==".mp4" else zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(path) as z:
            if z.testzip() is not None or set(z.namelist())!=set(files)|{"imsmanifest.xml"}:
                raise ValueError("invalid LMS ZIP inventory")
            parsed=ET.fromstring(z.read("imsmanifest.xml"))
            hrefs={node.attrib["href"] for node in parsed.findall(f".//{{{IMS}}}file")}
            if hrefs!=set(files):raise ValueError("manifest inventory mismatch")
        path.rename(output)
    return {"package":str(output),"lesson_id":ident,"bytes":output.stat().st_size,"sha256":sha256(output),
            "format":"SCORM 1.2 candidate","local_validation":True,"lms_certified":False}

def iri(value):
    value=string(value,500);parsed=urlparse(value)
    if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment or any(c.isspace() for c in value):
        raise ValueError("use an explicit HTTPS identifier without credentials or query")
    return value

def xapi(progress,account,homepage,activity):
    """Create an offline statement about an exported learner snapshot; no POST."""
    import re
    account=string(account,100);homepage=iri(homepage);activity=iri(activity)
    if progress.get("schema")!=1 or not re.fullmatch(r"[0-9a-f]{64}",str(progress.get("lesson_id",""))):
        raise ValueError("invalid progress export")
    count=progress.get("question_count");done=progress.get("completed")
    if type(count)!=int or not 0<=count<=100 or not isinstance(done,list) or not all(type(i)==int and 0<=i<count for i in done) or len(set(done))!=len(done):
        raise ValueError("invalid progress activities")
    seconds=number(progress.get("duration"),.1,600)
    number(progress.get("position"),0,seconds+.1)
    stamp=string(progress.get("snapshot_at"),40)
    date=datetime.fromisoformat(stamp.replace("Z","+00:00"))
    if date.tzinfo is None:raise ValueError("snapshot timestamp needs timezone")
    finished=progress.get("finished")
    if type(finished)!=bool or (finished and len(done)!=count):raise ValueError("invalid completion")
    action="completed" if finished else "experienced"
    result={"actor":{"objectType":"Agent","account":{"homePage":homepage,"name":account}},
            "verb":{"id":"http://adlnet.gov/expapi/verbs/"+action,"display":{"en-US":action}},
            "object":{"objectType":"Activity","id":activity},"timestamp":stamp,
            "result":{"completion":finished,"extensions":{
                "https://arturdevs.net/xapi/extensions/lesson-id":progress["lesson_id"],
                "https://arturdevs.net/xapi/extensions/completed-activities":len(done)}}}
    # Stable ID for the same snapshot and explicit actor.
    result["id"]=str(uuid.uuid5(uuid.NAMESPACE_URL,json.dumps(result,sort_keys=True,ensure_ascii=False)))
    return result
