"""Resolve normalized CODE ART parameters; no network, provider calls, or permission grants."""
import hashlib
import json
from pathlib import Path

CATALOG_PATH = Path(__file__).resolve().parents[1] / "config" / "presets.json"
CATALOG = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
DEFAULTS = CATALOG["defaults"]
PRESETS = CATALOG["presets"]
FORMATS = ("horizontal", "vertical")
ENUMS = {
    "narration": ("auto", "male", "female", "multiple", "attached", "none"),
    "captions": ("off", "phrase", "karaoke"),
    "loop": ("auto", "off", "match-cut", "return-blend"),
    "motion": ("auto", "integral", "basic", "data", "cinema", "interface"),
    "mode": ("auto", "direct", "review"),
}
BOOL_FIELDS = ("watermark", "music", "sound_effects", "covers", "sources")
LIST_FIELDS = ("formats", "characters", "presenters")
FIELDS = frozenset(DEFAULTS)
CRITICAL = ("topic", "narration", "character_count")
LABELS = {
    "topic": "Tema o guion", "formats": "Formatos", "max_duration_seconds": "Duración máxima (s)",
    "style": "Estilo visual", "narration": "Narración", "voice": "Voz específica (opcional)",
    "language": "Idioma/acento", "character_count": "Cantidad de personajes", "characters": "Personajes",
    "presenters": "Presentadores", "watermark": "Marca de agua", "captions": "Subtítulos",
    "music": "Música", "sound_effects": "Efectos sonoros", "loop": "Seamless Loop",
    "covers": "Portadas independientes", "sources": "Proyecto fuente", "motion": "Motion Cinema",
    "mode": "Modalidad de producción",
}


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def text(value, field, maximum=200):
    if not isinstance(value, str) or len(value) > maximum or any(ord(c) < 32 and c not in "\n\t" for c in value):
        raise ValueError(f"invalid {field}")
    return value.strip()


def names(value, field):
    if not isinstance(value, list) or len(value) > 20:
        raise ValueError(f"invalid {field}")
    result = [text(n, field, 100) for n in value]
    if any(not n for n in result) or len(set(n.casefold() for n in result)) != len(result):
        raise ValueError(f"empty or duplicate {field}")
    return result


def validate_values(values, *, complete=False):
    if not isinstance(values, dict) or set(values) - FIELDS or (complete and set(values) != FIELDS):
        raise ValueError("unknown or incomplete configuration fields")
    result = dict(values)
    for field in BOOL_FIELDS:
        if field in result and type(result[field]) is not bool:
            raise ValueError(f"{field} requires a boolean")
    for field, choices in ENUMS.items():
        if field in result and result[field] not in choices:
            raise ValueError(f"invalid {field}")
    for field, maximum in (("topic", 12000), ("style", 300), ("voice", 200), ("language", 40)):
        if field in result:
            result[field] = text(result[field], field, maximum)
    for field in ("style", "language"):
        if field in result and not result[field]:
            raise ValueError(f"{field} is empty")
    for field, lower, upper in (("max_duration_seconds", 1, 120), ("character_count", 0, 20)):
        if field in result and (type(result[field]) is not int or not lower <= result[field] <= upper):
            raise ValueError(f"invalid {field}")
    for field in LIST_FIELDS:
        if field in result:
            result[field] = names(result[field], field)
    if "formats" in result:
        if not result["formats"] or not set(result["formats"]) <= set(FORMATS):
            raise ValueError("invalid formats")
        result["formats"] = [f for f in FORMATS if f in result["formats"]]
    if "characters" in result and "auto" in [n.casefold() for n in result["characters"]]:
        raise ValueError("characters must be named or omitted")
    if "presenters" in result and any(n.casefold() == "auto" for n in result["presenters"]) and result["presenters"] != ["auto"]:
        raise ValueError("auto presenter must be the only presenter selector")
    if complete:
        if not result["topic"]:
            raise ValueError("topic required")
        count = result["character_count"]
        named = {n.casefold() for n in result["characters"] + result["presenters"] if n != "auto"}
        if len(named) > count or (count == 0 and result["presenters"]):
            raise ValueError("character count conflicts with cast or presenters")
        if result["narration"] in ("none", "attached") and result["voice"]:
            raise ValueError("voice selection conflicts with narration source")
        if result["narration"] == "none" and result["captions"] == "karaoke":
            raise ValueError("karaoke requires narration")
    return result


def menu_field(field, value):
    result = {"id": field, "label": LABELS[field], "value": value}
    if field in ENUMS:
        result.update(type="select", options=list(ENUMS[field]))
    elif field in BOOL_FIELDS:
        result["type"] = "boolean"
    elif field in LIST_FIELDS:
        result.update(type="multi-select" if field == "formats" else "list")
        if field == "formats":
            result["options"] = list(FORMATS)
    elif field == "character_count":
        result.update(type="integer", minimum=0, maximum=20)
    elif field == "max_duration_seconds":
        result.update(type="integer", minimum=1, maximum=120)
    else:
        result["type"] = "text"
    return result


def resolve(request, *, initial_audio_valid=False, configured=False, show_menu=False):
    """Host maps natural language to request; only trusted host supplies workflow facts.

    configured=True means a previously displayed menu was explicitly submitted.
    initial_audio_valid=True means full usable narration was attached to the initial request,
    checked independently. Neither flag grants spending authority.
    """
    if not isinstance(request, dict) or set(request) - (FIELDS | {"preset"}):
        raise ValueError("invalid request fields")
    if any(type(x) is not bool for x in (initial_audio_valid, configured, show_menu)):
        raise ValueError("invalid context flags")
    preset = request.get("preset", "custom")
    if not isinstance(preset, str) or preset not in PRESETS:
        raise ValueError("unknown preset")
    explicit = validate_values({k: v for k, v in request.items() if k != "preset"})
    overrides = validate_values(PRESETS[preset]["values"])
    values = validate_values({**DEFAULTS, **overrides, **explicit})
    origin = {k: "explicit" if k in explicit else "preset" if k in overrides else "default" for k in values}

    if initial_audio_valid and "narration" not in explicit:
        values.update(narration="attached", voice="")
        origin.update(narration="initial-audio", voice="initial-audio")
    if values["narration"] in ("none", "attached") and "voice" not in explicit:
        values["voice"] = ""
    if values["narration"] == "none" and values["captions"] == "karaoke" and "captions" not in explicit:
        values["captions"] = "phrase" if values["captions"] != "off" else "off"
        origin["captions"] = "derived"
    named = {n.casefold() for n in values["characters"] + values["presenters"] if n != "auto"}
    if "character_count" not in explicit and named:
        values["character_count"] = max(values["character_count"], len(named))
        origin["character_count"] = "derived"
    if values["character_count"] == 0 and "presenters" not in explicit:
        values["presenters"] = []
        origin["presenters"] = "derived"

    # Validate conflicts even if topic is missing; do not silently override explicit choices.
    validate_values({**values, "topic": values["topic"] or "pending"}, complete=True)
    missing = [k for k in CRITICAL if (k == "topic" and not values[k]) or
               (k != "topic" and origin[k] == "default" and not configured and
                not initial_audio_valid and values["mode"] != "direct")]
    editable = [k for k in DEFAULTS if k not in explicit or k in missing]
    editable = [k for k in editable if not (k == "voice" and "narration" in explicit and values["narration"] in ("none", "attached"))
                and not (k in ("characters", "presenters") and "character_count" in explicit and values["character_count"] == 0)]
    pending = bool(missing) or (show_menu and not configured and (editable or "preset" not in request))
    if pending:
        # One grouped configuration, only unresolved fields; optional defaults stay editable.
        return {"status": "configuration-required", "preset": preset, "values": values, "origin": origin,
                "missing": missing, "menu": ([{"id": "preset", "label": "Preset", "value": preset, "type": "select", "options": list(PRESETS)}] if "preset" not in request else []) + [menu_field(k, values[k]) for k in editable],
                "preset_defaults": {k: {**DEFAULTS, **v["values"]} for k, v in PRESETS.items()},
                "configuration_sha256": None}

    mode = values["mode"]
    if mode == "review":
        render_mode = "review-first"
    elif initial_audio_valid and values["narration"] == "attached":
        render_mode = "direct-initial-audio"
    else:
        render_mode = "direct-configured"
    values = validate_values(values, complete=True)
    return {"status": "configured", "preset": preset, "values": values,
            "origin": origin, "missing": [], "menu": [], "render_mode": render_mode,
            "configuration_sha256": digest(values),
            "requires_provider_authorization": values["narration"] in ("auto", "male", "female", "multiple"),
            "requires_audio": values["narration"] != "none",
            "render_plan": render_plan(values),
            "initial_audio_valid": initial_audio_valid and values["narration"] == "attached"}


def validate_snapshot(values, expected_hash):
    normalized = validate_values(values, complete=True)
    if normalized != values or digest(normalized) != expected_hash:
        raise ValueError("configuration hash or normalization mismatch")
    return normalized


def render_plan(values):
    """Translate settings into explicit output/composition/QA requirements, not a render."""
    values = validate_values(values, complete=True)
    motion = {
        "auto": ["contextual"], "integral": ["layered", "data", "camera-2.5d", "concept", "interface"],
        "basic": ["layered"], "data": ["layered", "data"],
        "cinema": ["layered", "camera-2.5d", "concept"], "interface": ["layered", "interface"],
    }[values["motion"]]
    sizes = {"horizontal": [1920,1080], "vertical": [1080,1920]}
    return {"outputs": {f: sizes[f] for f in values["formats"]}, "fps": 30,
            "max_frames": 30 * values["max_duration_seconds"],
            "audio_required": values["narration"] != "none" or values["music"] or values["sound_effects"],
            "narration": values["narration"], "music": values["music"], "sound_effects": values["sound_effects"],
            "captions": values["captions"], "watermark": values["watermark"], "covers": values["covers"],
            "sources": values["sources"], "loop": values["loop"], "motion_modules": motion,
            "character_count": values["character_count"], "presenters": values["presenters"]}
