"""Isolated optional local recognition; no dependency install, download or provider."""
import argparse
import json
from pathlib import Path
from studio.lyrics import local_transcript

def main():
    p=argparse.ArgumentParser();p.add_argument("audio",type=Path);p.add_argument("model_dir",type=Path);p.add_argument("language")
    args=p.parse_args()
    print(json.dumps(local_transcript(args.audio,args.model_dir,args.language),ensure_ascii=False))

if __name__=="__main__":main()
