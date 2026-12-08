"""Analisi spettrale: STFT, bande Schafer, feature timbriche, onset density.

Porting da ~/audio-analyzer/analyze.py refactor in funzioni piccole.
"""
import math
from typing import Any
import numpy as np

from . import config
from .locale_it import categoria_hifi, categoria_densita


def compute_stft_mean(y: np.ndarray, sr: int, n_fft: int = config.N_FFT_ANALYSIS, hop: int = config.HOP_LENGTH):
    """Magnitudine STFT, spettro medio e frequenze.

    Lo spettro medio è la radice della potenza media nel tempo per bin, così
    il suo quadrato è l'energia media e `compute_bands` somma energie vere.
    v0.21.0 (rilievi A5 e R19 della prova pilota). Fino alla 0.20.0 era la
    media delle magnitudini, e il suo quadrato sottopesava gli eventi
    intermittenti rispetto ai suoni continui (un tono presente un quarto del
    tempo contava un quarto della sua energia). La stessa definizione serve
    bande, picchi e grafico dello spettro medio. La somma dei quadrati si
    accumula a blocchi di frame, senza una seconda matrice grande quanto S
    (revisione di Astra, rilievo N06, 1,6 GB sul brano di 2 ore e 29).
    """
    import librosa
    S = np.abs(librosa.stft(y, n_fft=n_fft, hop_length=hop))
    potenza = np.zeros(S.shape[0], dtype=np.float64)
    for a in range(0, S.shape[1], 4096):
        blocco = S[:, a:a + 4096].astype(np.float64)
        potenza += np.einsum("ij,ij->i", blocco, blocco)
    spectrum = np.sqrt(potenza / max(S.shape[1], 1)).astype(S.dtype)
    freqs = librosa.fft_frequencies(sr=sr, n_fft=n_fft)
    return S, spectrum, freqs


def compute_spectrum_mean(y: np.ndarray, sr: int, n_fft: int = config.N_FFT_ANALYSIS,
                           hop: int = config.HOP_LENGTH):
    """v0.19.1 (B4 addendum performance): come compute_stft_mean ma senza
    ritornare la matrice S completa (600+ MB su file da 60 min), per i punti
    dove serve solo lo spettro medio (grafici dello stadio 10)."""
    _S, spectrum, freqs = compute_stft_mean(y, sr, n_fft=n_fft, hop=hop)
    del _S
    return spectrum, freqs


def compute_bands(spectrum: np.ndarray, freqs: np.ndarray, sr: int) -> dict:
    """Distribuzione energia nelle 7 bande Schafer.

    Bande chiuse a sinistra e aperte a destra; la banda che arriva a Nyquist
    comprende anche il bin a sr/2 (v0.21.0, rilievo A6 della prova pilota,
    perché a 22050 Hz il bin a 11025 Hz restava fuori da ogni banda), riconosciuto
    come ultimo bin dello spettro (revisione di Astra, rilievo R02, a 13600 Hz
    librosa lo calcola come 6800,000000000001). Lo spettro è monolaterale,
    quindi un bin interno porta anche l'energia della frequenza negativa e
    il bin di DC e quello di Nyquist pesano la metà (rilievo R01).
    """
    bands = {}
    energia = np.asarray(spectrum, dtype=np.float64) ** 2
    nyquist = sr / 2
    ultimo_nyquist = freqs.size >= 2 and bool(np.isclose(freqs[-1], nyquist))
    pesi = np.ones_like(energia)
    if freqs.size and freqs[0] == 0:
        pesi[0] = 0.5
    if ultimo_nyquist:
        pesi[-1] = 0.5
    energia = energia * pesi
    total_e = float(np.sum(energia)) + 1e-12
    for name, lo, hi in config.SCHAFER_BANDS:
        hi_cap = min(hi, nyquist)
        mask = (freqs >= lo) & (freqs < hi_cap)
        if ultimo_nyquist and hi >= nyquist and lo < nyquist:
            mask[-1] = True
        e = float(np.sum(energia[mask]))
        bands[name] = {
            "range_hz": [lo, round(hi_cap, 1)],
            "energy_pct": round(100 * e / total_e, 2),
            "energy_db": round(10 * np.log10(max(e / total_e, 1e-12)), 2),
        }
    return bands


def banda_dominante(bands: dict) -> str | None:
    """Banda Schafer con la quota di energia più alta, oppure None quando
    nessuna banda ha energia (silenzio, oppure energia tutta fuori dalle sette
    bande, come un tono sopra i 20 kHz in un file a 48 kHz).

    v0.21.1 (passata di Argon sulla 0.21.0, rilievo R03). Una sola regola per
    multicanale, narrativa e tabella di corpus. Il multicanale guardava se il
    canale aveva campioni diversi da zero, e su un canale con l'energia fuori
    dalle bande restituiva Sub-bass per parità. La scelta avviene fra le sole
    quote pubblicate (arrotondate a due decimali) numeriche, finite e
    positive, così None, NaN e infiniti restano fuori qualunque sia l'ordine
    delle bande (revisione di Astra sulla 0.21.1, rilievo R03); a parità vale
    la prima banda.
    """
    validi = []
    for nome, voce in (bands or {}).items():
        quota = (voce or {}).get("energy_pct")
        if (isinstance(quota, (int, float)) and not isinstance(quota, bool)
                and math.isfinite(quota) and quota > 0):
            validi.append((nome, float(quota)))
    if not validi:
        return None
    return max(validi, key=lambda kv: kv[1])[0]


def _spectral_flux(y: np.ndarray, S: np.ndarray | None = None) -> float:
    """Spectral flux rettificato (half-wave), media sui frame STFT.

    Norma L2 delle differenze positive di magnitudine fra frame STFT
    consecutivi (default librosa n_fft=2048, hop=512). Misura quanto lo
    spettro cambia istante per istante: instabilita', attrito, onset.
    Ritorna 0.0 se il segnale ha meno di due frame.

    v0.19.2: accetta la magnitudine `S` precomputata (stessi parametri
    default librosa) per evitare una STFT ridondante.
    """
    import librosa
    if S is None:
        S = np.abs(librosa.stft(y))
    if S.shape[1] < 2:
        return 0.0
    diff = np.diff(S, axis=1)
    diff[diff < 0] = 0.0
    flux_frames = np.sqrt(np.sum(diff ** 2, axis=0))
    return float(np.mean(flux_frames))


def compute_timbre(y: np.ndarray, sr: int) -> dict:
    """Centroide, spread, rolloff, flatness, flux, ZCR.

    spread = ampiezza di banda attorno al centroide (secondo momento,
    librosa.feature.spectral_bandwidth). flux = flusso spettrale
    rettificato (vedi _spectral_flux). Tutte le feature usano i default
    librosa (n_fft=2048, hop=512) per coerenza reciproca.

    v0.19.2 (A4c addendum performance): la magnitudine STFT viene calcolata
    UNA volta e passata alle feature librosa via `S=`. Prima ogni feature
    rifaceva la propria STFT identica (5 per chiamata; nella segmentazione
    strutturale erano ~1900 mini-STFT su un file da 64 minuti). A parità
    esatta di output: per definizione librosa `feature(y=y)` equivale a
    `feature(S=np.abs(stft(y)))` con i default n_fft=2048, hop=512.
    """
    import librosa
    S = np.abs(librosa.stft(y))  # default n_fft=2048, hop=512
    cent = float(np.mean(librosa.feature.spectral_centroid(S=S, sr=sr)))
    spread = float(np.mean(librosa.feature.spectral_bandwidth(S=S, sr=sr)))
    rolloff = float(np.mean(librosa.feature.spectral_rolloff(S=S, sr=sr, roll_percent=0.85)))
    flatness = float(np.mean(librosa.feature.spectral_flatness(S=S)))
    zcr = float(np.mean(librosa.feature.zero_crossing_rate(y)))
    flux = _spectral_flux(y, S=S)
    return {
        "spectral_centroid_hz": round(cent, 1),
        "spectral_spread_hz": round(spread, 1),
        "spectral_rolloff_hz": round(rolloff, 1),
        "spectral_flatness": round(flatness, 4),
        "spectral_flux": round(flux, 4),
        "zero_crossing_rate": round(zcr, 4),
    }


def top_peaks(spectrum: np.ndarray, freqs: np.ndarray, k: int = 5, dedup_hz: float = 50.0) -> list[dict]:
    """Trova le k frequenze con magnitudine più alta, con dedup entro dedup_hz.

    v0.21.0 (rilievo A8 della prova pilota). Scorre tutti i bin in ordine di
    magnitudine; la 0.20.0 guardava solo i 50 più forti, e con un picco
    largo più di 50 bin la deduplicazione lasciava un solo picco su k.
    """
    valori = np.asarray(spectrum, dtype=np.float64)
    finiti = np.isfinite(valori)
    if finiti.all():
        smooth = np.convolve(valori, np.ones(5) / 5, mode="same")
    else:
        # v0.21.1 (revisione di Astra sulla 0.21.1, rilievo R08). La media
        # mobile si fa sui soli bin finiti della finestra, così un NaN
        # accanto a un picco non lo cancella; uno spettro tutto finito resta
        # identico a prima.
        somma = np.convolve(np.where(finiti, valori, 0.0), np.ones(5), mode="same")
        conta = np.convolve(finiti.astype(np.float64), np.ones(5), mode="same")
        smooth = np.divide(somma, conta, out=np.full_like(somma, np.nan), where=conta > 0)
    idx_sorted = np.argsort(smooth)[::-1]
    seen: list[float] = []
    out: list[dict] = []
    for i in idx_sorted:
        if not np.isfinite(smooth[i]):
            # v0.21.1 (passata di Argon sulla 0.21.0, rilievo R08). NaN va in
            # testa all'ordinamento decrescente; si salta, così non chiude la
            # lista prima dei picchi veri.
            continue
        if not smooth[i] > 0:
            # v0.21.0 (revisione di Astra, rilievo R03). Sul silenzio, o
            # finiti i bin con energia, nessun picco di magnitudine zero.
            break
        f = float(freqs[i])
        if any(abs(f - s) < dedup_hz for s in seen):
            continue
        seen.append(f)
        out.append({
            "freq_hz": round(f, 1),
            "magnitude": float(smooth[i]),
            "magnitude_db": round(20 * np.log10(smooth[i] + 1e-12), 2),
        })
        if len(out) >= k:
            break
    return out


def onset_analysis(y: np.ndarray, sr: int, duration_s: float) -> dict:
    """Rileva onset e ritorna conteggi, densità, **lista di timestamp**
    (v0.12.6, P4 caso A).

    La lista `events_times_s` permette alla narrative di citare onset puntuali
    rilevanti senza dover ricalcolare l'onset detection. Capata a 200 elementi
    per evitare payload enormi su file molto densi (dawn chorus, mercato).
    """
    import librosa
    onset_env = librosa.onset.onset_strength(y=y, sr=sr)
    onsets = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr, units="time")
    count = int(len(onsets))
    density = count / max(duration_s, 1e-6)
    times = [round(float(t), 2) for t in onsets[:200]]
    return {
        "events_count": count,
        "events_per_sec": round(density, 3),
        "density_label": categoria_densita(density),
        "events_times_s": times,
    }


def hifi_lofi_score(dynamic_range_db: float, flatness: float) -> dict:
    label, score = categoria_hifi(dynamic_range_db, flatness)
    return {"label": label, "score_5": score}


def compute_bands_schafer_alert(bands: dict,
                                  threshold_pct: float = None) -> dict | None:
    """v0.13.0 (Intervento B dossier P&T): rileva concentrazione spettrale
    anomala nelle basse e ritorna un warning interpretativo.

    Quando la somma delle bande Sub-bass + Bass supera la soglia (default
    60%), e' plausibile artefatto di handling/microfono mobile/vibrazione
    del piano d'appoggio, oppure DC offset basso non corretto. La skill
    riporta il warning ma non modifica i numeri sottostanti: l'interpretazione
    finale resta del lettore (puo' essere artefatto, oppure contenuto basso
    significativo come tuono lontano o motore).

    Driver caso scuola: B iPhone 8 tenuto in mano e poi appoggiato,
    Sub-bass 41.48% + Bass 40.66% = 82.14%, su soundscape urbano dominato da
    voci dove il contenuto basso non e' percettivamente significativo.

    Ritorna None fino alla soglia compresa. Soglia configurabile via
    config.BANDS_SCHAFER_ALERT_LOW_SUM_PCT. v0.21.0 (rilievo A9 della prova
    pilota). L'allarme scatta oltre la soglia, come dice questo docstring;
    la 0.20.0 lo accendeva già alla soglia esatta.
    """
    if threshold_pct is None:
        threshold_pct = config.BANDS_SCHAFER_ALERT_LOW_SUM_PCT
    sub_bass = ((bands.get("Sub-bass") or {}).get("energy_pct") or 0.0)
    bass = ((bands.get("Bass") or {}).get("energy_pct") or 0.0)
    low_sum = float(sub_bass) + float(bass)
    # v0.21.1 (passata di Argon sulla 0.21.0, rilievo R07, e revisione di
    # Astra sulla 0.21.1, rilievo R07). Una quota o una soglia non finita
    # lasciano l'allarme spento; `<=` lo accendeva con NaN, e una quota
    # infinita lo accendeva con «inf%».
    if not (math.isfinite(low_sum) and math.isfinite(float(threshold_pct))):
        return None
    if not low_sum > threshold_pct:
        return None
    return {
        "level": "warning",
        "low_sum_pct": round(low_sum, 2),
        "threshold_pct": threshold_pct,
        "message": (
            f"Distribuzione spettrale dominata dal sub-bass+bass ({low_sum:.1f}%): "
            "plausibile artefatto di handling/microfono mobile/vibrazione del "
            "piano d'appoggio, oppure DC offset basso non corretto. Verificare "
            "in cuffia se il contenuto basso e' percettivamente significativo, "
            "altrimenti applicare high-pass a 80-120 Hz in post."
        ),
    }


def spectral_summary(y: np.ndarray, sr: int, duration_s: float,
                     spectrum: np.ndarray | None = None,
                     freqs: np.ndarray | None = None) -> dict:
    """Orchestrazione: ritorna bande + timbre + peaks + onset + bands_schafer_alert
    (v0.13.0). La valutazione hifi_lofi la aggiunge il chiamante
    (`cli._analyze_single`), perché usa la dinamica dei livelli (rilievo R26
    della prova pilota).

    v0.19.2 (A4c addendum performance): accetta `spectrum`/`freqs` già
    calcolati (dal chiamante che li riusa anche per i grafici), evitando
    una seconda STFT n_fft=4096 identica sull'intero file.
    """
    if spectrum is None or freqs is None:
        S, spectrum, freqs = compute_stft_mean(y, sr)
        del S
    bands = compute_bands(spectrum, freqs, sr)
    timbre = compute_timbre(y, sr)
    peaks = top_peaks(spectrum, freqs)
    onset = onset_analysis(y, sr, duration_s)
    alert = compute_bands_schafer_alert(bands)
    return {
        "bands_schafer": bands,
        "bands_schafer_alert": alert,
        "timbre": timbre,
        "top_peaks_hz": peaks,
        "onsets": onset,
    }
