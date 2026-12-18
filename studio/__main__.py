"""Studio CLI. No network or paid providers."""
import argparse
import json
from pathlib import Path
from studio.contract import load, resolve, VERSION
from studio.media import preflight
from studio.render import render,BRAND

def main():
    p=argparse.ArgumentParser(description="CODE ART STUDIO "+VERSION)
    p.add_argument("--version",action="version",version=VERSION)
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("plan","render","status"):
        s=sub.add_parser(name);s.add_argument("manifest",type=Path);s.add_argument("--assets",type=Path,required=True)
        if name in ("render","status"):
            s.add_argument("--output",type=Path,required=True);s.add_argument("--checkpoint-dir",type=Path)
    d=sub.add_parser("analyze");d.add_argument("file",type=Path)
    a=sub.add_parser("align");a.add_argument("audio",type=Path);a.add_argument("lyrics",type=Path)
    group=a.add_mutually_exclusive_group(required=True);group.add_argument("--transcript",type=Path);group.add_argument("--model-dir",type=Path)
    a.add_argument("--language",default="es");a.add_argument("--output",type=Path,required=True)
    m=sub.add_parser("menu");m.add_argument("manifest",type=Path);m.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    try:
        if args.command=="analyze":
            from studio.analysis import diagnostics
            result=diagnostics(args.file)
        elif args.command=="align":
            from studio.lyrics import align,local_transcript,read_json
            from studio.checkpoint import atomic_json
            transcript=read_json(args.transcript) if args.transcript else local_transcript(args.audio,args.model_dir,args.language)
            result=align(args.audio,args.lyrics,transcript)
            if args.output.exists():raise ValueError("alignment output already exists")
            args.output.parent.mkdir(parents=True,exist_ok=True);atomic_json(args.output,result)
        elif args.command=="menu":
            from studio.menu import generate
            generate(load(args.manifest),args.output);result={"menu":str(args.output)}
        else:
            plan=resolve(load(args.manifest),args.assets)
            if args.command=="plan":result={"plan":plan,"sources":preflight(plan,args.assets)}
            elif args.command=="status":
                from studio.checkpoint import status,cache_root,signature
                result=status(cache_root(args.output,args.checkpoint_dir),signature(plan,preflight(plan,args.assets),BRAND))
            else:result=render(plan,args.assets,args.output,args.checkpoint_dir)
        print(json.dumps(result,indent=2,ensure_ascii=False))
    except (ValueError,OSError,RuntimeError,TypeError,KeyError) as e:
        p.exit(2,f"Studio: {e}\n")

if __name__=="__main__":main()
