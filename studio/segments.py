"""Frame-exact body/transition chunks with bounded final rendering."""
from studio.contract import FPS
from studio.media import ff

def seconds(n):return f"{n/FPS:.9f}"

def timeline(clips,max_frames=450):
    """Non-overlapping output pieces; transition consumes tail/head of adjacent clips."""
    if max_frames<1:raise ValueError("invalid chunk size")
    result=[];clock=0
    for i,c in enumerate(clips):
        entering=c["transition"]
        if entering:
            result.append({"kind":"transition","clip":i,"start":clock,"frames":entering,
                           "left_start":clips[i-1]["frames"]-entering,"transition":c["transition_kind"]})
            clock+=entering
        leaving=clips[i+1]["transition"] if i+1<len(clips) else 0
        start=entering;end=c["frames"]-leaving
        while start<end:
            count=min(end-start,max_frames)
            result.append({"kind":"body","clip":i,"start":clock,"frames":count,"source_start":start})
            start+=count;clock+=count
    if clock!=sum(c["frames"]-c["transition"] for c in clips):raise ValueError("segment clock mismatch")
    return result

def render_piece(piece,paths,dest,work,size,codec,logo=None,captions=None,position=None,motion=None,credit=None):
    """Composition with absolute subtitle PTS (karaoke survives cuts)."""
    i=piece["clip"];n=piece["frames"]
    if piece["kind"]=="body":
        args=["-i",paths[i]]
        start=piece["source_start"]
        graph=[f"[0:v]trim=start_frame={start}:end_frame={start+n},settb=1/30,setpts=PTS-STARTPTS[base]"]
        inputs=1
    else:
        start=piece["left_start"]
        args=["-i",paths[i-1],"-i",paths[i]];inputs=2
        # Extra clone allows the one-frame tail of xfade to be emitted even for tiny transitions.
        graph=[f"[0:v]trim=start_frame={start}:end_frame={start+n},settb=1/30,setpts=PTS-STARTPTS,format=yuv444p,tpad=stop_mode=clone:stop=2,fps=30,settb=1/30[a]",
               f"[1:v]trim=end_frame={n},settb=1/30,setpts=PTS-STARTPTS,format=yuv444p,tpad=stop_mode=clone:stop=2,fps=30,settb=1/30[b]",
               f"[a][b]xfade=transition={piece['transition']}:duration={seconds(n)}:offset=0,trim=end_frame={n},setpts=PTS-STARTPTS[base]"]
    current="base"
    if motion:
        graph.append(f"[{current}]settb=1/30,setpts=PTS+{piece['start']},ass={motion.name},setpts=PTS-STARTPTS[motion]")
        current="motion"
    if logo:
        args+=["-i",logo]
        x,y=position
        graph.append(f"[{inputs}:v]format=rgba[brand];[{current}][brand]overlay={x}:{y}[marked]")
        current="marked"
    if captions:
        # Keep original cue clock; shift PTS before libass and return to clip clock.
        graph.append(f"[{current}]settb=1/30,setpts=PTS+{piece['start']},ass={captions.name},setpts=PTS-STARTPTS[words]")
        current="words"
    if credit:
        graph.append(f"[{current}]ass={credit.name}[credited]");current="credited"
    graph.append(f"[{current}]setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[out]")
    ff(*args,"-filter_complex",";".join(graph),"-map","[out]","-r",FPS,"-fps_mode","cfr","-t",seconds(n),"-frames:v",n,"-an",*codec(),dest,cwd=work)
