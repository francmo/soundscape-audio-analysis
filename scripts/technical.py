"""Analisi tecnica: livelli, dinamica, LUFS EBU R128, clipping, DC offset.

Porting dal toolkit originale (analyze.py) con refactor in funzioni piccole,
riusabili e testabili separatamente.

v0.22.0 (audit di giugno 2026, confermato dalla revisione di Astra). Clipping,
DC offset e picco del file si misurano sul segnale nativo, canale per canale
alla frequenza del file; i livelli (picco, RMS, cresta, gamma e fondo) restano
sul segnale di analisi, il downmix a 22050 Hz, come insieme coerente.
"""
from pathlib import Path
import subprocess
from typing import Any
import numpy as np

from . import config
from .utils import run_cmd, check_binary
from .locale_it import (DIAGNOSI_CLIPPING_OK, DIAGNOSI_CLIPPING_KO, DIAGNOSI_DC_OK,
                        DIAGNOSI_DC_KO, DIAGNOSI_NON_VALUTABILE)


def compute_levels(y: np.ndarray, hop: int = config.HOP_LENGTH) -> dict:
    """Calcola peak, RMS, crest, dynamic_range e noise_floor stimati.

    Dynamic range: P95 - P10 dei frame RMS (in dB).
    Noise floor: P5 dei frame RMS (in dB).

    v0.21.0 (rilievo R25 della prova pilota). I frame RMS coprono solo il
    segnale (center=False). Fino alla 0.20.0 i frame ai bordi erano
    riempiti di zeri, e sui file corti il rumore di fondo usciva più basso
    del vero (seno stazionario di 1 s, -10,98 dB contro -9,03). Quando
    l'ultimo frame intero non arriva alla fine, si aggiunge una finestra
    ancorata alla fine del segnale, così un evento nella coda resta nei
    percentili (revisione di Astra, rilievo R14). Sotto i 4096 campioni il
    frame è il file intero.
    """
    import librosa
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    peak_db = 20 * np.log10(peak + 1e-12)
    rms = float(np.sqrt(np.mean(y ** 2))) if y.size else 0.0
    rms_db = 20 * np.log10(rms + 1e-12)
    crest_db = peak_db - rms_db

    n_frame = min(4096, int(y.size))
    if n_frame:
        frame_rms = librosa.feature.rms(y=y, frame_length=n_frame, hop_length=hop,
                                        center=False)[0]
        coperti = (frame_rms.size - 1) * hop + n_frame
        if coperti < y.size:
            coda = np.asarray(y[-n_frame:], dtype=np.float64)
            frame_rms = np.append(frame_rms, np.sqrt(np.mean(coda ** 2)))
    else:
        frame_rms = np.zeros(1)
    frame_rms_db = 20 * np.log10(frame_rms + 1e-12)
    dyn_range = float(np.percentile(frame_rms_db, 95) - np.percentile(frame_rms_db, 10))
    noise_floor = float(np.percentile(frame_rms_db, 5))

    return {
        "peak_dbfs": round(peak_db, 2),
        "rms_dbfs": round(rms_db, 2),
        "crest_db": round(crest_db, 2),
        "dynamic_range_db": round(dyn_range, 2),
        "noise_floor_db": round(noise_floor, 2),
    }


def compute_lufs(path: str | Path) -> dict:
    """Calcola Integrated LUFS, LRA, True Peak via ffmpeg ebur128.

    Porting da analyze.py::ebur128().
    """
    if not check_binary("ffmpeg"):
        return {"integrated_lufs": None, "lra": None, "true_peak_db": None, "error": "ffmpeg non disponibile"}

    r = run_cmd([
        "ffmpeg", "-nostats", "-i", str(path),
        "-filter_complex", "ebur128=peak=true",
        "-f", "null", "-",
    ])
    out = r.stderr
    info = {"integrated_lufs": None, "lra": None, "true_peak_db": None}
    if "Summary:" not in out:
        return info
    block = out.split("Summary:")[-1]
    for line in block.splitlines():
        line = line.strip()
        if line.startswith("I:"):
            try:
                info["integrated_lufs"] = float(line.split()[1])
            except (IndexError, ValueError):
                pass
        elif line.startswith("LRA:"):
            try:
                info["lra"] = float(line.split()[1])
            except (IndexError, ValueError):
                pass
        elif line.startswith("Peak:"):
            try:
                info["true_peak_db"] = float(line.split()[1])
            except (IndexError, ValueError):
                pass
    return info


def detect_clipping(y: np.ndarray, threshold: float = config.CLIPPING_THRESHOLD) -> dict:
    clipped = int(np.sum(np.abs(y) >= threshold))
    total = int(y.size)
    pct = 100.0 * clipped / max(total, 1)
    verdict = DIAGNOSI_CLIPPING_KO if pct > 0.001 else DIAGNOSI_CLIPPING_OK
    return {
        "samples": clipped,
        "total_samples": total,
        "pct": round(pct, 6),
        "threshold": threshold,
        "verdict": verdict,
    }


def detect_dc_offset(y: np.ndarray, threshold: float = config.DC_OFFSET_THRESHOLD) -> dict:
    dc = float(np.mean(y)) if y.size else 0.0
    verdict = DIAGNOSI_DC_KO if abs(dc) > threshold else DIAGNOSI_DC_OK
    return {
        "offset": round(dc, 6),
        "threshold": threshold,
        "verdict": verdict,
    }


# Frame per blocco nelle statistiche sul segnale nativo (v0.22.0), circa 8 MB
# per blocco su un file stereo in float32.
NATIVO_BLOCCO_FRAME = 1 << 20


class LetturaNativaNonRiuscita(RuntimeError):
    """La lettura del segnale nativo con ffmpeg non è riuscita; il messaggio
    dice perché (v0.22.0, revisione di Astra sulla 0.22.0, rilievo N04)."""


def _accumula_nativo(acc: dict, blocco: np.ndarray, soglia: float) -> None:
    """Somma di un blocco (frame per canali) nelle statistiche native.

    v0.22.0 (revisione di Astra sulla 0.22.0, rilievo N03). I campioni non
    finiti si contano a parte e restano fuori da picco, clipping e DC, che
    lavorano sui soli campioni finiti; senza questo un NaN faceva valere NaN
    il DC del canale e il verdetto usciva «ok»."""
    finiti = np.isfinite(blocco)
    acc["non_finiti"] += np.count_nonzero(~finiti, axis=0)
    acc["validi"] += np.count_nonzero(finiti, axis=0)
    pulito = np.where(finiti, blocco, 0.0)
    a = np.abs(pulito)
    acc["picchi"] = np.maximum(acc["picchi"], a.max(axis=0))
    acc["clippati"] += np.count_nonzero(a >= soglia, axis=0)
    acc["somme"] += pulito.sum(axis=0, dtype=np.float64)
    acc["frame"] += int(blocco.shape[0])


def _nuovo_accumulo(canali: int) -> dict:
    return {"picchi": np.zeros(canali), "somme": np.zeros(canali),
            "clippati": np.zeros(canali, dtype=np.int64),
            "non_finiti": np.zeros(canali, dtype=np.int64),
            "validi": np.zeros(canali, dtype=np.int64), "frame": 0}


def _statistiche_da_accumulo(acc: dict, sr: int | None, soglia: float) -> dict:
    frame = acc["frame"]
    canali = int(acc["picchi"].size)
    validi = acc["validi"]
    dc = [float(s / v) if v else None for s, v in zip(acc["somme"], validi)]
    return {
        "channels": canali,
        "sr": sr,
        "frames": frame,
        "threshold": float(soglia),
        "peak": float(acc["picchi"].max()) if canali and int(validi.sum()) else None,
        "peak_per_channel": [float(p) if v else None for p, v in zip(acc["picchi"], validi)],
        "clipped_samples": int(acc["clippati"].sum()),
        "clipped_per_channel": [int(v) for v in acc["clippati"]],
        "total_samples": frame * canali,
        "dc_per_channel": dc,
        "non_finite_samples": int(acc["non_finiti"].sum()),
        "non_finite_per_channel": [int(v) for v in acc["non_finiti"]],
    }


def statistiche_native(
    path: str | Path | None = None,
    *,
    data: np.ndarray | None = None,
    sr: int | None = None,
    canali: int | None = None,
    soglia: float = config.CLIPPING_THRESHOLD,
) -> dict | None:
    """Picco, campioni oltre la soglia di clipping e DC offset di ogni canale,
    alla frequenza nativa del file.

    v0.22.0 (audit di giugno 2026, confermato dalla revisione di Astra). Fino
    alla 0.21.1 clipping e DC si misuravano sul downmix a 22050 Hz, dove un
    canale tosato accanto a uno pulito restava sotto la soglia e due DC
    opposti si annullavano. Con `data` (frame per canali, come lo legge
    soundfile nel bundle dei formati senza perdita) il calcolo è in memoria e
    restituisce None su un ingresso vuoto; senza, il file si decodifica con
    ffmpeg in float32, con canali e frequenza letti da ffprobe quando
    mancano, e un errore alza `LetturaNativaNonRiuscita` col motivo (avvio,
    uscita diversa da zero con la coda dell'errore di ffmpeg, frame
    incompleto in coda, nessun campione). Tutti e due i percorsi lavorano a
    blocchi di `NATIVO_BLOCCO_FRAME` frame; la memoria aggiuntiva delle
    statistiche è quella del blocco. La soglia applicata resta nel risultato.
    """
    if data is not None:
        arr = np.asarray(data)
        # v0.22.0 (passata di Argon sulla 0.22.0, rilievo A03). Solo vettori e
        # matrici frame per canali; un ingresso vuoto dà statistiche senza
        # campioni, che i controlli dichiarano «non valutabile» senza una
        # seconda lettura con ffmpeg.
        if arr.ndim not in (1, 2):
            raise ValueError(f"dati nativi con {arr.ndim} dimensioni, servono 1 o 2")
        if arr.ndim == 1:
            arr = arr[:, None]
        acc = _nuovo_accumulo(arr.shape[1])
        for a in range(0, arr.shape[0], NATIVO_BLOCCO_FRAME):
            _accumula_nativo(acc, arr[a:a + NATIVO_BLOCCO_FRAME], soglia)
        return _statistiche_da_accumulo(acc, sr, soglia)
    if path is None:
        return None
    if not check_binary("ffmpeg"):
        raise LetturaNativaNonRiuscita("ffmpeg non disponibile")
    if not canali or not sr:
        try:
            from .io_loader import load_metadata
            meta = load_metadata(path)
        except Exception as exc:  # noqa: BLE001
            raise LetturaNativaNonRiuscita(f"metadati non letti ({exc})") from None
        canali = canali or int(meta.get("channels") or 0)
        sr = sr or int(meta.get("sr") or 0) or None
    if not canali:
        raise LetturaNativaNonRiuscita("numero di canali non letto")
    import tempfile
    acc = _nuovo_accumulo(canali)
    passo = 4 * canali
    with tempfile.TemporaryFile() as errori:
        try:
            proc = subprocess.Popen(
                ["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:a:0",
                 "-f", "f32le", "-acodec", "pcm_f32le", "-"],
                stdout=subprocess.PIPE, stderr=errori,
            )
        except OSError as exc:
            raise LetturaNativaNonRiuscita(f"avvio di ffmpeg non riuscito ({exc})") from None
        resto = b""
        try:
            while True:
                pezzo = proc.stdout.read(NATIVO_BLOCCO_FRAME * passo)
                if not pezzo:
                    break
                pezzo = resto + pezzo
                utili = len(pezzo) - len(pezzo) % passo
                resto = pezzo[utili:]
                if utili:
                    blocco = np.frombuffer(pezzo[:utili], dtype="<f4").reshape(-1, canali)
                    _accumula_nativo(acc, blocco, soglia)
            proc.stdout.close()
            codice = proc.wait()
        except BaseException:
            proc.kill()
            proc.wait()
            raise
        if codice != 0:
            errori.seek(0)
            coda = errori.read()[-300:].decode("utf-8", errors="replace").strip()
            raise LetturaNativaNonRiuscita(
                f"ffmpeg uscito con codice {codice}" + (f" ({coda})" if coda else ""))
    if resto:
        raise LetturaNativaNonRiuscita(
            f"flusso troncato, {len(resto)} byte di un frame incompleto in coda")
    if not acc["frame"]:
        raise LetturaNativaNonRiuscita("nessun campione letto")
    return _statistiche_da_accumulo(acc, sr, soglia)


def _origine_nativa(nat: dict) -> str:
    sr = f" a {nat['sr']} Hz" if nat.get("sr") else ""
    canali = nat["channels"]
    return f"segnale nativo, {canali} {'canale' if canali == 1 else 'canali'}{sr}"


def _motivo_non_valutabile(nat: dict) -> str | None:
    if nat.get("non_finite_samples"):
        return f"{nat['non_finite_samples']} campioni non finiti nel file"
    if not nat.get("total_samples"):
        return "nessun campione"
    return None


def clipping_nativo(nat: dict) -> dict:
    """Blocco `clipping` dalle statistiche native (v0.22.0); conteggio e
    percentuale su tutti i campioni di tutti i canali, `per_channel` e
    `source` in aggiunta. La soglia è quella applicata nel conteggio
    (rilievo N06 di Astra sulla 0.22.0). Con campioni non finiti o senza
    campioni l'esito è «non valutabile», col motivo (rilievo N03)."""
    totale = int(nat["total_samples"])
    clippati = int(nat["clipped_samples"])
    pct = 100.0 * clippati / max(totale, 1)
    motivo = _motivo_non_valutabile(nat)
    out = {
        "samples": clippati,
        "total_samples": totale,
        "pct": round(pct, 6),
        "threshold": nat.get("threshold", config.CLIPPING_THRESHOLD),
        "verdict": (DIAGNOSI_NON_VALUTABILE if motivo
                    else DIAGNOSI_CLIPPING_KO if pct > 0.001 else DIAGNOSI_CLIPPING_OK),
        "per_channel": list(nat["clipped_per_channel"]),
        "source": _origine_nativa(nat),
    }
    if motivo:
        out["not_evaluable_reason"] = motivo
    return out


def dc_offset_nativo(nat: dict, threshold: float = config.DC_OFFSET_THRESHOLD) -> dict:
    """Blocco `dc_offset` dalle statistiche native (v0.22.0): `offset` è
    quello del canale con il DC più grande in valore assoluto, col segno, fra
    i canali con campioni validi; `per_channel` (None per un canale senza
    campioni validi) e `source` in aggiunta. Con campioni non finiti o senza
    campioni l'esito è «non valutabile» (rilievo N03 di Astra sulla 0.22.0)."""
    dcs = nat["dc_per_channel"]
    validi = [float(d) for d in dcs if d is not None]
    peggiore = max(validi, key=abs) if validi else None
    motivo = _motivo_non_valutabile(nat) or (None if validi else "nessun campione valido")
    if motivo:
        verdetto = DIAGNOSI_NON_VALUTABILE
    else:
        verdetto = DIAGNOSI_DC_KO if abs(peggiore) > threshold else DIAGNOSI_DC_OK
    out = {
        "offset": round(peggiore, 6) if peggiore is not None else None,
        "threshold": threshold,
        "verdict": verdetto,
        "per_channel": [round(float(d), 6) if d is not None else None for d in dcs],
        "source": _origine_nativa(nat),
    }
    if motivo:
        out["not_evaluable_reason"] = motivo
    return out


def technical_summary(path: str | Path, y: np.ndarray, *,
                      nativi: dict | None = None,
                      canali: int | None = None,
                      sr_nativo: int | None = None) -> dict:
    """Orchestrazione: chiama levels + lufs + clipping + DC e ritorna tutto insieme.

    v0.22.0. Clipping e DC offset dalle statistiche native (`nativi` dal
    bundle, altrimenti `statistiche_native` col flusso di ffmpeg), più il
    picco del file in `levels.sample_peak_native_dbfs`; se la lettura nativa
    non riesce restano sul segnale di analisi, e `source` lo dice.
    """
    levels = compute_levels(y)
    lufs = compute_lufs(path)
    motivo = ""
    if nativi is None:
        try:
            nativi = statistiche_native(path, canali=canali, sr=sr_nativo)
        except LetturaNativaNonRiuscita as exc:
            motivo = str(exc)
    if nativi is not None:
        clip = clipping_nativo(nativi)
        dc = dc_offset_nativo(nativi)
        if nativi.get("peak") is not None:
            levels["sample_peak_native_dbfs"] = round(
                20 * np.log10(nativi["peak"] + 1e-12), 2)
    else:
        # v0.22.0 (revisione di Astra sulla 0.22.0, rilievi N03 e N05; passata
        # di Argon, rilievi A03 e A04). Il ripiego sul downmix lo dice in
        # `source` e porta il motivo in `fallback_reason`, che PDF e payload
        # mostrano; senza campioni o con campioni non finiti l'esito è «non
        # valutabile», al posto di un verdetto pulito.
        origine = "downmix a 22050 Hz, lettura nativa non riuscita"
        arr = np.asarray(y)
        n_non_finiti = int(np.count_nonzero(~np.isfinite(arr))) if arr.size else 0
        finiti = arr[np.isfinite(arr)] if n_non_finiti else arr
        clip = dict(detect_clipping(finiti), source=origine)
        dc = dict(detect_dc_offset(finiti), source=origine)
        for blocco in (clip, dc):
            if motivo:
                blocco["fallback_reason"] = motivo
            if not arr.size:
                blocco["verdict"] = DIAGNOSI_NON_VALUTABILE
                blocco["not_evaluable_reason"] = "nessun campione"
            elif n_non_finiti:
                blocco["verdict"] = DIAGNOSI_NON_VALUTABILE
                blocco["not_evaluable_reason"] = f"{n_non_finiti} campioni non finiti nel downmix"
    return {
        "levels": levels,
        "lufs": lufs,
        "clipping": clip,
        "dc_offset": dc,
    }
