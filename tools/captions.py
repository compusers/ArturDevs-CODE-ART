"""Word-timed caption overlay; never invents speech alignment."""
from PIL import Image, ImageDraw
from motion import number


class Captions:
    def __init__(self, cues, duration, mode="karaoke"):
        if mode not in ("phrase", "karaoke", "emphasis") or not 1 <= len(cues) <= 600:
            raise ValueError("invalid caption mode or count")
        self.mode = mode
        self.cues = []
        end = 0
        for cue in cues:
            words = cue["words"]
            if not 1 <= len(words) <= 20:
                raise ValueError("invalid word count")
            group = []
            for word in words:
                a = number(word["start"], end, duration)
                b = number(word["end"], a, duration)
                s = word["text"]
                if a == b or not isinstance(s, str) or not 1 <= len(s.strip()) <= 80 or any(ord(c) < 32 for c in s):
                    raise ValueError("invalid timed word")
                group.append((a, b, s.strip(), word.get("emphasis") is True))
                end = b
            self.cues.append(group)

    def active(self, t):
        for group in self.cues:
            if group[0][0] <= t < group[-1][1]:
                return group
        return []

    def draw(self, frame, t, font, y=.14, accent="#66e4ff"):
        group = self.active(t)
        if not group:
            return frame
        number(y, .05, .85)
        w, h = frame.size
        layer = Image.new("RGBA", frame.size)
        d = ImageDraw.Draw(layer)
        gap = d.textlength(" ", font=font)
        rows = [[]]
        width = 0
        for word in group:
            n = d.textlength(word[2], font=font)
            if n > w*.86:
                raise ValueError("caption word exceeds safe width")
            if width+n > w*.86 and rows[-1]:
                rows.append([])
                width = 0
            rows[-1].append((word, n))
            width += n+gap
        if len(rows) > 3:
            raise ValueError("caption exceeds three lines")
        step = font.size*1.35
        if y*h+len(rows)*step > h*.95:
            raise ValueError("caption outside safe area")
        for i, row in enumerate(rows):
            x = (w-sum(n for _, n in row)-gap*(len(row)-1))/2
            for (a, b, s, emph), n in row:
                active = a <= t < b
                color = accent if ((self.mode == "karaoke" and active) or (self.mode == "emphasis" and emph)) else "white"
                d.text((x, y*h+i*step), s, font=font, fill=color, stroke_width=max(1, font.size//14), stroke_fill="#071220")
                x += n+gap
        return Image.alpha_composite(frame.convert("RGBA"), layer).convert("RGB")
