"""Safe timed subtitle output: verified manual cue times, not inferred alignment."""
def stamp(t):
    ms=round(t*1000)
    h,r=divmod(ms,3600000); m,r=divmod(r,60000); s,ms=divmod(r,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def srt(items):
    def clean(text):
        # Prevent subtitle markup / ASS sequences from becoming commands.
        return text.replace("<","‹").replace(">","›").replace("{","｛").replace("}","｝").replace("\\","／").replace("\n"," ").replace("\t"," ")
    return "".join(f"{i}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{clean(c['text'])}\n\n" for i,c in enumerate(items,1))

def ass_stamp(t):
    cs=round(t*100); h,r=divmod(cs,360000); m,r=divmod(r,6000); s,cs=divmod(r,100)
    return f"{h}:{m:02}:{s:02}.{cs:02}"

def ass(items,size=(640,360)):
    w,h=size; font=max(12,round(min(w,h)*.052)); margin=round(w*.07); bottom=round(h*(.19 if h>w else .10)); outline=max(1,round(font*.10))
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,{font},&H0000E8FF,&H00FFFFFF,&H00121418,&H80000000,-1,0,0,0,100,100,0,0,1,{outline},0,2,{margin},{margin},{bottom},1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def clean(t):
        return t.replace("\\","／").replace("{","｛").replace("}","｝").replace("\n"," ").replace("\t"," ")
    for c in items:
        if c.get("words"):
            words=c["words"]; chunks=[]
            for i,w in enumerate(words):
                next_t=words[i+1]["time"] if i+1<len(words) else c["end"]
                start=round(w["time"]*100); boundary=round(next_t*100)
                if "end" in w:
                    stop=min(boundary,round(w["end"]*100))
                    length=max(1,stop-start)
                    chunks.append("{\\kf"+str(length)+"}"+clean(w["text"]))
                    gap=max(0,boundary-start-length)
                    if gap:chunks[-1]+="{\\k"+str(gap)+"}"+r"\h"
                else:
                    length=max(1,boundary-start)
                    chunks.append("{\\k"+str(length)+"}"+clean(w["text"]))
            line=" ".join(chunks)
        else:
            line="{\\c&HFFFFFF&}"+clean(c["text"])
        header+=f"Dialogue: 0,{ass_stamp(c['start'])},{ass_stamp(c['end'])},Default,,0,0,0,,{line}\n"
    return header
