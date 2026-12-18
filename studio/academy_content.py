"""Bounded pedagogical content and authoring templates."""
from studio.contract import fields, number, string

TEMPLATES={
    "tutorial":("Objetivo","Demostración","Práctica"),
    "microlearning":("Concepto","Ejemplo","Aplicación"),
    "explanation":("Introducción","Desarrollo","Síntesis"),
}

def validate_extras(data,duration):
    kind=data.get("template","explanation")
    if kind not in TEMPLATES:
        raise ValueError("unknown academy template")
    objectives=data.get("objectives",[])
    if not isinstance(objectives,list) or len(objectives)>8:
        raise ValueError("invalid objectives")
    items=data.get("hotspots",[])
    if not isinstance(items,list) or len(items)>80:
        raise ValueError("invalid hotspots")
    hotspots=[];ids=set()
    for item in items:
        fields(item,("id","start","end","title","description","jump","x","y"),("id","start","end","title","description"))
        start,end=number(item["start"],0,duration),number(item["end"],0,duration)
        ident=string(item["id"],40)
        if end-start<.3 or ident in ids or ("x" in item)!=("y" in item):
            raise ValueError("invalid hotspot interval, position or duplicate id")
        ids.add(ident)
        result={"id":ident,"start":start,"end":end,"title":string(item["title"],80),
                "description":string(item["description"],500)}
        if "jump" in item:
            result["jump"]=number(item["jump"],0,duration-1/30)
        if "x" in item:
            result["x"],result["y"]=number(item["x"],.05,.95),number(item["y"],.05,.95)
        hotspots.append(result)
    return {"template":kind,"objectives":[string(x,180) for x in objectives],"hotspots":hotspots}

def template(kind,title,duration):
    if kind not in TEMPLATES:
        raise ValueError("unknown academy template")
    duration=number(duration,6,600)
    return {"title":string(title,120),"template":kind,"caption_delivery":"player",
            "chapters":[{"title":name,"time":round(t*duration,2)} for name,t in zip(TEMPLATES[kind],(0,.35,.7))],
            "objectives":[],"questions":[],"hotspots":[]}
