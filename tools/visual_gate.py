"""Validate reviewed generative scene assets before CODE ART rendering.
Requires Python 3.10+ and Pillow. No network or provider calls.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

from PIL import Image
from production_config import validate_snapshot

FORMATS = {"horizontal": 16 / 9, "vertical": 9 / 16}
MAX_BYTES = 25 * 1024 * 1024
MAX_PIXELS = 24_000_000


def inspect_asset(root, spec, ratio):
    rel = Path(spec["path"])
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise ValueError("unsafe asset path")
    path = root / rel
    if any(p.is_symlink() for p in [path, *path.parents] if p != root and root in p.parents):
        raise ValueError("symlink asset path")
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("missing or oversized asset")
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != spec["sha256"]:
        raise ValueError("asset hash mismatch")
    with Image.open(path) as im:
        w, h = im.size
        if im.format not in {"PNG", "JPEG", "WEBP"} or getattr(im, "n_frames", 1) != 1:
            raise ValueError("asset must be a single still image")
        if w * h > MAX_PIXELS or min(w, h) < 300 or abs(w / h / ratio - 1) > .025:
            raise ValueError("invalid dimensions or aspect ratio")
        im.verify()
    with Image.open(path) as im:
        im.load()
    return digest


def validate(manifest, root):
    root = Path(root).resolve()
    if manifest.get("schema") not in (1, 2) or manifest.get("style") != "generative-cinema":
        raise ValueError("unsupported schema or style")
    configured = manifest["schema"] == 2
    mode = manifest.get("render_mode", "review-first")
    if mode not in ("review-first", "direct-initial-audio", "direct-configured"):
        raise ValueError("invalid render mode")
    direct = mode != "review-first"
    formats = FORMATS
    cast = None
    if configured:
        config = validate_snapshot(manifest["configuration"], manifest["configuration_sha256"])
        formats = {f: FORMATS[f] for f in config["formats"]}
        if config["mode"] == "review" and direct:
            raise ValueError("explicit review overrides direct mode")
        if manifest.get("configuration_confirmed") is not True:
            raise ValueError("confirmed configuration required")
        if mode == "direct-initial-audio" and config["narration"] != "attached":
            raise ValueError("initial audio mode conflicts with configuration")
        entries = manifest.get("cast")
        if not isinstance(entries, list) or len(entries) != config["character_count"]:
            raise ValueError("cast count mismatch")
        cast, names, presenters = set(), set(), set()
        for entry in entries:
            cid, name = entry["id"], entry["name"]
            if (not isinstance(cid, str) or not cid or cid in cast or
                    not isinstance(name, str) or not name.strip() or name.casefold() in names or
                    type(entry.get("presenter")) is not bool):
                raise ValueError("invalid cast entry")
            cast.add(cid)
            names.add(name.casefold())
            if entry["presenter"]:
                presenters.add(name.casefold())
            if name.casefold() in ("arturo", "ahtziri") and entry.get("profile_path") != f"characters/{name.casefold()}.json":
                raise ValueError("registered character profile required")
        if not {n.casefold() for n in config["characters"]} <= names:
            raise ValueError("named character missing")
        requested = {n.casefold() for n in config["presenters"]}
        if requested == {"auto"}:
            if not presenters:
                raise ValueError("presenter required")
        elif presenters != requested:
            raise ValueError("presenter selection mismatch")
    if direct:
        if (manifest.get("approval") != "not-required" or
                manifest.get("visual_review") != "passed" or
                manifest.get("explicit_review_requested", False) is not False):
            raise ValueError("direct mode requires internal visual review and no explicit review request")
        if mode == "direct-initial-audio" and (manifest.get("initial_audio_attached") is not True
                or manifest.get("initial_audio_validated") is not True):
            raise ValueError("direct initial audio requires validated initial audio")
        if mode == "direct-configured" and not configured:
            raise ValueError("direct configured mode requires schema 2")
    elif manifest.get("approval") != "approved":
        raise ValueError("visual approval required")
    scenes = manifest.get("scenes")
    if not isinstance(scenes, list) or not 1 <= len(scenes) <= 120:
        raise ValueError("invalid scene list")
    ids, hashes, elapsed = set(), set(), 0.0
    visible = {f: set() for f in formats}
    for scene in scenes:
        sid = scene["id"]
        if not isinstance(sid, str) or not sid or sid in ids:
            raise ValueError("invalid or repeated scene id")
        ids.add(sid)
        duration = scene["duration"]
        if isinstance(duration, bool) or not isinstance(duration, (int, float)) or not math.isfinite(duration) or not 0 < duration <= 120:
            raise ValueError("invalid scene duration")
        elapsed += duration
        assets = scene["assets"]
        if set(assets) != set(formats):
            raise ValueError("independent compositions for every requested format required")
        pair = set()
        for fmt, ratio in formats.items():
            spec = assets[fmt]
            reviewed = (spec.get("approved") is False and spec.get("visual_review") == "passed") if direct else spec.get("approved") is True
            if spec.get("origin") != "generated-image" or not reviewed:
                raise ValueError("generated and reviewed image required")
            digest = inspect_asset(root, spec, ratio)
            if digest in pair:
                raise ValueError("duplicate aspect asset")
            if configured:
                characters = spec.get("characters")
                if (not isinstance(characters, list) or any(not isinstance(c, str) for c in characters)
                        or len(set(characters)) != len(characters) or not set(characters) <= cast):
                    raise ValueError("invalid declared scene characters")
                visible[fmt].update(characters)
            pair.add(digest)
            hashes.add(digest)
    if configured:
        if elapsed > config["max_duration_seconds"] + 1e-6:
            raise ValueError("configured duration exceeded")
        if any(seen != cast for seen in visible.values()):
            raise ValueError("declared cast must appear in every requested format")
    return {"status": "ready", "scenes": len(ids), "unique_images": len(hashes),
            "duration": round(elapsed, 6), "render_mode": mode, "formats": list(formats),
            "note": "Structural checks only; audio timing/validity, origin, actual visibility, approval and review declarations require independent evidence."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--assets", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.manifest.stat().st_size > 1024 * 1024:
            raise ValueError("manifest too large")
        result = validate(json.loads(args.manifest.read_text(encoding="utf-8")), args.assets)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, Image.DecompressionBombError) as exc:
        parser.exit(1, f"Blocked: {exc}\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
