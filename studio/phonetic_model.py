"""Pinned offline IPA acoustic model; safe tensor weights only, no auto downloads."""
import importlib.metadata
import os
from pathlib import Path
from studio.contract import sha256
from studio.phoneme_lexicon import IPA, BLANK

MODEL_ID="Cnam-LMSSC/wav2vec2-spanish-phonemizer"
MODEL_REVISION="6e8a11b261acab0fb6ab6258b7082a2e88b4ed36"
WEIGHTS_SHA256="7908db3be13eb7c0012a9479dea3746d25152c6ea24d041e07b1a28f6e20fa2f"
SAMPLE_RATE=16000
FRAME_STRIDE=320
RECEPTIVE_FIELD=400
WINDOW_SECONDS=20
CONTEXT_SECONDS=2

def runtime_versions():
    result={}
    for name in ("torch","transformers","safetensors","numpy"):
        try:result[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:result[name]=None
    return result

def readiness(model_dir=None):
    versions=runtime_versions()
    weights=False;reason="explicit local model directory required"
    if model_dir is not None:
        try:
            verify_weights(model_dir)
            weights=True;reason=None
        except (ValueError,OSError) as exc:reason=str(exc)
    return {"model":MODEL_ID,"revision":MODEL_REVISION,"weights_verified":weights,
            "dependencies":versions,"ready_to_attempt":weights and all(versions.values()),
            "reason":reason or ("missing local runtime" if not all(versions.values()) else None),
            "inference_certified":False,"network":False}

def verify_weights(model_dir):
    root=Path(model_dir).resolve()
    weight=root/"model.safetensors"
    if not root.is_dir() or not weight.is_file() or weight.is_symlink():
        raise ValueError("pinned local model.safetensors required; no automatic downloads")
    if not 350_000_000<=weight.stat().st_size<=400_000_000 or sha256(weight)!=WEIGHTS_SHA256:
        raise ValueError("phonetic model SHA-256 differs from pinned upstream")
    return root

class LocalAcousticModel:
    def __init__(self, root, threads=4):
        if not 1<=threads<=8:raise ValueError("CPU threads outside 1–8")
        # Set before importing optional ML runtimes. No remote model identifiers,
        # custom model code, pickle weights, tokenizers, or remote preprocessor.
        os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",
                          HF_HUB_DISABLE_TELEMETRY="1",DO_NOT_TRACK="1")
        if not all(runtime_versions().values()):
            raise ValueError("optional local torch, transformers and safetensors runtime required")
        root=verify_weights(root)
        import torch
        from transformers import Wav2Vec2Config,Wav2Vec2ForCTC
        self.torch=torch
        torch.set_num_threads(threads)
        config=Wav2Vec2Config(
            vocab_size=len(IPA),pad_token_id=BLANK,bos_token_id=1,eos_token_id=2,
            hidden_size=768,num_hidden_layers=12,num_attention_heads=12,intermediate_size=3072,
            conv_dim=(512,)*7,conv_stride=(5,2,2,2,2,2,2),conv_kernel=(10,3,3,3,3,2,2),
            conv_bias=False,feat_extract_norm="group",do_stable_layer_norm=False,
            num_conv_pos_embeddings=128,num_conv_pos_embedding_groups=16,
            add_adapter=False,apply_spec_augment=False
        )
        model,info=Wav2Vec2ForCTC.from_pretrained(str(root),config=config,
            local_files_only=True,use_safetensors=True,output_loading_info=True)
        if any(info.get(k) for k in ("missing_keys","unexpected_keys","mismatched_keys","error_msgs")):
            raise ValueError("pinned phonetic weights do not match declared Wav2Vec2 architecture")
        self.model=model.cpu().eval()

    def __call__(self, pcm):
        import numpy as np
        torch=self.torch
        pcm=np.asarray(pcm,dtype=np.float32)
        # Matches the upstream 16 kHz normalized feature extractor.
        pcm=(pcm-pcm.mean())/np.sqrt(pcm.var()+1e-7)
        with torch.inference_mode():
            logits=self.model(torch.from_numpy(pcm).unsqueeze(0)).logits[0]
            result=torch.log_softmax(logits.float(),dim=-1).cpu().numpy()
        if result.shape!=((len(pcm)-RECEPTIVE_FIELD)//FRAME_STRIDE+1,len(IPA)):
            raise ValueError("acoustic model returned incompatible frame lattice")
        return result
