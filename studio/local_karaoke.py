"""Automatic offline karaoke preparation with a fail-closed measured fallback."""
import json
import sys
from pathlib import Path

from studio.acoustic_guide import guide_for_audio
from studio.contract import sha256
from studio.execution import command, emit, RenderPaused, CommandTimeout, policy
from studio.karaoke import make_draft
from studio.lyrics import read_json
from studio.phoneme_lexicon import encode_words
from studio.phonetic_model import readiness
from studio.asr_backend import readiness as asr_readiness
from studio.asr_chunks import transcribe_blocks
from studio.hybrid_alignment import combine
from studio.lyrics import validate_transcript


def prepare(audio, lyrics, cache, *, model_dir=None, pronunciations=None, threads=4,
            budget_seconds=None, command_timeout=1200, transcript=None, asr_model_dir=None,
            asr_manifest=None, language="es", asr_chunk_seconds=30, voice_focus=False):
    """No input prompts, dependency installs, downloads or provider calls.

    If the pinned model is ready, run CTC in the bounded child process. If
    unavailable, retain unmarked words and produce a measured navigation guide.
    A failed/paused real inference is not silently downgraded.
    """
    if not 1 <= threads <= 8 or (budget_seconds is not None and not 1 <= budget_seconds <= 3600):
        raise ValueError("invalid local analysis budget or threads")
    draft = make_draft(audio, lyrics)
    model = readiness(model_dir)
    asr = asr_readiness(asr_model_dir,asr_manifest)
    observed = read_json(transcript) if transcript else None
    if observed is not None:validate_transcript(observed,audio)
    asr_stats = None
    words = [w["text"] for line in draft["lines"] for w in line["words"]]
    lexicon = read_json(pronunciations) if pronunciations else None
    try:
        phones = sum(map(len, encode_words(words, lexicon)))
        lexical = {"phones": phones, "ready": True}
    except ValueError as exc:
        lexical = {"phones": None, "ready": False, "reason": str(exc)}
    with policy(command_timeout):
        guide, stats = guide_for_audio(audio, draft, Path(cache), budget_seconds)
        if observed is None and asr["ready_to_attempt"]:
            observed,asr_stats=transcribe_blocks(audio,asr_model_dir,asr_manifest,Path(cache),language,budget_seconds,asr_chunk_seconds,voice_focus)
            emit("karaoke_local_backend",backend="local-asr")
        if model["ready_to_attempt"] and lexical["ready"]:
            worker = [sys.executable, "-m", "studio.phonetic_worker", audio, lyrics, model_dir,
                      Path(cache), "--threads", threads]
            if pronunciations:
                worker += ["--pronunciations", pronunciations]
            if budget_seconds:
                worker += ["--budget-seconds", budget_seconds]
            emit("karaoke_local_backend", backend="phonetic-ctc")
            try:
                inferred = json.loads(command(worker, forward_phonetic=True))
            except CommandTimeout as exc:
                raise RenderPaused(str(exc)) from exc
            if inferred.get("state") == "paused":
                raise RenderPaused("verified acoustic chunks retained")
            if (inferred.get("audio_sha256") != draft["audio_sha256"]
                    or inferred.get("lyrics_sha256") != draft["lyrics_sha256"]):
                raise ValueError("phonetic result belongs to different inputs")
            draft = inferred
            backend = "hybrid-ctc-transcript" if observed is not None else "phonetic-ctc"
        else:
            backend = ("local-asr" if asr_stats else "observed-transcript") if observed is not None else "acoustic-guide-only"
            emit("karaoke_local_backend", backend=backend)
    if sha256(audio) != draft["audio_sha256"] or sha256(lyrics) != draft["lyrics_sha256"]:
        raise ValueError("local preparation inputs changed")
    if observed is not None:
        draft=combine(draft,audio,observed,guide,phonetic=backend=="hybrid-ctc-transcript")
    draft["acoustic_guide"] = guide
    draft["local_preparation"] = {
        "backend": backend, "phonetic_model": model, "lexical_preflight": lexical,
        "guide_checkpoint": stats, "alignment_performed": backend != "acoustic-guide-only",
        "asr_model":asr,"asr_checkpoint":asr_stats,"transcript_source":"imported" if transcript else "local-asr" if asr_stats else None,
        "review_required": True, "provider_calls": False,
        "note": "Signal events are not words, syllables or verified phonemes."
    }
    return draft
