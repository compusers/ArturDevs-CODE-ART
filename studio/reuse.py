"""Project-local dependency cache; references only previously verified artifacts."""
import json
import re
import shutil
from pathlib import Path
from studio.contract import sha256

HEX=re.compile(r"[0-9a-f]{64}")
NAME=re.compile(r"[A-Za-z0-9_.-]+")

class ReuseIndex:
    def __init__(self,root):
        self.root=Path(root)
        self.index=self.root/"reuse"
        self.index.mkdir(exist_ok=True)

    def lookup(self,key,dest):
        if not HEX.fullmatch(key):raise ValueError("invalid reuse key")
        ref=self.index/(key+".json")
        try:
            obj=json.loads(ref.read_text(encoding="utf-8"))
            signature,name=obj["signature"],obj["name"]
            if not HEX.fullmatch(signature) or not NAME.fullmatch(name) or name in (".",".."):
                return None
            source=self.root/signature/name
            if not source.is_file() or source.is_symlink() or not source.resolve().is_relative_to(self.root.resolve()):
                return None
            if source.stat().st_size!=obj["bytes"] or sha256(source)!=obj["sha256"]:
                return None
            shutil.copyfile(source,dest)
            if sha256(dest)!=obj["sha256"]:
                dest.unlink(missing_ok=True);return None
            return obj["validation"]
        except (OSError,ValueError,KeyError,TypeError):
            return None

    def remember(self,key,signature,name,record):
        from studio.checkpoint import atomic_json
        atomic_json(self.index/(key+".json"),{"signature":signature,"name":name,**record})
