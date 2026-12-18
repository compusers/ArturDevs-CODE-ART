"""Generate a local Studio configuration menu for an existing EDL."""
import base64
import json
from pathlib import Path

def generate(manifest,output):
    if not isinstance(manifest,dict) or manifest.get("schema")!=1:raise ValueError("Studio EDL schema 1 required")
    output=Path(output)
    if output.exists():raise ValueError("menu output already exists")
    source=Path(__file__).parent/"web"/"production-menu.html"
    brand=Path(__file__).resolve().parents[1]/"assets/branding/ArturDevs-CodeArt-Blanco-Plata.svg"
    # Untrusted project JSON stays inert (cannot close script element).
    data=json.dumps(manifest,ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    html=source.read_text(encoding="utf-8").replace("{{MANIFEST_JSON}}",data).replace("{{BRAND_BASE64}}",base64.b64encode(brand.read_bytes()).decode("ascii"))
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(html,encoding="utf-8")
