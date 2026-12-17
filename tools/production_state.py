"""Single-writer portable production state; provider/approval evidence is host supplied.

The state is private project data, not a repository asset. Never persist signed URLs,
tokens or provider credentials. The host serializes request/reserve/save/call steps.
"""
import json
import os
import re
import tempfile
import uuid
from pathlib import Path

from production_config import digest, resolve, validate_snapshot

MAX_STATE_BYTES = 1024 * 1024
ID = re.compile(r"[A-Za-z0-9_-]{1,128}\Z")
SHA = re.compile(r"[a-f0-9]{64}\Z")


def identifier(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError("invalid non-secret identifier")
    return value


def checksum(value):
    if not isinstance(value, str) or not SHA.fullmatch(value):
        raise ValueError("invalid checksum")
    return value


def new_project(request, *, project_id=None, initial_audio_valid=False, show_menu=False):
    # Invalid requests never become persisted projects.
    resolve(request, initial_audio_valid=initial_audio_valid, show_menu=show_menu)
    return {"schema": 1, "project_id": identifier(project_id or uuid.uuid4().hex),
            "request": dict(request), "initial_audio_valid": initial_audio_valid,
            "show_menu": show_menu, "configured": False, "menu": None,
            "accepted_menu": None, "audio": {}, "visual": {}}


def plan(state):
    result = resolve(state["request"], initial_audio_valid=state["initial_audio_valid"],
                     configured=state["configured"], show_menu=state["show_menu"])
    if result["status"] == "configuration-required":
        key = digest({"project": state["project_id"], "request": state["request"],
                      "missing": result["missing"], "fields": result["menu"]})
        if state["menu"] is None or state["menu"]["id"] != key:
            # Persist before dispatch; recovery may display the existing form, not create another.
            state["menu"] = {"id": key, "fields": [x["id"] for x in result["menu"]]}
            dispatch = True
        else:
            dispatch = False
        result.update(menu_id=key, dispatch_menu=dispatch)
    else:
        state["menu"] = None
        result.update(menu_id=None, dispatch_menu=False)
    return result


def submit_menu(state, menu_id, answers):
    checksum(menu_id)
    if not isinstance(answers, dict):
        raise ValueError("answers must be an object")
    answer_hash = digest(answers)
    accepted = state["accepted_menu"]
    if accepted and accepted["id"] == menu_id:
        if accepted["answers_sha256"] != answer_hash:
            raise ValueError("already confirmed; use explicit revision")
        return plan(state)
    current = state["menu"]
    if not current or current["id"] != menu_id or set(answers) - set(current["fields"]):
        raise ValueError("stale menu or attempt to modify fixed values")
    request = {**state["request"], **answers}
    candidate = resolve(request, initial_audio_valid=state["initial_audio_valid"], configured=True)
    if candidate["status"] != "configured":
        raise ValueError("unresolved required configuration")
    state.update(request=request, configured=True, show_menu=False, menu=None,
                 accepted_menu={"id": menu_id, "answers_sha256": answer_hash})
    return plan(state)


def revise(state, patch):
    """Explicit edits only: no reuse of stale menu or approval after meaningful changes."""
    if not isinstance(patch, dict):
        raise ValueError("patch must be an object")
    request = {**state["request"], **patch}
    resolve(request, initial_audio_valid=state["initial_audio_valid"], configured=state["configured"])
    if request != state["request"]:
        state.update(request=request, menu=None, accepted_menu=None, visual={})
    return plan(state)


def audio_scope(*, track_id, script, voice_id, language, provider="elevenlabs"):
    identifier(track_id)
    identifier(voice_id)
    identifier(provider)
    if not isinstance(script, str) or not script.strip() or len(script) > 12000:
        raise ValueError("invalid script")
    if not isinstance(language, str) or not language.strip() or len(language) > 40:
        raise ValueError("invalid language")
    return digest({"track": track_id, "script": script, "voice": voice_id,
                   "language": language, "provider": provider})


def authorize_audio(state, scope, receipt_id):
    """Record actual host-verified consent for ONE generation, not permission by itself."""
    checksum(scope)
    identifier(receipt_id)
    current = resolve(state["request"], initial_audio_valid=state["initial_audio_valid"],
                      configured=state["configured"], show_menu=state["show_menu"])
    if current["status"] != "configured" or not current["requires_provider_authorization"]:
        raise ValueError("configuration does not permit external narration")
    existing = state["audio"].get(scope)
    if existing:
        if existing["receipt_id"] != receipt_id:
            raise ValueError("scope already recorded; recover existing generation")
        return existing
    if any(entry["receipt_id"] == receipt_id for entry in state["audio"].values()):
        raise ValueError("single-generation receipt already bound to another scope")
    state["audio"][scope] = {"receipt_id": receipt_id, "status": "authorized",
                             "generation_id": None, "audio_sha256": None}
    return state["audio"][scope]


def reserve_audio(state, scope):
    checksum(scope)
    current = resolve(state["request"], initial_audio_valid=state["initial_audio_valid"],
                      configured=state["configured"], show_menu=state["show_menu"])
    if current["status"] != "configured" or not current["requires_provider_authorization"]:
        raise ValueError("external narration not selected")
    entry = state["audio"].get(scope)
    if not entry:
        raise ValueError("generation not authorized")
    if entry["status"] != "authorized":
        return {"call_provider": False, **entry}
    entry["status"] = "reserved"
    # Host must save reservation BEFORE requesting provider. An uncertain outcome
    # remains reserved; investigate existing generation rather than retrying.
    return {"call_provider": True, **entry}


def record_generation(state, scope, generation_id):
    checksum(scope)
    identifier(generation_id)
    entry = state["audio"].get(scope)
    if not entry or entry["status"] not in ("reserved", "created", "verified"):
        raise ValueError("unreserved generation")
    if entry["generation_id"] and entry["generation_id"] != generation_id:
        raise ValueError("different generation for same scope")
    if entry["status"] != "verified":
        entry.update(status="created", generation_id=generation_id)
    return entry


def record_verified_audio(state, scope, sha256):
    checksum(scope)
    checksum(sha256)
    entry = state["audio"].get(scope)
    if not entry or entry["status"] not in ("created", "verified"):
        raise ValueError("generation not recorded")
    if entry["audio_sha256"] and entry["audio_sha256"] != sha256:
        raise ValueError("unexpected changed audio bytes")
    entry.update(status="verified", audio_sha256=sha256)
    return entry


def visual_review(state, *, configuration_sha256, assets_sha256, kind, evidence_id):
    """Record independently checked evidence for the exact configuration and asset set."""
    checksum(assets_sha256)
    identifier(evidence_id)
    result = plan(state)
    if result["status"] != "configured" or result["configuration_sha256"] != configuration_sha256:
        raise ValueError("review does not match configuration")
    validate_snapshot(result["values"], configuration_sha256)
    required = "user" if result["render_mode"] == "review-first" else "internal"
    if kind != required:
        raise ValueError("wrong review kind")
    candidate = {"configuration_sha256": configuration_sha256, "assets_sha256": assets_sha256,
                 "kind": kind, "evidence_id": evidence_id}
    state["visual"] = candidate
    return candidate


def review_matches(state, configuration_sha256, assets_sha256):
    current = resolve(state["request"], initial_audio_valid=state["initial_audio_valid"],
                      configured=state["configured"], show_menu=state["show_menu"])
    expected_kind = "user" if current.get("render_mode") == "review-first" else "internal"
    return (current["status"] == "configured" and current["configuration_sha256"] == configuration_sha256
            and state["visual"].get("configuration_sha256") == configuration_sha256
            and state["visual"].get("assets_sha256") == assets_sha256
            and state["visual"].get("kind") == expected_kind)


def load_state(path):
    path = Path(path)
    if path.is_symlink() or path.stat().st_size > MAX_STATE_BYTES:
        raise ValueError("unsafe or oversized project state")
    state = json.loads(path.read_text(encoding="utf-8"))
    required = {"schema", "project_id", "request", "initial_audio_valid", "show_menu",
                "configured", "menu", "accepted_menu", "audio", "visual"}
    if not isinstance(state, dict) or set(state) != required or state["schema"] != 1:
        raise ValueError("invalid project state")
    identifier(state["project_id"])
    resolve(state["request"], initial_audio_valid=state["initial_audio_valid"],
            configured=state["configured"], show_menu=state["show_menu"])
    for key in ("audio", "visual"):
        if not isinstance(state[key], dict):
            raise ValueError("invalid project ledger")
    receipts = set()
    for scope, entry in state["audio"].items():
        checksum(scope)
        if not isinstance(entry, dict) or set(entry) != {"receipt_id", "status", "generation_id", "audio_sha256"}:
            raise ValueError("invalid audio record")
        receipt = identifier(entry["receipt_id"])
        if receipt in receipts:
            raise ValueError("duplicate audio receipt")
        receipts.add(receipt)
        status = entry["status"]
        if status not in ("authorized", "reserved", "created", "verified"):
            raise ValueError("invalid audio status")
        if status in ("created", "verified"):
            identifier(entry["generation_id"])
        elif entry["generation_id"] is not None:
            raise ValueError("unexpected generation id")
        if status == "verified":
            checksum(entry["audio_sha256"])
        elif entry["audio_sha256"] is not None:
            raise ValueError("unexpected audio hash")
    for key, fields in (("menu", {"id", "fields"}), ("accepted_menu", {"id", "answers_sha256"})):
        entry = state[key]
        if entry is not None:
            if not isinstance(entry, dict) or set(entry) != fields:
                raise ValueError("invalid menu record")
            checksum(entry["id"])
            if key == "accepted_menu":
                checksum(entry["answers_sha256"])
            elif not isinstance(entry["fields"], list) or any(not isinstance(f, str) for f in entry["fields"]):
                raise ValueError("invalid menu fields")
    return state


def save_state(path, state):
    """Atomic file replacement. One authorized writer per project; no concurrency lock."""
    path = Path(path)
    if path.is_symlink():
        raise ValueError("unsafe project state path")
    raw = (json.dumps(state, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
    if len(raw) > MAX_STATE_BYTES:
        raise ValueError("project state too large")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".state-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(raw)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
