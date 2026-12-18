"""Visible-area watermark with protected contrast and format-specific safe zones."""
from pathlib import Path
import uuid
from PIL import Image,ImageFilter
from studio.media import ff

RATIOS={"horizontal":.14,"vertical":.20,"square":.17}
SCALES={"small":.75,"medium":1.0,"large":1.25}

def settings(value):
    from studio.contract import fields,number,boolean
    value=fields(value,("size","opacity","position","shadow"))
    size=value.get("size","medium");position=value.get("position","top-right")
    if size not in SCALES or position not in ("top-right","top-left","bottom-right","bottom-left"):
        raise ValueError("invalid watermark size or position")
    return {"size":size,"opacity":number(value.get("opacity",.94),.3,1),
            "position":position,"shadow":boolean(value.get("shadow",True))}

def build(brand,work,name,size,config,dest):
    w,h=size
    raw=Path(work)/("brand-source-"+uuid.uuid4().hex+".png")
    try:
        ff("-i",brand,"-frames:v","1",raw)
        with Image.open(raw) as original:im=original.convert("RGBA")
    finally:raw.unlink(missing_ok=True)
    bbox=im.getchannel("A").getbbox()
    if not bbox:raise ValueError("empty brand alpha")
    im=im.crop(bbox)
    width=round(w*RATIOS[name]*SCALES[config["size"]])
    im=im.resize((width,max(1,round(im.height*width/im.width))),Image.Resampling.LANCZOS)
    im.putalpha(im.getchannel("A").point(lambda p:round(p*config["opacity"])))
    pad=max(2,round(width*.05))
    canvas=Image.new("RGBA",(im.width+pad*2,im.height+pad*2))
    if config["shadow"]:
        shade=Image.new("L",canvas.size);shade.paste(im.getchannel("A"),(pad,pad))
        shade=shade.filter(ImageFilter.GaussianBlur(max(1,pad/2))).point(lambda p:round(p*.90))
        black=Image.new("RGBA",canvas.size,(0,0,0,0));black.putalpha(shade)
        canvas.alpha_composite(black)
    canvas.alpha_composite(im,(pad,pad));canvas.save(dest)
    return {"visible_width":width,"pixel_size":list(canvas.size)}

def position(size,logo_size,config,name):
    w,h=size;lw,lh=logo_size
    # Social UI reserves extra bottom/right margin in 9:16.
    mx=round(w*(.09 if name=="vertical" else .04)); top=round(h*.06)
    bottom=round(h*(.24 if name=="vertical" else .15))
    x=mx if config["position"].endswith("left") else w-lw-mx
    y=top if config["position"].startswith("top") else h-lh-bottom
    return max(0,x),max(0,y)


def verify_logo(path):
    with Image.open(path) as im:
        if im.mode!="RGBA" or not im.getchannel("A").getbbox():raise ValueError("invalid watermark")
        return {"pixel_size":list(im.size)}
