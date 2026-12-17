"""Studio CLI. No network or paid providers."""
import argparse
import json
from pathlib import Path
from studio.contract import load, resolve, VERSION
from studio.media import preflight
from studio.render import render

def main():
    p=argparse.ArgumentParser(description="CODE ART STUDIO "+VERSION)
    p.add_argument("--version",action="version",version=VERSION)
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("plan","render"):
        s=sub.add_parser(name); s.add_argument("manifest",type=Path);s.add_argument("--assets",type=Path,required=True)
        if name=="render": s.add_argument("--output",type=Path,required=True)
    d=sub.add_parser("analyze");d.add_argument("file",type=Path)
    args=p.parse_args()
    try:
        if args.command=="analyze":
            from studio.analysis import diagnostics
            result=diagnostics(args.file)
        else:
            plan=resolve(load(args.manifest),args.assets)
            result={"plan":plan,"sources":preflight(plan,args.assets)} if args.command=="plan" else render(plan,args.assets,args.output)
        print(json.dumps(result,indent=2,ensure_ascii=False))
    except (ValueError,OSError,RuntimeError,TypeError,KeyError) as e:
        p.exit(2,f"Studio: {e}\n")

if __name__=="__main__": main()
