"""Semantic primitives for interface states and process flow, not live UI."""
from PIL import Image, ImageDraw
from motion import number
from data_motion import value_at


def overlay(frame, box, font, t, kind, spec):
    x, y, w, h = box
    if min(x, y) < 0 or min(w, h) < 48 or x+w > frame.width or y+h > frame.height:
        raise ValueError("invalid concept bounds")
    layer = Image.new("RGBA", frame.size)
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((x, y, x+w, y+h), radius=10, fill="#142b42", outline="#46738e", width=2)
    if kind == "toggle":
        label = spec["label"]
        if not isinstance(label, str) or len(label) > 80 or d.textlength(label, font=font) > w*.57:
            raise ValueError("toggle label too wide")
        v = number(value_at(spec["keys"], t), 0, 1)
        for _, value in spec["keys"]:
            number(value, 0, 1)
        d.text((x+12, y+h/2), label, anchor="lm", font=font, fill="white")
        a, b = x+w*.66, x+w*.94
        r = min(h*.24, (b-a)/4)
        cy = y+h/2
        d.rounded_rectangle((a, cy-r, b, cy+r), radius=r, fill="#207b83" if v >= .5 else "#526278")
        cx = a+r+(b-a-2*r)*v
        d.ellipse((cx-r+2, cy-r+2, cx+r-2, cy+r-2), fill="white")
    elif kind == "flow":
        nodes = spec["nodes"]
        if not 2 <= len(nodes) <= 5 or any(not isinstance(s, str) or len(s) > 30 for s in nodes):
            raise ValueError("invalid flow nodes")
        rate = number(spec.get("rate", 1), 0, 8)
        count = spec.get("count", 3)
        if type(count) is not int or not 1 <= count <= 12:
            raise ValueError("invalid packet count")
        a, b = x+w*.12, x+w*.88
        cy = y+h*.45
        d.line((a, cy, b, cy), fill="#427590", width=5)
        for i, name in enumerate(nodes):
            cx = a+(b-a)*i/(len(nodes)-1)
            if d.textlength(name, font=font) > w/len(nodes)*.85 or cy+12+font.size > y+h-3:
                raise ValueError("flow label too wide or tall")
            d.ellipse((cx-8, cy-8, cx+8, cy+8), fill="#86b9d2")
            d.text((cx, cy+12), name, anchor="mt", font=font, fill="white")
        for i in range(count):
            cx = a+(b-a)*((t*rate+i/count)%1)
            d.ellipse((cx-4, cy-4, cx+4, cy+4), fill="#f4ca65")
    else:
        raise ValueError("unknown concept primitive")
    return Image.alpha_composite(frame.convert("RGBA"), layer).convert("RGB")
