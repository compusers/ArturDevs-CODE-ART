"""Isolated optional local recognition; no dependency install, download or provider."""
import argparse
import json
import os
from pathlib import Path
from studio.lyrics import local_transcript

def main():
    p=argparse.ArgumentParser();p.add_argument("audio",type=Path);p.add_argument("model_dir",type=Path);p.add_argument("language")
    p.add_argument("--manifest",type=Path)
    args=p.parse_args()
    os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",HF_HUB_DISABLE_TELEMETRY="1")
    if args.manifest:
        from studio.asr_backend import verify_model
        verify_model(args.model_dir,args.manifest)
    print(json.dumps(local_transcript(args.audio,args.model_dir,args.language),ensure_ascii=False))

if __name__=="__main__":main()
