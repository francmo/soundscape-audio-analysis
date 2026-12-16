"""Thin wrapper sopra scikit-maad 1.4.3 per indici ecoacustici (v0.9.0 Step A).

Wrapper minimale che mappa i 5 indici canonici (ACI, NDSI, H, BI, ADI/AEI) alle
funzioni peer-reviewed di scikit-maad (Ulloa et al. 2021, SoftwareX, DOI
10.1016/j.softx.2021.100720). L'output API pubblica (dict ritornato da
`ecoacoustic_summary_maad`) e' identico a quello della versione legacy;
differisce solo l'engine numerico.

API v1.4.3 usata (ispezionata e verificata, NON assumere nomi):
- `maad.sound.spectrogram(x, fs, nperseg, noverlap, mode='psd')` → (Sxx, tn, fn, ext);
  dalla v0.22.0 ACI, BI, ADI e AEI ricevono la radice della PSD, cioè
  l'ampiezza che le funzioni vogliono, NDSI ed entropia spettrale la PSD
- `maad.features.acoustic_complexity_index(Sxx)` → (ACI_xx, ACI_per_bin, ACI_total)
- `maad.features.soundscape_index(Sxx_power, fn, flim_bioPh, flim_antroPh)` → (NDSI, rBA, AnthroPh, BioPh)
- `maad.features.temporal_entropy(s, compatibility='QUT')` → float
- `maad.features.spectral_entropy(Sxx, fn, display=False)` → (EAS, ECU, ECV, EPS, EPS_KURT, EPS_SKEW)
- `maad.features.bioacoustics_index(Sxx, fn, flim)` → float
- `maad.features.acoustic_diversity_index(Sxx, fn, fmax, bin_step, dB_threshold, index)` → float
- `maad.features.acoustic_eveness_index(Sxx, fn, fmax, bin_step, dB_threshold)` → float

Note metodologiche:
- ACI totale = terzo elemento della tupla (scalare, Pieretti 2011).
- NDSI = primo elemento della tupla (Kasten 2012).
- H = Ht * Hf dove Ht = `temporal_entropy` (con ripiego sull'inviluppo di
  Hilbert del legacy quando la libreria dà un valore non finito) e
  Hf = 1 - EAS (EAS è il primo elemento di `spectral_entropy`, "Entropy of
  Average Spectrum"; il complemento corrisponde all'H spettrale classico di
  Sueur 2008, vedi `compute_entropy_h`).
- `acoustic_entropy` come funzione unica NON ESISTE in maad 1.4.3: va composta.
- Default parametri (banda, finestra, soglia) allineati a quelli del legacy
  per massimizzare parity.
"""
from __future__ import annotations

import numpy as np

from . import config


def _compute_spectrogram(y: np.ndarray, sr: int, n_fft: int = 2048):
    """Spettrogramma PSD + array frequenze via maad.sound.spectrogram.

    Garantisce formato coerente (Sxx, fn) per tutte le funzioni maad.features
    che seguono. Modalita' 'psd' (power spectral density).
    """
    from maad.sound import spectrogram
    hop = n_fft // 2
    Sxx, tn, fn, _ = spectrogram(y, fs=sr, nperseg=n_fft, noverlap=hop, mode="psd")
    return Sxx, fn


def _spettrogramma_ampiezza(y: np.ndarray, sr: int, n_fft: int = 2048):
    """Spettrogramma in ampiezza, la radice della PSD, per ACI, BI, ADI e AEI.

    v0.22.0 (revisione di Astra sulla 0.21.0, rilievo R11). Le quattro
    funzioni di scikit-maad 1.4.3 vogliono l'ampiezza: BI, ADI e AEI la
    convertono in dB con `amplitude2dB` (20 log10), e gli esempi della
    libreria passano `mode='amplitude'`. Fino alla 0.21.1 il wrapper passava
    la PSD, quindi dB raddoppiati nel BI (rapporto 5,38 col legacy nella
    parità di aprile), soglia di -50 dB letta come -25 in ampiezza in ADI e
    AEI, e ACI su un'altra grandezza. I quattro indici sono invarianti per
    un fattore di scala, quindi la radice della PSD basta; la radice si fa
    in place, perché ogni funzione calcola il proprio spettrogramma.
    """
    Sxx, fn = _compute_spectrogram(y, sr, n_fft=n_fft)
    np.sqrt(Sxx, out=Sxx)
    return Sxx, fn


def _is_silent(Sxx: np.ndarray) -> bool:
    """True se lo spettrogramma non ha valori positivi (silenzio digitale).

    Guard contro divisioni per zero in maad.features.* (ACI, NDSI, BI).
    Le funzioni maad 1.4.3 non gestiscono internamente il caso `sum(Sxx)==0`
    e producono NaN / RuntimeWarning: restituire 0.0 sintatticamente corretto
    preserva l'API legacy (che ritorna 0 su silenzio digitale).

    v0.21.1 (passata di Argon sulla 0.21.0, rilievo R09). Silenzio vuol dire
    nessun valore positivo, come nella guardia di ADI e AEI della 0.21.0; la
    soglia 1e-12 sulla somma azzerava ACI, NDSI, H e BI verso -160 dBFS,
    dove ADI restava calcolato. Il massimo si legge con una riduzione, senza
    la matrice booleana grande quanto lo spettrogramma (revisione di Astra
    sulla 0.21.1, rilievo R09-b, circa 198 MB sul brano di 2 ore e 29); i NaN
    restano fuori dal massimo."""
    a = np.asarray(Sxx)
    if a.size == 0:
        return True
    return not bool(np.fmax.reduce(a, axis=None) > 0)


def _spettro_valido(Sxx: np.ndarray, fn=None) -> bool:
    """Vero se lo spettrogramma si può usare: due dimensioni, almeno un
    frame, tante righe quante frequenze, valori finiti e non negativi.

    v0.22.0 (revisione di Astra sulla 0.21.1, rilievo R09, e sulla 0.22.0,
    rilievo W0211-R09-a). Uno spettro con NaN, vuoto, incoerente con le
    frequenze o con potenze negative è un dato indisponibile, distinto dal
    silenzio digitale, che resta lo zero misurato; la guardia del silenzio
    leggeva il massimo senza i NaN e prendeva per silenzio anche una matrice
    vuota. Somma e minimo sono riduzioni, senza matrici temporanee."""
    a = np.asarray(Sxx)
    if a.ndim != 2 or a.size == 0:
        return False
    if fn is not None and a.shape[0] != len(fn):
        return False
    if not bool(np.isfinite(np.sum(a, dtype=np.float64))):
        return False
    return bool(a.min() >= 0)


def _finito_o_none(v, cifre: int):
    """Valore arrotondato se finito, None se la libreria dà NaN o infinito
    (v0.22.0, rilievo R09 di Astra sulla 0.21.1; fino alla 0.21.1 valeva 0,
    confuso con lo zero misurato)."""
    v = float(v)
    return round(v, cifre) if np.isfinite(v) else None


def compute_aci(y: np.ndarray, sr: int,
                j_seconds: float = 5.0,  # ignorato in maad 1.4.3 (non esposto)
                min_freq: float = 2000,
                max_freq: float = 8000,
                n_fft: int = 2048) -> float:
    """ACI (Pieretti, Farina, Morri 2011) via scikit-maad.

    Restringe lo spettrogramma alla banda biofonica prima del calcolo per
    coerenza col legacy (che applica la stessa maschera). Il parametro
    `j_seconds` del legacy non e' esposto in maad 1.4.3 (ACI si calcola
    sull'intera durata); il parametro e' accettato per compatibilita' di
    firma ma ignorato.
    """
    from maad.features import acoustic_complexity_index
    Sxx, fn = _spettrogramma_ampiezza(y, sr, n_fft=n_fft)
    # v0.22.0, uno spettro con valori non finiti è indisponibile per intero,
    # anche quando il guasto sta fuori dalla banda.
    if not _spettro_valido(Sxx, fn):
        return None
    band = (fn >= min_freq) & (fn <= max_freq)
    if not band.any():
        return 0.0
    Sxx_band = Sxx[band, :]
    if _is_silent(Sxx_band):
        return 0.0
    _, _, aci_total = acoustic_complexity_index(Sxx_band)
    return _finito_o_none(aci_total, 2)


def compute_ndsi(y: np.ndarray, sr: int,
                 antro_band: tuple[float, float] = config.ECO_ANTHROPOPHONY_BAND,
                 bio_band: tuple[float, float] = config.ECO_BIOPHONY_BAND,
                 n_fft: int = 2048) -> dict:
    """NDSI (Kasten et al. 2012) via scikit-maad.

    Dict identico al legacy. Nota: `soundscape_index` di maad ritorna
    (NDSI, rBA, AnthroPh, BioPh) in quest'ordine.
    """
    from maad.features import soundscape_index
    Sxx, fn = _compute_spectrogram(y, sr, n_fft=n_fft)
    if not _spettro_valido(Sxx, fn):
        return {
            "ndsi": None,
            "biophony_energy": None,
            "anthropophony_energy": None,
            "biophony_band_hz": list(bio_band),
            "anthropophony_band_hz": list(antro_band),
        }
    if _is_silent(Sxx):
        return {
            "ndsi": 0.0,
            "biophony_energy": 0.0,
            "anthropophony_energy": 0.0,
            "biophony_band_hz": list(bio_band),
            "anthropophony_band_hz": list(antro_band),
        }
    ndsi, _rBA, anthph, bioph = soundscape_index(
        Sxx, fn,
        flim_bioPh=tuple(bio_band),
        flim_antroPh=tuple(antro_band),
    )
    return {
        "ndsi": _finito_o_none(ndsi, 3),
        "biophony_energy": _finito_o_none(bioph, 3),
        "anthropophony_energy": _finito_o_none(anthph, 3),
        "biophony_band_hz": list(bio_band),
        "anthropophony_band_hz": list(antro_band),
    }


def compute_entropy_h(y: np.ndarray, sr: int, n_fft: int = 2048) -> dict:
    """H = Ht * Hf (Sueur et al. 2008) composto da temporal_entropy +
    (1 - EAS) di scikit-maad.

    **Nota di mapping critica** (v0.9.0 Step A):
    maad `spectral_entropy` segue Towsey 2017 e ritorna 6 grandezze fra cui
    EAS (Entropy of Average Spectrum). EAS di Towsey misura la **deviazione
    dell'entropia dalla distribuzione uniforme**: valore ALTO su spettro
    concentrato (sinusoide), BASSO su spettro uniforme (rumore bianco).

    H_spectral classico Sueur 2008 misura invece direttamente la
    **uniformita' della distribuzione spettrale**: ALTO su rumore, BASSO
    su sinusoide. Sono complementari: verificato algebricamente su
    sine/noise che `H_Sueur = 1 - EAS` (delta < 1e-3).

    Il wrapper applica la trasformazione `1 - EAS` per mantenere la
    convenzione Sueur usata dalla skill (e citata nel report PDF).

    `acoustic_entropy` come funzione unica non esiste in maad 1.4.3:
    H_total = Ht * Hf va composto manualmente.
    """
    from maad.features import temporal_entropy, spectral_entropy
    Sxx, fn = _compute_spectrogram(y, sr, n_fft=n_fft)
    if not _spettro_valido(Sxx, fn):
        return {"h_total": None, "h_temporal": None, "h_spectral": None}
    if _is_silent(Sxx):
        return {"h_total": 0.0, "h_temporal": 0.0, "h_spectral": 0.0}
    H_t = float(temporal_entropy(y, compatibility="QUT"))
    if not np.isfinite(H_t):
        # Fallback: maad 1.4.3 temporal_entropy puo' andare in NaN su audio
        # lungo (overflow precisione numerica nella somma envelope). Ripiego
        # sul calcolo manuale Sueur identico a quello legacy, preservando la
        # stessa scala [0, 1]. Osservato su Cusack SFDP Vol.1 (55 min),
        # Lockwood Danube (2h29), Lopez Untitled #104 (43 min), ecc.
        # v0.21.0, lo stesso inviluppo di Hilbert del legacy, sull'intero segnale.
        from .ecoacoustic import _entropia_temporale_hilbert
        H_t = _entropia_temporale_hilbert(y)
    se_tuple = spectral_entropy(Sxx, fn, display=False)
    # (EAS, ECU, ECV, EPS, EPS_KURT, EPS_SKEW). EAS convertito a Sueur: 1-EAS.
    eas = float(se_tuple[0]) if isinstance(se_tuple, tuple) else float(se_tuple)
    if not np.isfinite(eas):
        # v0.22.0 (rilievo R09 di Astra sulla 0.21.1). EAS non finito è un
        # dato indisponibile; fino alla 0.21.1 valeva 1, cioè H_f = 0.
        return {"h_total": None, "h_temporal": round(H_t, 4), "h_spectral": None}
    H_f = 1.0 - eas
    H = H_t * H_f
    return {
        "h_total": round(H, 4),
        "h_temporal": round(H_t, 4),
        "h_spectral": round(H_f, 4),
    }


def compute_bioacoustic_index(y: np.ndarray, sr: int,
                              lo: float = 2000, hi: float = 8000,
                              n_fft: int = 2048) -> float:
    """BI (Boelman et al. 2007) via scikit-maad, compatibilita' soundecology R.

    v0.22.0, sullo spettrogramma in ampiezza (`_spettrogramma_ampiezza`); la
    scala è `config.BI_UNITA_MAAD`."""
    from maad.features import bioacoustics_index
    Sxx, fn = _spettrogramma_ampiezza(y, sr, n_fft=n_fft)
    if not _spettro_valido(Sxx, fn):
        return None
    if _is_silent(Sxx):
        return 0.0
    bi = bioacoustics_index(Sxx, fn, flim=(lo, hi), R_compatible="soundecology")
    return _finito_o_none(bi, 2)


def compute_adi_aei(y: np.ndarray, sr: int,
                    max_freq: float = config.ADI_FREQ_MASSIMA_HZ,
                    db_threshold: float = config.ADI_SOGLIA_DB,
                    freq_step: float = config.ADI_PASSO_HZ,
                    n_fft: int = 2048) -> dict:
    """ADI/AEI (Villanueva-Rivera et al. 2011) via scikit-maad.

    `bin_step` parametro di maad corrisponde a `freq_step` del legacy.
    Default AEI in maad e' bin_step=500; lo forziamo a `freq_step` per
    coerenza col legacy.

    v0.22.0 (revisione di Astra sulla 0.21.0, rilievi N10 e R09, e sulla
    0.22.0, rilievo V021-R09-a). Parametri controllati e normalizzati come
    nel legacy (`parametri_adi`). maad 1.4.3 conta le bande con
    `floor((fmax - fmin) / bin_step)`, e riceve come `fmax` le bande intere
    più mezzo passo, così il conteggio è quello di `bands_count` anche con un
    passo frazionario (con 625,2 Hz il prodotto 15 · 625,2 diviso di nuovo
    per il passo dava 14,999999999999998 e una banda in meno). A 22050 Hz,
    con fmax 10000, i valori restano quelli di prima. Le bande di maad hanno
    gli estremi sul bin più vicino, compresi tutti e due (docstring di
    `ecoacoustic.compute_adi_aei`).
    """
    from maad.features import acoustic_diversity_index, acoustic_eveness_index
    from .ecoacoustic import adi_aei_senza_bande, parametri_adi
    db_threshold, freq_step, n_bands = parametri_adi(sr, max_freq, db_threshold,
                                                     freq_step, n_fft)
    if n_bands == 0:
        return adi_aei_senza_bande(db_threshold, freq_step)
    fmax_intere = (n_bands + 0.5) * freq_step
    # v0.22.0 (rilievo R11 di Astra sulla 0.21.0), spettrogramma in ampiezza.
    Sxx, fn = _spettrogramma_ampiezza(y, sr, n_fft=n_fft)
    if not _spettro_valido(Sxx, fn):
        return {
            "adi": None,
            "aei": None,
            "bands_count": n_bands,
            "freq_step_hz": freq_step,
            "db_threshold": db_threshold,
        }
    if _is_silent(Sxx):
        # v0.21.0 (rilievi A18 e R21). Sul silenzio maad dà il massimo di ADI
        # (ln 10) come faceva il legacy; nessuna banda è occupata, quindi 0.
        # Solo lo zero esatto, perché ADI e AEI usano una soglia relativa e
        # un segnale attenuato deve dare gli stessi valori (revisione di
        # Astra, rilievo R08).
        return {
            "adi": 0.0,
            "aei": 0.0,
            "bands_count": n_bands,
            "freq_step_hz": freq_step,
            "db_threshold": db_threshold,
        }
    adi = acoustic_diversity_index(
        Sxx, fn,
        fmax=fmax_intere,
        bin_step=freq_step,
        dB_threshold=db_threshold,
        index="shannon",
    )
    aei = acoustic_eveness_index(
        Sxx, fn,
        fmax=fmax_intere,
        bin_step=freq_step,
        dB_threshold=db_threshold,
    )
    # v0.22.0 (revisione di Astra sulla 0.21.1, rilievo R09). Un valore non
    # finito della libreria è un dato indisponibile, None; fino alla 0.21.1
    # valeva 0, e il radar lo leggeva come misura.
    return {
        "adi": _finito_o_none(adi, 4),
        "aei": _finito_o_none(aei, 4),
        "bands_count": n_bands,
        "freq_step_hz": freq_step,
        "db_threshold": db_threshold,
    }


def ecoacoustic_summary_maad(y: np.ndarray, sr: int, extended: bool = False) -> dict:
    """Dispatcher wrapper: produce il dict standard di indici ecoacustici
    sfruttando scikit-maad 1.4.3.

    Output API identico a `_ecoacoustic_summary_legacy` di `ecoacoustic.py`.

    v0.22.0 (revisione di Astra sulla 0.21.0, rilievo R07, e sulla 0.22.0,
    rilievi V021-R07 e W0211-R09-c). La guardia del dispatcher comune vale
    anche qui, che è un ingresso pubblico; un indice indisponibile per un
    ritorno non finito o uno spettro non valido della libreria lascia il
    motivo in `unavailable_reason`, coi nomi degli indici.
    """
    from .ecoacoustic import indici_indisponibili, motivo_indici_indisponibili
    motivo = motivo_indici_indisponibili(y)
    if motivo is not None:
        return indici_indisponibili(sr, extended, "maad", motivo)
    out = {
        "aci": compute_aci(y, sr),
        "ndsi": compute_ndsi(y, sr),
        "h_entropy": compute_entropy_h(y, sr),
        "bi": compute_bioacoustic_index(y, sr),
        # v0.21.0, la scala del BI di maad (modo soundecology) è un'altra,
        # dichiarata qui perché i lettori non le applichino le soglie in dB·kHz;
        # dalla 0.22.0 quella sull'ampiezza, con le sue soglie.
        "bi_unit": config.BI_UNITA_MAAD,
    }
    if extended:
        out["adi_aei"] = compute_adi_aei(y, sr)
    nomi = [("ACI", out["aci"]), ("NDSI", out["ndsi"]["ndsi"]),
            ("H", out["h_entropy"]["h_total"]), ("BI", out["bi"])]
    if extended:
        nomi += [("ADI", out["adi_aei"]["adi"]), ("AEI", out["adi_aei"]["aei"])]
    mancanti = [n for n, v in nomi if v is None]
    if mancanti:
        out["unavailable_reason"] = (
            "ritorno non finito o spettro non valido di scikit-maad per "
            + ", ".join(mancanti))
    return out
