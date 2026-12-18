"""Portable, local, accessible interactive lesson export."""
import json
import shutil
from pathlib import Path
from studio.contract import fields, number, string, sha256
from studio.checkpoint import digest
from studio.academy_content import validate_extras

def validate(data,duration):
    fields(data,("title","chapters","questions","caption_delivery","template","objectives","hotspots"),("title",))
    title=string(data["title"],120); chapters=[]; questions=[]
    items=data.get("chapters",[]); qs=data.get("questions",[])
    if not isinstance(items,list) or len(items)>100 or not isinstance(qs,list) or len(qs)>100:
        raise ValueError("invalid academy items")
    prev=-1
    for item in items:
        fields(item,("time","title"),("time","title"))
        t=number(item["time"],0,duration)
        if t<=prev or t>=duration: raise ValueError("chapters must be increasing")
        prev=t; chapters.append({"time":t,"title":string(item["title"],120)})
    prev=-1
    for item in qs:
        fields(item,("time","prompt","options","correct","feedback","remediation","next"),("time","prompt","options","correct","feedback"))
        t=number(item["time"],0,duration)
        opts=item["options"]; correct=item["correct"]
        if t<=prev or t>=duration or not isinstance(opts,list) or not 2<=len(opts)<=6 or type(correct)!=int or not 0<=correct<len(opts):
            raise ValueError("invalid timed question")
        prev=t
        q={"time":t,"prompt":string(item["prompt"],500),"options":[string(x,200) for x in opts],
           "correct":correct,"feedback":string(item["feedback"],500)}
        if "remediation" in item:
            q["remediation"]=number(item["remediation"],0,t)
            if q["remediation"]>=t:raise ValueError("remediation must precede question")
        if "next" in item:
            q["next"]=number(item["next"],t,duration-1/30)
            if q["next"]<=t:raise ValueError("branch must follow question")
        questions.append(q)
    delivery=data.get("caption_delivery","burned")
    if delivery not in ("burned","player"):raise ValueError("invalid academy caption delivery")
    return {"title":title,"chapters":chapters,"questions":questions,"caption_delivery":delivery,**validate_extras(data,duration)}

def export(data,directory,format_name,cues=(),duration=None):
    source=Path(__file__).parent/"web"
    for filename in ("lesson.html","lesson.js","lesson-transcript.js","lesson-state.js","lesson-context.js","lesson.css"):
        shutil.copyfile(source/filename,directory/filename)
    # Script data uses JSON only and escapes HTML delimiters; no executable user content.
    content={**data,"video":format_name+".mp4","captions":(directory/"captions.srt").exists(),"transcript":list(cues),"duration":duration}
    content["lesson_id"]=digest({"content":content,"video":sha256(directory/content["video"])})
    payload=json.dumps(content,ensure_ascii=True)
    payload=payload.replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    (directory/"lesson-data.js").write_text("window.STUDIO_LESSON = "+payload+";\n",encoding="utf-8")
    srt=directory/"captions.srt"
    if srt.exists():
        import re
        vtt=re.sub(r"(\d{2}:\d{2}:\d{2}),(\d{3})",r"\1.\2",srt.read_text(encoding="utf-8"))
        (directory/"captions.vtt").write_text("WEBVTT\n\n"+vtt,encoding="utf-8")
