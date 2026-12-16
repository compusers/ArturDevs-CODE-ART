"""Data-bound overlays. Values are supplied by the author, not inferred."""
from PIL import Image, ImageDraw
from motion import number, track


def value_at(keys, t):
    if not 1 <= len(keys) <= 128:
        raise ValueError("invalid data track")
    previous = -1
    for time, value in keys:
        number(time, 0, 120)
        number(value, -1e12, 1e12)
        if time <= previous:
            raise ValueError("unordered data track")
        previous = time
    return track(keys, t)


def panel(frame, box, font, t, series, maximum, kind="bars", unit="", color="#4dd9ee"):
    number(maximum, .000001, 1e12)
    if kind not in ("bars", "progress", "counter") or not 1 <= len(series) <= 8 or (kind != "bars" and len(series) != 1):
        raise ValueError("invalid panel")
    x, y, w, h = box
    if min(x, y) < 0 or min(w, h) < 32 or x+w > frame.width or y+h > frame.height:
        raise ValueError("panel outside frame")
    layer = Image.new("RGBA", frame.size)
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((x, y, x+w, y+h), radius=10, fill="#142b42", outline="#46738e", width=2)
    row = h/len(series)
    for i, item in enumerate(series):
        label = item["label"]
        if not isinstance(label, str) or len(label) > 80 or not isinstance(unit, str) or len(unit) > 16:
            raise ValueError("invalid label or unit")
        value = value_at(item["keys"], t)
        if kind != "counter" and any(not 0 <= v <= maximum for _, v in item["keys"]):
            raise ValueError("data outside declared scale")
        top = y+i*row+8
        s = f"{label}: {value:,.0f}{unit}"
        if d.textlength(s, font=font) > w-20 or row < font.size+20:
            raise ValueError("data panel too small")
        d.text((x+10, top), s, font=font, fill="white")
        if kind != "counter":
            bottom = y+(i+1)*row-8
            left = x+10
            right = x+w-10
            d.rectangle((left, top+font.size+4, right, bottom), fill="#263f53")
            if value > 0:
                d.rectangle((left, top+font.size+4, left+(right-left)*value/maximum, bottom), fill=color)
    return Image.alpha_composite(frame.convert("RGBA"), layer).convert("RGB")
