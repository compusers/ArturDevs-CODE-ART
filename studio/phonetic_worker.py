"""Isolate local ML inference from CLI and its bounded execution policy."""
import argparse
import json
from pathlib import Path
from studio.execution import RenderPaused
from studio.lyrics import read_json
from studio.phonetic_pipeline import align_local

def main():
    p=argparse.ArgumentParser()
    for name in ("audio","lyrics","model_dir","cache"):p.add_argument(name,type=Path)
    p.add_argument("--pronunciations",type=Path)
    p.add_argument("--threads",type=int,choices=range(1,9),default=4)
    p.add_argument("--budget-seconds",type=int)
    args=p.parse_args()
    try:
        result=align_local(args.audio,args.lyrics,args.model_dir,args.cache,
            read_json(args.pronunciations) if args.pronunciations else None,args.threads,args.budget_seconds)
    except RenderPaused:
        print(json.dumps({"state":"paused","message":"verified acoustic chunks retained"}));return 0
    print(json.dumps(result,ensure_ascii=False));return 0

if __name__=="__main__":raise SystemExit(main())
