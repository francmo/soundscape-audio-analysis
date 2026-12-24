"""Auto-tagging semantico con LAION-CLAP su vocabolario italiano.

v0.2.1: introduce tagging empirico per segmento di 10s. Per ogni finestra
calcola la similarità coseno fra embedding audio e embedding di 70 prompt
italiani (editabili in `references/clap_vocabulary_it.json`) e restituisce
top-K tag. Embedding audio e prompt salvati nel summary (base64 float16)
per ricerca semantica futura.

Import lazy di torch, laion_clap, transformers per non pagare ~1 GB al
boot del CLI.
"""
from __future__ import annotations
import base64
import os
import warnings
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any
import numpy as np

os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
warnings.filterwarnings("ignore", category=FutureWarning)

from . import config
from .device import resolve_device, log_device
from .serialization import load as load_json
from .utils import scarica_file


CLAP_CHECKPOINT_DIR = Path.home() / ".cache" / "clap"
CLAP_CHECKPOINT_FILE = CLAP_CHECKPOINT_DIR / "music_audioset_epoch_15_esc_90.14.pt"
VOCAB_PATH = config.REFERENCES_DIR / "clap_vocabulary_it.json"

_CLAP_MODEL_SINGLETON = None
_CLAP_DEVICE = None


@dataclass
class ClapResult:
    """Output di `clap_summary`."""
    enabled: bool
    model_name: str = ""
    device: str = ""
    vocabulary_size: int = 0
    vocabulary_version: str = ""
    academic_mapping_version: str = ""
    segment_seconds: float = 0.0
    timeline: list[dict] = field(default_factory=list)
    top_global: list[dict] = field(default_factory=list)
    academic_hints: dict = field(default_factory=dict)
    embeddings_audio_b64: str = ""
    embeddings_prompts_b64: str = ""
    embeddings_shape: list[int] = field(default_factory=list)
    # v0.20.0: identificativo e impronta del checkpoint che ha prodotto gli
    # embedding, cosi' ogni summary dichiara con quale modello e' nato e un
    # valutatore puo' rifiutarsi di confrontare embedding di checkpoint
    # diversi (lezione 10 addendum heritage).
    checkpoint_file: str = ""
    checkpoint_sha256: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _ensure_checkpoint() -> Path:
    """Scarica il checkpoint CLAP (2,35 GB) se manca o è incompleto."""
    if (not CLAP_CHECKPOINT_FILE.exists()
            or CLAP_CHECKPOINT_FILE.stat().st_size != config.CLAP_CHECKPOINT_BYTE):
        scarica_file(config.CLAP_CHECKPOINT_URL, CLAP_CHECKPOINT_FILE,
                     config.CLAP_CHECKPOINT_BYTE)
    return CLAP_CHECKPOINT_FILE


def _maybe_go_offline() -> None:
    """v0.19.1 (C7 addendum performance): evita round-trip HF Hub inutili.

    Quando il checkpoint CLAP e la cache Hugging Face del text encoder
    (roberta-base) esistono già in locale, imposta HF_HUB_OFFLINE per il
    processo, eliminando il warning "unauthenticated requests" e la latenza
    di rete a ogni load. Rispetta un valore già impostato dall'utente.
    Se il load dovesse comunque fallire, `load_clap_model` ritenta online.
    """
    import os as _os
    if _os.environ.get("HF_HUB_OFFLINE") is not None:
        return
    hub_dir = Path.home() / ".cache" / "huggingface" / "hub"
    if not hub_dir.exists():
        return
    # I text branch che laion_clap tocca al load (verificato sulla cache
    # reale: bert-base-uncased e facebook/bart-base; roberta per i
    # checkpoint 630k). Basta che uno sia in cache: in caso di miss il
    # chiamante ritenta online.
    text_models_cached = any(
        any(hub_dir.glob(f"models--{name}*"))
        for name in ("bert-base-uncased", "facebook--bart-base", "roberta-base")
    )
    if CLAP_CHECKPOINT_FILE.exists() and text_models_cached:
        _os.environ["HF_HUB_OFFLINE"] = "1"
        _os.environ["_SOUNDSCAPE_SET_HF_OFFLINE"] = "1"


def load_clap_model(device: str | None = None):
    """Carica il modello CLAP in singleton. Idempotente."""
    global _CLAP_MODEL_SINGLETON, _CLAP_DEVICE
    if _CLAP_MODEL_SINGLETON is not None:
        return _CLAP_MODEL_SINGLETON, _CLAP_DEVICE

    import os as _os
    # La guardia offline DEVE precedere l'import di laion_clap/transformers:
    # huggingface_hub congela le env var (HF_HUB_OFFLINE compresa) al momento
    # dell'import dei suoi constants.
    _maybe_go_offline()
    import torch
    import laion_clap

    resolved = resolve_device(device or config.SEMANTIC_DEVICE)
    ckpt = str(_ensure_checkpoint())

    # amodel 'HTSAT-base' matcha il checkpoint music_audioset_epoch_15_esc_90
    model = laion_clap.CLAP_Module(enable_fusion=False, amodel="HTSAT-base")
    try:
        model.load_ckpt(ckpt)
    except Exception as e:
        # Se l'offline mode l'abbiamo imposto noi e il load è fallito
        # (cache HF incompleta), ritenta una volta online.
        if _os.environ.pop("_SOUNDSCAPE_SET_HF_OFFLINE", None):
            _os.environ.pop("HF_HUB_OFFLINE", None)
            model = laion_clap.CLAP_Module(enable_fusion=False, amodel="HTSAT-base")
            try:
                model.load_ckpt(ckpt)
            except Exception as e2:
                raise RuntimeError(
                    f"Impossibile caricare checkpoint CLAP da {ckpt}: {e2}"
                ) from e2
        else:
            raise RuntimeError(f"Impossibile caricare checkpoint CLAP da {ckpt}: {e}") from e

    # Sposta su device se possibile. laion_clap non espone API pulita per
    # il move, quindi usiamo l'attributo .model interno.
    try:
        if resolved != "cpu":
            torch_device = torch.device(resolved)
            model.model.to(torch_device)
            _CLAP_DEVICE = resolved
        else:
            _CLAP_DEVICE = "cpu"
    except Exception:
        _CLAP_DEVICE = "cpu"

    _CLAP_MODEL_SINGLETON = model
    log_device("LAION-CLAP", _CLAP_DEVICE)
    return model, _CLAP_DEVICE


def load_vocabulary(path: Path | None = None) -> dict:
    """Carica il vocabolario italiano dei prompt."""
    return load_json(path or VOCAB_PATH)


def load_user_vocabulary(path: Path) -> dict:
    """Carica e normalizza un vocabolario CLAP dell'utente (v0.20.0, P1
    addendum heritage).

    Schema minimo: ``{"prompts": [{"text": ...} | {"prompt": ...}]}``. Ogni
    prompt puo' portare metadati liberi (``id``, ``category``, ``vocal``,
    ``tradizione``, ...); gli ``id`` mancanti vengono autogenerati (v001,
    v002, ...). Top-level riconosciuti: ``name``, ``version``, ``language``
    (alias ``lingua``), ``model``. Ritorna il vocabolario normalizzato con
    in piu' ``name`` (default: stem del file), ``language`` e
    ``content_sha256`` (impronta del file sorgente).
    """
    import hashlib
    path = Path(path)
    raw_bytes = path.read_bytes()
    import json as _json
    voc = _json.loads(raw_bytes.decode("utf-8"))
    prompts_in = voc.get("prompts")
    if not isinstance(prompts_in, list) or not prompts_in:
        raise ValueError(f"vocabolario senza lista 'prompts': {path}")

    prompts: list[dict] = []
    for i, p in enumerate(prompts_in):
        if not isinstance(p, dict):
            raise ValueError(f"prompt non a dizionario in {path} (indice {i})")
        text = p.get("text") or p.get("prompt") or ""
        if not str(text).strip():
            raise ValueError(f"prompt senza testo in {path} (indice {i})")
        entry = dict(p)
        entry["text"] = str(text)
        entry.setdefault("id", f"v{i + 1:03d}")
        entry.setdefault("category", entry.get("tradizione", ""))
        prompts.append(entry)

    return {
        "name": str(voc.get("name") or path.stem),
        "version": str(voc.get("version", "")),
        "language": str(voc.get("language") or voc.get("lingua") or ""),
        "model": str(voc.get("model", "")),
        "source_file": path.name,
        "content_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "prompts": prompts,
    }


# v0.20.0 (lezione 10 addendum heritage): impronta SHA-256 del checkpoint,
# memoizzata su (path, size, mtime) perché il file pesa 2,35 GB e l'impronta
# entra in ogni chiave di cache dei prompt e in ogni summary.
_CHECKPOINT_FP_CACHE: dict[tuple, str] = {}


def checkpoint_fingerprint(path: Path | None = None) -> str:
    """SHA-256 del checkpoint CLAP; stringa vuota se il file non esiste.

    Non scarica mai il checkpoint: l'assenza e' uno stato legittimo (il
    download avviene solo quando serve il modello vero).
    """
    p = Path(path) if path is not None else CLAP_CHECKPOINT_FILE
    try:
        st = p.stat()
    except OSError:
        return ""
    key = (str(p), st.st_size, int(st.st_mtime))
    cached = _CHECKPOINT_FP_CACHE.get(key)
    if cached is not None:
        return cached
    import hashlib
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    digest = h.hexdigest()
    _CHECKPOINT_FP_CACHE[key] = digest
    return digest


# v0.19.1 (A2 addendum performance): cache degli embedding dei prompt.
# Prima di questa cache il forward del text encoder sui 251 prompt del
# vocabolario veniva rifatto identico per OGNI file di un corpus. La cache
# in memoria copre il processo corrente; quella su disco (npz accanto al
# checkpoint) copre i run successivi e si invalida da sola a ogni modifica
# del vocabolario.
# v0.20.0 (lezione 10 addendum heritage): la chiave include anche l'impronta
# SHA-256 del checkpoint, non solo il suo nome: un checkpoint sostituito a
# parita' di nome non deve mai essere servito dalla cache di quello vecchio.
_PROMPT_EMB_CACHE: dict[str, np.ndarray] = {}


def _prompts_cache_key(prompts: list[str]) -> str:
    import hashlib
    h = hashlib.md5()
    h.update(config.CLAP_MODEL_NAME.encode("utf-8"))
    h.update(b"\x00")
    h.update(checkpoint_fingerprint().encode("ascii"))
    for p in prompts:
        h.update(b"\x00")
        h.update(p.encode("utf-8"))
    return h.hexdigest()


def _prompt_emb_disk_path(key: str) -> Path:
    # Prefisso v2: distingue le cache con impronta del checkpoint nella
    # chiave da quelle legacy (solo nome+testi), che vengono invalidate
    # esplicitamente da _sweep_legacy_prompt_caches.
    return CLAP_CHECKPOINT_DIR / f"prompt_embeddings_v2_{key}.npz"


def _sweep_legacy_prompt_caches() -> None:
    """Rimuove le cache npz legacy senza impronta del checkpoint (v0.20.0).

    Best-effort: sono pure cache rigenerabili, ma lasciarle su disco
    permetterebbe a un downgrade della skill di riusarle con un checkpoint
    diverso da quello che le ha prodotte.
    """
    import re
    legacy = re.compile(r"^prompt_embeddings_[0-9a-f]{32}\.npz$")
    try:
        for p in CLAP_CHECKPOINT_DIR.iterdir():
            if legacy.match(p.name):
                try:
                    p.unlink()
                except OSError:
                    pass
    except OSError:
        pass


def embed_prompts(prompts: list[str], device: str | None = None,
                  use_cache: bool = True) -> np.ndarray:
    """Forward testuale di CLAP su una lista di prompt, con cache (v0.19.1)."""
    if not use_cache:
        model, dev = load_clap_model(device=device)
        embeddings = model.get_text_embedding(prompts, use_tensor=False)
        return np.asarray(embeddings, dtype=np.float32)

    key = _prompts_cache_key(prompts)
    cached = _PROMPT_EMB_CACHE.get(key)
    if cached is not None:
        return cached

    disk_path = _prompt_emb_disk_path(key)
    if disk_path.exists():
        try:
            with np.load(disk_path) as data:
                emb = np.asarray(data["embeddings"], dtype=np.float32)
            if emb.ndim == 2 and emb.shape[0] == len(prompts):
                _PROMPT_EMB_CACHE[key] = emb
                return emb
        except Exception:
            pass  # cache su disco corrotta: si rigenera sotto

    model, dev = load_clap_model(device=device)
    embeddings = model.get_text_embedding(prompts, use_tensor=False)
    emb = np.asarray(embeddings, dtype=np.float32)
    _PROMPT_EMB_CACHE[key] = emb
    try:
        CLAP_CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(disk_path, embeddings=emb)
        _sweep_legacy_prompt_caches()
    except Exception:
        pass  # la cache su disco è best-effort
    return emb


def embed_audio_segments(
    waveform: np.ndarray,
    sr: int,
    segment_seconds: float = config.CLAP_SEGMENT_S,
    target_sr: int = 48000,
) -> tuple[np.ndarray, list[tuple[float, float]]]:
    """Spezza l'audio in segmenti e calcola embedding CLAP per ognuno.

    CLAP richiede 48 kHz mono float32. Resample interno.
    """
    import librosa
    model, _dev = load_clap_model()

    if sr != target_sr:
        waveform = librosa.resample(waveform, orig_sr=sr, target_sr=target_sr)
        sr = target_sr

    chunk_samples = int(segment_seconds * sr)
    n_chunks = max(1, int(np.ceil(len(waveform) / chunk_samples)))

    # v0.19.2 (A3 addendum performance): batch dei chunk di lunghezza piena
    # (config.INFERENCE_BATCH_SIZE), coda parziale da sola. Embedding per
    # chunk invariati (HTSAT in eval mode).
    full_chunks: list[tuple[int, np.ndarray, tuple[float, float]]] = []
    tail_chunk: tuple[int, np.ndarray, tuple[float, float]] | None = None
    for i in range(n_chunks):
        a = i * chunk_samples
        b = min(a + chunk_samples, len(waveform))
        chunk = waveform[a:b]
        if len(chunk) < sr * 0.5:
            continue
        entry = (i, chunk.astype(np.float32), (a / sr, b / sr))
        if len(chunk) == chunk_samples:
            full_chunks.append(entry)
        else:
            tail_chunk = entry

    scored: list[tuple[int, np.ndarray, tuple[float, float]]] = []
    batch_size = max(1, int(config.INFERENCE_BATCH_SIZE))
    for start in range(0, len(full_chunks), batch_size):
        group = full_chunks[start:start + batch_size]
        batch = np.stack([c for _i, c, _b in group], axis=0)
        emb = model.get_audio_embedding_from_data(x=batch, use_tensor=False)
        emb = np.asarray(emb, dtype=np.float32)
        for row, (idx, _c, bnd) in enumerate(group):
            scored.append((idx, emb[row], bnd))
    if tail_chunk is not None:
        idx, chunk, bnd = tail_chunk
        emb = model.get_audio_embedding_from_data(
            x=chunk[np.newaxis, :], use_tensor=False
        )
        scored.append((idx, np.asarray(emb[0], dtype=np.float32), bnd))

    if not scored:
        return np.zeros((0, 512), dtype=np.float32), []
    scored.sort(key=lambda t: t[0])
    embeddings = [e for _i, e, _b in scored]
    bounds = [b for _i, _e, b in scored]
    return np.stack(embeddings, axis=0), bounds


def tag_segments(
    audio_emb: np.ndarray,
    prompt_emb: np.ndarray,
    prompts: list[dict],
    bounds: list[tuple[float, float]],
    top_k: int = config.CLAP_TOP_K,
) -> list[dict]:
    """Cosine similarity audio-prompt, top-K per segmento."""
    if audio_emb.size == 0 or prompt_emb.size == 0:
        return []
    a = audio_emb / (np.linalg.norm(audio_emb, axis=1, keepdims=True) + 1e-9)
    p = prompt_emb / (np.linalg.norm(prompt_emb, axis=1, keepdims=True) + 1e-9)
    sim = a @ p.T  # (n_segments, n_prompts)

    segments: list[dict] = []
    for seg_idx, (t_start, t_end) in enumerate(bounds):
        scores = sim[seg_idx]
        top_idx = np.argsort(scores)[::-1][:top_k]
        segments.append({
            "t_start_s": round(float(t_start), 2),
            "t_end_s": round(float(t_end), 2),
            "tags": [
                {
                    "id": prompts[int(i)]["id"],
                    "prompt": prompts[int(i)]["text"],
                    "category": prompts[int(i)].get("category", ""),
                    "score": round(float(scores[int(i)]), 4),
                }
                for i in top_idx
            ],
        })
    return segments


def global_top_tags(
    audio_emb: np.ndarray, prompt_emb: np.ndarray, prompts: list[dict], top_k: int = 15
) -> list[dict]:
    """Top tag aggregati su tutto il file (media similarità)."""
    if audio_emb.size == 0 or prompt_emb.size == 0:
        return []
    a = audio_emb / (np.linalg.norm(audio_emb, axis=1, keepdims=True) + 1e-9)
    p = prompt_emb / (np.linalg.norm(prompt_emb, axis=1, keepdims=True) + 1e-9)
    sim = a @ p.T  # (n_segments, n_prompts)
    mean_sim = np.mean(sim, axis=0)
    top_idx = np.argsort(mean_sim)[::-1][:top_k]
    return [
        {
            "id": prompts[int(i)]["id"],
            "prompt": prompts[int(i)]["text"],
            "category": prompts[int(i)].get("category", ""),
            "score": round(float(mean_sim[int(i)]), 4),
        }
        for i in top_idx
    ]


def _encode_float16(a: np.ndarray) -> str:
    """Comprime a float16 e ritorna base64 per serializzazione JSON."""
    return base64.b64encode(a.astype(np.float16).tobytes()).decode("ascii")


def tag_custom_vocabulary(
    vocab: dict,
    audio_emb: np.ndarray,
    bounds: list[tuple[float, float]],
    classifier: dict | None = None,
    prompt_emb: np.ndarray | None = None,
    top_k: int = config.CLAP_TOP_K,
    include_embeddings: bool = True,
) -> dict:
    """Applica un vocabolario utente normalizzato agli embedding audio gia'
    calcolati e ritorna il blocco per ``clap["custom_vocabularies"]``
    (v0.20.0, P1 addendum heritage).

    Un solo embedding audio, N insiemi di prompt: il costo marginale di un
    vocabolario in piu' e' il solo forward testuale (in cache). La guardia
    anti-allucinazione e' generalizzata: metadato ``vocal`` per prompt
    quando dichiarato, altrimenti keyword della lingua del vocabolario
    (lezione 2 addendum heritage). Le mappature accademiche (Schafer,
    Krause, Schaeffer, Smalley) restano legate al vocabolario nativo e qui
    non vengono applicate.

    ``prompt_emb`` permette di iniettare embedding gia' pronti (test).
    """
    from .clap_mapping import mark_speech_hallucinations, vocal_keywords_for_language

    prompts = vocab["prompts"]
    texts = [p["text"] for p in prompts]
    if prompt_emb is None:
        prompt_emb = embed_prompts(texts)
    prompt_emb = np.asarray(prompt_emb, dtype=np.float32)

    timeline = tag_segments(audio_emb, prompt_emb, prompts, bounds, top_k=top_k)
    top_global = global_top_tags(audio_emb, prompt_emb, prompts)

    vocal_by_id = {p["id"]: bool(p["vocal"]) for p in prompts if "vocal" in p}
    keywords = vocal_keywords_for_language(vocab.get("language", ""))
    if vocal_by_id or keywords:
        guard_state = "attiva"
        top_global = mark_speech_hallucinations(
            top_global, classifier, keywords=keywords, vocal_by_id=vocal_by_id
        )
    else:
        # Senza keyword per la lingua e senza metadati vocal la guardia non
        # ha basi per decidere: lo si dichiara invece di tacere (prima un
        # vocabolario non italiano la attraversava in silenzio).
        guard_state = "inattiva (lingua non coperta e nessun metadato vocal)"

    block = {
        "name": vocab.get("name", ""),
        "version": vocab.get("version", ""),
        "language": vocab.get("language", ""),
        "source_file": vocab.get("source_file", ""),
        "content_sha256": vocab.get("content_sha256", ""),
        "vocabulary_size": len(prompts),
        "hallucination_guard": guard_state,
        "checkpoint_file": CLAP_CHECKPOINT_FILE.name,
        "checkpoint_sha256": checkpoint_fingerprint(),
        "timeline": timeline,
        "top_global": top_global,
    }
    if include_embeddings:
        block["embeddings_prompts_b64"] = _encode_float16(prompt_emb)
        block["embeddings_prompts_shape"] = list(prompt_emb.shape)
    return block


def clap_summary(
    waveform: np.ndarray,
    sr: int,
    enable: bool = True,
    segment_seconds: float = config.CLAP_SEGMENT_S,
    top_k: int = config.CLAP_TOP_K,
    include_embeddings: bool = True,
    classifier: dict | None = None,
    custom_vocab_paths: list[Path] | None = None,
) -> dict:
    """Pipeline CLAP completa: carica vocabolario, embed audio + prompts,
    tag per segmento + globale. Ritorna dict serializzabile.

    v0.20.0: ``custom_vocab_paths`` (P1 addendum heritage) applica in piu'
    N vocabolari dell'utente sugli stessi embedding audio; i risultati
    finiscono nel campo additivo ``custom_vocabularies``.
    """
    if not enable:
        return {"enabled": False, "reason": "disabled"}

    vocab = load_vocabulary()
    prompts = vocab["prompts"]
    prompt_texts = [p["text"] for p in prompts]

    audio_emb, bounds = embed_audio_segments(waveform, sr, segment_seconds=segment_seconds)
    prompt_emb = embed_prompts(prompt_texts)

    timeline = tag_segments(audio_emb, prompt_emb, prompts, bounds, top_k=top_k)
    top_global = global_top_tags(audio_emb, prompt_emb, prompts)

    _model, dev = load_clap_model()

    # v0.4.0: calcola hint accademici aggregati sui top-20. Wrapping
    # difensivo: se il mapping non carica (file mancante o malformato)
    # la pipeline non si interrompe e il campo resta {"available": False}.
    academic_hints: dict = {}
    academic_mapping_version = ""
    try:
        import sys as _sys
        from .clap_mapping import aggregate_academic_hints, load_academic_mapping
        mapping = load_academic_mapping()
        academic_mapping_version = mapping.get("version", "")
        top20 = global_top_tags(audio_emb, prompt_emb, prompts, top_k=20)
        # v0.6.6: passa classifier per cross-check Krause da PANNs frame
        academic_hints = aggregate_academic_hints(
            top20, vocab, mapping, classifier=classifier
        )
    except Exception as e:
        import sys as _sys
        print(
            f"[semantic_clap] Errore calcolo academic_hints: {e}",
            file=_sys.stderr, flush=True,
        )
        academic_hints = {"available": False, "reason": f"hints error: {e}"}

    result = ClapResult(
        enabled=True,
        model_name=vocab.get("model", "LAION-CLAP"),
        device=dev,
        vocabulary_size=len(prompts),
        vocabulary_version=vocab.get("version", "1.0"),
        academic_mapping_version=academic_mapping_version,
        segment_seconds=segment_seconds,
        timeline=timeline,
        top_global=top_global,
        academic_hints=academic_hints,
        checkpoint_file=CLAP_CHECKPOINT_FILE.name,
        checkpoint_sha256=checkpoint_fingerprint(),
    )
    if include_embeddings:
        result.embeddings_audio_b64 = _encode_float16(audio_emb)
        result.embeddings_prompts_b64 = _encode_float16(prompt_emb)
        result.embeddings_shape = [list(audio_emb.shape), list(prompt_emb.shape)]

    out = result.to_dict()

    # v0.20.0 (P1 addendum heritage): vocabolari utente sugli stessi
    # embedding audio. Campo additivo, presente solo se richiesto.
    if custom_vocab_paths:
        blocks = []
        for vp in custom_vocab_paths:
            voc_user = load_user_vocabulary(Path(vp))
            blocks.append(tag_custom_vocabulary(
                voc_user, audio_emb, bounds,
                classifier=classifier, top_k=top_k,
                include_embeddings=include_embeddings,
            ))
        out["custom_vocabularies"] = blocks

    return out
