"""Opt-in, bounded official API adapters. No network in the renderer."""
import hashlib,json,os,tempfile,time
from pathlib import Path
from urllib.parse import urlencode,urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import URLError,HTTPError
from studio.checkpoint import atomic_json,lock
from studio.contract import load
from studio.stock_catalog import register
from studio.stock_policy import grant

PROVIDERS={
 "pixabay":{"key":"PIXABAY_API_KEY","api":"https://pixabay.com/api/videos/","cdn":{"cdn.pixabay.com"},"site":{"pixabay.com","www.pixabay.com"},"license":"pixabay-content","license_url":"https://pixabay.com/service/license-summary/"},
 "pexels":{"key":"PEXELS_API_KEY","api":"https://api.pexels.com/v1/videos/search","cdn":{"videos.pexels.com"},"site":{"pexels.com","www.pexels.com"},"license":"pexels","license_url":"https://www.pexels.com/license/"}
}
MAX_JSON=4*1024**2
MAX_MEDIA=250*1024**2
CACHE_SECONDS=86400
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError("provider redirect refused")

def public_url(url,hosts):
    if not isinstance(url,str) or len(url)>1500:raise ValueError("invalid provider URL")
    p=urlsplit(url)
    if p.scheme!="https" or p.hostname not in hosts or p.username or p.password or p.port not in (None,443) or p.query or p.fragment:
        raise ValueError("provider URL outside approved public hosts")
    return url

def request_bytes(url,headers,limit,destination=None):
    # Callers supply fixed API endpoints or a validated, exact CDN hostname.
    start=time.monotonic();opener=build_opener(NoRedirect)
    try:
        with opener.open(Request(url,headers={**headers,"User-Agent":"CODE-ART-STUDIO/stock-candidate"}),timeout=15) as r:
            size=r.headers.get("Content-Length")
            if size and (not size.isdigit() or int(size)>limit):raise ValueError("provider resource exceeds byte budget")
            if r.status!=200:raise ValueError("provider request failed")
            n=0;buffer=bytearray()
            for item in iter(lambda:r.read(65536),b""):
                n+=len(item)
                if n>limit or time.monotonic()-start>120:raise ValueError("provider transfer budget exceeded")
                if destination is None:buffer.extend(item)
                else:destination.write(item)
            if not n or size and n!=int(size):raise ValueError("incomplete provider response")
            return bytes(buffer) if destination is None else n
    except HTTPError as e:raise ValueError(f"provider HTTP {e.code}; no retry or charges") from None
    except (URLError,OSError,TimeoutError):raise ValueError("provider connection unavailable") from None

def variant(url,w,h,provider):
    try:
        public_url(url,PROVIDERS[provider]["cdn"])
        if type(w) is not int or type(h) is not int or not 0<w<=8192 or not 0<h<=8192:return None
        if not urlsplit(url).path.lower().endswith(".mp4"):return None
        return {"url":url,"width":w,"height":h,"orientation":"horizontal" if w*9==h*16 else "vertical" if w*16==h*9 else "square" if w==h else "other"}
    except (ValueError,TypeError):return None

def normalize(provider,obj):
    p=PROVIDERS[provider];raw=obj.get("hits" if provider=="pixabay" else "videos",[])
    if not isinstance(raw,list):raise ValueError("invalid provider response")
    records=[]
    for x in raw[:20]:
        try:
            if not isinstance(x,dict) or type(x["id"]) is not int or x["id"]<1:continue
            page=public_url(x["pageURL"] if provider=="pixabay" else x["url"],p["site"])
            d=x["duration"]
            if type(d) not in (int,float) or not 0<d<=7200:continue
            author=x["user"] if provider=="pixabay" else x["user"]["name"]
            if not isinstance(author,str) or not author.strip() or len(author)>120:continue
            rawvariants=x["videos"].values() if provider=="pixabay" else x["video_files"]
            variants=[v for a in rawvariants if (v:=variant(a.get("url" if provider=="pixabay" else "link"),a.get("width"),a.get("height"),provider))]
            if not variants:continue
            tags=x.get("tags","").split(",") if isinstance(x.get("tags"),str) else []
            records.append({"provider":provider,"asset_id":str(x["id"]),"author":author,"source_url":page,"license":p["license"],"license_url":p["license_url"],"duration":d,"tags":[t.strip()[:80] for t in tags[:50] if t.strip()],"variants":variants,"review_required":True})
        except (KeyError,TypeError,AttributeError,ValueError):continue
    return records

def search(provider,query,cache,allow_network=False,transport=request_bytes):
    if provider not in PROVIDERS or not isinstance(query,str) or not query.strip() or len(query)>100 or any(ord(c)<32 for c in query):raise ValueError("invalid stock search")
    p=PROVIDERS[provider];cache=Path(cache);cache.mkdir(parents=True,exist_ok=True)
    query=query.strip();key=hashlib.sha256((provider+"\0"+query).encode()).hexdigest();path=cache/(key+".json")
    with lock(cache):
        if path.is_file():
            try:
                doc=load(path)
                if doc.get("provider")==provider and doc.get("query")==query and 0<=time.time()-doc["created"]<CACHE_SECONDS:
                    return {**doc,"cached":True}
            except (ValueError,KeyError,TypeError):pass
        if not allow_network:raise ValueError("offline cache miss; explicitly enable provider request")
        cred=os.getenv(p["key"])
        if not cred:raise ValueError(p["key"]+" not configured")
        params={"q" if provider=="pixabay" else "query":query,"per_page":20}
        headers={"Accept":"application/json"}
        if provider=="pixabay":params["key"]=cred;params["safesearch"]="true"
        else:headers["Authorization"]=cred
        try:response=json.loads(transport(p["api"]+"?"+urlencode(params),headers,MAX_JSON))
        except (json.JSONDecodeError,UnicodeError):raise ValueError("invalid provider JSON") from None
        doc={"schema":1,"provider":provider,"query":query,"created":time.time(),"candidates":normalize(provider,response)}
        atomic_json(path,doc)
        return {**doc,"cached":False}

def download(document,asset_id,fmt,metadata,assets,catalogue,allow_network=False,transport=request_bytes):
    if not allow_network:raise ValueError("download requires explicit authorization")
    if document.get("provider") not in PROVIDERS or document.get("schema")!=1 or not isinstance(document.get("candidates"),list):raise ValueError("invalid candidate document")
    if not isinstance(document.get("created"),(int,float)) or not 0<=time.time()-document["created"]<CACHE_SECONDS:raise ValueError("candidate document expired")
    provider=document["provider"];p=PROVIDERS[provider]
    candidate=next((x for x in document["candidates"] if x.get("asset_id")==asset_id and x.get("provider")==provider),None)
    if not candidate:raise ValueError("selected asset not found")
    commercial,_=grant(metadata)
    if not commercial or metadata["kind"]!="stock":raise ValueError("only free commercially eligible assets allowed")
    for k in ("asset_id","provider","license","license_url","source_url","author"):
        if metadata[k]!=candidate.get(k):raise ValueError("reviewed provenance differs from selected asset")
    if metadata["license"]!=p["license"] or metadata["license_url"]!=p["license_url"]:raise ValueError("unexpected provider license")
    public_url(metadata["source_url"],p["site"])
    matches=[a for v in candidate["variants"] if (a:=variant(v.get("url"),v.get("width"),v.get("height"),provider)) and a["orientation"]==fmt and a["width"]*a["height"]<=1920*1080]
    if not matches:raise ValueError("no native HD/Full HD candidate")
    best=max(matches,key=lambda v:v["width"]*v["height"])
    with tempfile.TemporaryDirectory(prefix="studio-stock-download-") as temp:
        path=Path(temp)/"download.mp4"
        with path.open("wb") as f:transport(best["url"],{},MAX_MEDIA,f)
        # Verify decoded display format, not the API's declared dimensions.
        from studio.media import probe,stream
        from studio.stock_policy import orientation
        if orientation(stream(probe(path),"video"))!=fmt:raise ValueError("downloaded orientation differs from selected variant")
        return register(path,assets,catalogue,metadata)
