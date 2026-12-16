"""Indici ecoacustici standard dell'ecoacustica.

Implementazione diretta delle formule per evitare la dipendenza scikit-maad
(manutenzione bassa) e per tenere il controllo sui parametri.

Indici implementati:
- ACI (Acoustic Complexity Index) - Pieretti, Farina, Morri 2011
- NDSI (Normalized Difference Soundscape Index) - Kasten, Gage, Fox, Joo 2012
- H (Acoustic Entropy) - Sueur, Aide, Pavoine 2008 (H temporale + H spettrale)
- BI (Bioacoustic Index) - Boelman, Asner, Hart, Martin 2007
- ADI (Acoustic Diversity Index) / AEI (Acoustic Evenness Index) - Villanueva-Rivera et al. 2011
"""
from typing import Any
import numpy as np

from . import config


def compute_aci(
    y: np.ndarray,
    sr: int,
    j_seconds: float = 5.0,
    min_freq: float = 2000,
    max_freq: float = 8000,
    n_fft: int = 2048,
) -> float:
    """Acoustic Complexity Index (Pieretti et al. 2011).

    Per ogni bin della banda e per ogni blocco di `j_seconds`, somma delle
    differenze assolute fra frame successivi divisa per la somma di tutti i
    frame del blocco; l'indice è la somma su bin e blocchi. Valori alti
    indicano complessità spettro-temporale (es. canti di uccelli), valori
    bassi rumore costante.

    v0.21.0 (rilievi A12 e R10 della prova pilota). Il denominatore comprende
    tutti i frame del blocco, come Pieretti 2011, `acoustic_complexity_index`
    di scikit-maad e `acoustic_complexity` di soundecology; fino alla 0.20.0
    escludeva l'ultimo, e su un bin muto in tutto il blocco tranne l'ultimo
    frame il rapporto esplodeva (silenzio digitale, dissolvenze). I blocchi
    durano `j_seconds`; l'ultimo blocco parziale conta da solo se dura almeno
    metà blocco, altrimenti si unisce al precedente (decisione dell'08/12/2026,
    al posto dei soli blocchi interi di soundecology, che su un file di 8 s
    lasciavano fuori gli ultimi 3 s). Così tutto l'audio entra nel calcolo e,
    coi blocchi di serie da 5 s (107 frame a 22050 Hz), nessun blocco resta
    di pochi frame, che pesavano quanto un blocco intero. Un blocco ha
    sempre almeno due frame (v0.21.1, passata di Argon, rilievo R13), quindi
    con blocchi brevi un frame di resto si unisce al blocco precedente. Un
    file più corto di un blocco fa un blocco unico. Ogni blocco
    vale al massimo due per bin, perché |a - b| <= a + b. Il rapporto si
    calcola sui soli bin con somma positiva, senza un epsilon nel
    denominatore, così il valore non dipende dal guadagno (revisione di
    Astra, rilievo R05).
    """
    import librosa
    hop = n_fft // 2
    S = np.abs(librosa.stft(y, n_fft=n_fft, hop_length=hop))
    freqs = librosa.fft_frequencies(sr=sr, n_fft=n_fft)
    band_mask = (freqs >= min_freq) & (freqs <= max_freq)
    if not band_mask.any():
        return 0.0
    Sb = S[band_mask, :]

    n_frames = Sb.shape[1]
    if n_frames < 2:
        return 0.0
    frames_per_j = max(int(j_seconds * sr / hop), 2)
    n_blocks = n_frames // frames_per_j
    resto = n_frames - n_blocks * frames_per_j
    if n_blocks == 0:
        bounds = [(0, n_frames)]
    else:
        bounds = [(k * frames_per_j, (k + 1) * frames_per_j) for k in range(n_blocks)]
        # v0.21.1 (passata di Argon sulla 0.21.0, rilievo R13). Un blocco ha
        # almeno due frame, altrimenti non ha differenze da sommare.
        if resto >= 2 and 2 * resto >= frames_per_j:
            bounds.append((n_blocks * frames_per_j, n_frames))
        elif resto:
            bounds[-1] = (bounds[-1][0], n_frames)
    aci_total = 0.0
    for start, end in bounds:
        block = Sb[:, start:end]
        D = np.sum(np.abs(np.diff(block, axis=1)), axis=1, dtype=np.float64)
        sums = np.sum(block, axis=1, dtype=np.float64)
        rapporto = np.divide(D, sums, out=np.zeros_like(D), where=sums > 0)
        aci_total += float(np.sum(rapporto))
    return round(aci_total, 2)


def bi_in_db_khz(eco: dict | None) -> bool:
    """Vero se il BI del blocco ecoacustico è un'area in dB·kHz, cioè del
    motore legacy dalla v0.21.0. Le altre scale (somma sui bin dei summary
    fino alla 0.20.0, scikit-maad sull'ampiezza dalla 0.22.0, scikit-maad
    della 0.21.x) hanno le loro soglie o nessuna, in `fattore_soglie_bi`."""
    return (eco or {}).get("bi_unit") == config.BI_UNITA_KHZ


def fattore_soglie_bi(eco: dict | None) -> float | None:
    """Fattore per cui si moltiplicano le soglie storiche del BI (50000 per il
    radar e 20000 per «BI elevato», tarate sulla somma dei bin a 22050 Hz con
    finestra 2048) secondo la scala dichiarata nel summary; None quando la
    scala non ha soglie.

    v0.22.0 (revisione di Astra sulla 0.21.1, rilievo R04-b). Legacy in
    dB·kHz, la larghezza del bin in kHz; maad sull'ampiezza, uno diviso la
    larghezza del bin in Hz; summary senza unità del legacy (fino alla
    0.20.0), uno. Il BI di maad della 0.21.x e di prima, con la PSD letta
    come ampiezza, non ha soglie, e il radar lo mette a metà raggio.
    """
    eco = eco or {}
    unita = eco.get("bi_unit")
    if unita == config.BI_UNITA_KHZ:
        return config.BI_FATTORE_BIN_KHZ
    if unita == config.BI_UNITA_MAAD:
        return 1.0 / config.BI_LARGHEZZA_BIN_HZ
    if unita is None and eco.get("backend_used") != "maad":
        return 1.0
    return None


# Sotto questo massimo di ampiezza dello spettrogramma la matrice si
# riscala sul suo massimo prima del quadrato (v0.22.0, passata di Argon sulla
# 0.22.0, rilievo A02): in singola precisione un'ampiezza sotto circa 1e-19
# dà un quadrato sotto il minimo normale e i bin deboli si azzerano. Sopra la
# soglia, cioè per ogni segnale ordinario, il calcolo resta quello di prima.
SPETTRO_RISCALA_SOTTO = 1e-12


def _spettro_riscalato(S: np.ndarray) -> tuple[np.ndarray, float]:
    """Spettro di ampiezza e fattore per cui è stato diviso (1 se intatto)."""
    massimo = float(S.max()) if S.size else 0.0
    if 0.0 < massimo < SPETTRO_RISCALA_SOTTO:
        return S / np.float32(massimo), massimo
    return S, 1.0


def compute_ndsi(
    y: np.ndarray,
    sr: int,
    antro_band: tuple[float, float] = config.ECO_ANTHROPOPHONY_BAND,
    bio_band: tuple[float, float] = config.ECO_BIOPHONY_BAND,
    n_fft: int = 2048,
) -> dict:
    """NDSI (Kasten et al. 2012).

    Rapporto: (Biophony - Anthropophony) / (Biophony + Anthropophony)
    Intervallo -1 (solo antropofonia) a +1 (solo biofonia).

    v0.22.0 (misura dell'08/12/2026 sui segnali attenuati). Il rapporto si
    calcola senza la costante 1e-12 al denominatore, che sotto i -140 dBFS
    portava l'NDSI verso 0; con le due energie nulle, silenzio digitale,
    vale 0. Sotto un'ampiezza di spettro di 1e-12 la matrice si riscala sul
    suo massimo prima del quadrato, così i bin deboli restano sopra il minimo
    della singola precisione (revisione di Astra sulla 0.22.0, rilievo N02, e
    passata di Argon, rilievo A02). Uguale al variare del guadagno fino a
    1e-40, finché i campioni esistono in singola precisione (un rumore a -20
    dBFS portato a -820 dBFS); a 1e-45 i campioni del rumore si annullano e
    l'NDSI vale 0 come sul silenzio (misura del 16/12/2026).
    """
    import librosa
    S, scala = _spettro_riscalato(np.abs(librosa.stft(y, n_fft=n_fft, hop_length=n_fft // 2)))
    psd = np.mean(S ** 2, axis=1)
    freqs = librosa.fft_frequencies(sr=sr, n_fft=n_fft)
    def band_energy(lo: float, hi: float) -> float:
        mask = (freqs >= lo) & (freqs < hi)
        return float(np.sum(psd[mask]))
    A = band_energy(*antro_band)
    B = band_energy(*bio_band)
    denom = A + B
    ndsi = (B - A) / denom if denom > 0 else 0.0
    # Le energie tornano alla scala del segnale, in doppia precisione.
    A, B = A * scala ** 2, B * scala ** 2
    return {
        "ndsi": round(ndsi, 3),
        "biophony_energy": round(B, 3),
        "anthropophony_energy": round(A, 3),
        "biophony_band_hz": list(bio_band),
        "anthropophony_band_hz": list(antro_band),
    }


def domain_gate(classifier: dict | None) -> dict:
    """Gate di dominio interpretativo per gli indici ecoacustici (v0.20.0,
    P2 addendum heritage, lezione 4).

    ACI, NDSI, BI e H, e con loro le famiglie Krause, nascono per
    registrazioni ambientali. Su materiale broadcast o comunque
    antropofonico puro (radio, musica, parlato trasmesso) restano
    calcolabili ma non interpretabili nel quadro per cui sono nati: nella
    campagna radio religiose 08/2026 NDSI e' risultato negativo su tutte
    le tradizioni, ovvio a posteriori perche' e' tutta antropofonia
    trasmessa, e nessuna avvertenza lo diceva. Il gate scatta quando PANNs
    vede Music o Speech dominante senza alcun supporto biofonico o
    geofonico nei top globali. Non altera i valori: annota, sul modello
    dell'interpretation_hint dell'hum e del caveat NDSI.

    Il gate dichiara il fuori-dominio e si ferma li': non prova a dire
    quale contesto culturale sia, perche' l'ontologia AudioSet non ha le
    categorie. L'unica classe devozionale non cristiana e' `Mantra`, che
    e' indu', e sul campo la recitazione coranica e' finita in `Mantra`
    132 volte su 265: le classi AudioSet possono dire parlato o cantato,
    mai la tradizione.
    """
    top = (classifier or {}).get("top_global") or []
    if not top:
        return {"out_of_domain": False,
                "reason": "classificatore assente, gate non valutabile"}
    name0 = top[0].get("name") or ""
    score0 = float(top[0].get("score", 0) or 0)
    if name0 not in config.DOMAIN_GATE_ANTHROPO_TOP \
            or score0 < config.DOMAIN_GATE_TOP_SCORE_MIN:
        return {"out_of_domain": False, "reason": ""}
    naturale = [t.get("name") for t in top
                if t.get("name") in config.NATURE_SUPPORT_LABELS
                and float(t.get("score", 0) or 0)
                >= config.DOMAIN_GATE_NATURE_SCORE_MIN]
    if naturale:
        return {"out_of_domain": False,
                "reason": "supporto naturale presente: "
                          + ", ".join(str(n) for n in naturale[:3])}
    return {
        "out_of_domain": True,
        "dominant_class": name0,
        "dominant_score": round(score0, 3),
        "reason": (
            f"PANNs indica materiale antropofonico di palinsesto dominante "
            f"({name0} {score0:.2f}) senza supporto biofonico o geofonico: "
            f"gli indici ecoacustici e le famiglie Krause restano calcolati "
            f"ma non sono interpretabili nel quadro ambientale per cui "
            f"nascono."
        ),
    }


def ndsi_water_caveat(ndsi_result: dict, classifier: dict | None) -> dict:
    """Caveat NDSI per ambienti idrici (v0.14, INT-5).

    L'NDSI band-based interpreta l'energia nella banda 2-8 kHz come biofonia.
    Ma se quella banda e' occupata dall'acqua (doccia, rubinetto, ruscello) e la
    biofonia animale e' debole, un NDSI alto e' un artefatto, non biofonia. Caso
    A: NDSI 0.711 su scroscio doccia. Quando NDSI >= NDSI_CAVEAT_MIN e il
    supporto PANNs dell'acqua supera quello della biofonia animale, aggiunge una
    chiave `caveat` al dict NDSI. Non altera il valore. Ritorna nuova copia.
    """
    out = dict(ndsi_result or {})
    ndsi = float(out.get("ndsi", 0) or 0)
    if ndsi < config.NDSI_CAVEAT_MIN or not classifier:
        return out
    by_label: dict[str, float] = {}
    for t in classifier.get("top_global", []) or []:
        name = t.get("name")
        if isinstance(name, str):
            by_label[name] = float(t.get("score", 0) or 0)
    # v0.22.0 (revisione di Astra sulla 0.22.0, rilievo V021-N04-a). Il
    # punteggio è il massimo fra le classi idriche, e il caveat porta la
    # classe vincente e il classificatore; il messaggio attribuiva sempre il
    # valore a Water, anche quando vinceva Stream e Water mancava.
    def _vincente(etichette):
        presenti = [(by_label.get(l, 0.0), l) for l in etichette if l in by_label]
        return max(presenti) if presenti else (0.0, None)

    water, water_label = _vincente(config.NDSI_WATER_LABELS)
    bio, bio_label = _vincente(config.NDSI_BIOPHONY_LABELS)
    if water >= config.NDSI_WATER_MIN and water > bio:
        modello = classifier.get("model_name") or classifier.get("backend") or "classificatore"
        out["caveat"] = {
            "type": "water_dominant_biophony_band",
            "water_score": round(water, 4),
            "water_label": water_label,
            "biophony_animal_score": round(bio, 4),
            "biophony_animal_label": bio_label,
            "classifier": modello,
            "message": (
                f"NDSI {ndsi:.3f} suggerisce biofonia, ma la banda 2-8 kHz è "
                f"dominata dall'acqua ({modello}, {water_label} {water:.3f} contro "
                f"biofonia animale {bio:.3f}), quindi il valore riflette energia "
                f"idrica. Interpretare con cautela."
            ),
        }
    return out


# Fette della somma dell'entropia temporale (v0.21.0). L'inviluppo si legge a
# pezzi di 2^22 campioni, così la somma in doppia precisione non crea copie
# grandi quanto il file.
ENTROPIA_FETTA = 1 << 22

# Lunghezza massima per la trasformata del segnale analitico alla lunghezza
# esatta (v0.21.1), circa 3 minuti e 10 secondi a 22050 Hz. Su una lunghezza
# prima di 2^22 campioni costa 0,6 s (misura dell'08/12/2026).
HILBERT_LUNGHEZZA_ESATTA = 1 << 22


def _segnale_analitico(y: np.ndarray) -> np.ndarray:
    """Segnale analitico dell'intero segnale, come `scipy.signal.hilbert` e
    `seewave::hilbert`.

    Fino a `HILBERT_LUNGHEZZA_ESATTA` campioni la trasformata usa la
    lunghezza esatta del segnale. Oltre usa la lunghezza veloce più vicina
    (`scipy.fft.next_fast_len`), con zeri in coda e il risultato troncato
    agli n campioni del segnale, perché su una lunghezza con un fattore primo
    grande la FFT esatta passa a un algoritmo lento (sul brano di 197,8
    milioni di campioni 63,9 s e 7,4 GB aggiunti, contro 4,0 s e 6,5 GB della
    lunghezza veloce, nella stessa misura col segnale caricato dall'MP3).
    Con gli zeri in coda l'entropia temporale si scosta dal calcolo alla
    lunghezza esatta al massimo di 8,1e-7 sui 19 file del pacchetto e del
    corso misurati, e di più sui segnali sintetici a lunghezza dispari con
    l'energia concentrata o ai bordi (3,5e-2 su un impulso isolato, 1,4e-3
    su una rampa di un secondo). v0.21.1 (passata di Argon sulla 0.21.0,
    rilievi R06 e R15). La 0.21.0 usava la lunghezza veloce a ogni durata.
    Si parte dalla FFT reale e si scrive lo spettro analitico senza copie
    intermedie; in singola precisione se l'ingresso è float32, come lo
    carica la pipeline.
    """
    from scipy import fft as sp_fft
    x = np.asarray(y)
    if x.dtype != np.float32:
        x = x.astype(np.float64, copy=False)
    n = int(x.size)
    lunghezza = n if n <= HILBERT_LUNGHEZZA_ESATTA else sp_fft.next_fast_len(n)
    reale = sp_fft.rfft(x, n=lunghezza)
    m = reale.size
    analitico = np.zeros(lunghezza, dtype=reale.dtype)
    analitico[0] = reale[0]
    fine = m - 1 if lunghezza % 2 == 0 else m
    np.multiply(reale[1:fine], 2, out=analitico[1:fine])
    if lunghezza % 2 == 0:
        analitico[m - 1] = reale[m - 1]
    del reale
    return sp_fft.ifft(analitico, overwrite_x=True)[:n]


def _entropia_temporale_hilbert(y: np.ndarray) -> float:
    """Entropia temporale normalizzata dell'inviluppo di Hilbert (Sueur et al.
    2008, inviluppo predefinito di seewave::H).

    L'inviluppo è il modulo del segnale analitico dell'intero segnale, letto
    a fette di 2^22 campioni. L'entropia si accumula con H = log2(S) - T/S,
    dove S è la somma dell'inviluppo e T la somma di e * log2(e).
    Normalizzata per log2(N); vale 0 sotto i due campioni (rilievo A17 della
    prova pilota) e sul silenzio. La prima stesura della 0.21.0 calcolava
    l'inviluppo a blocchi sovrapposti, che su un impulso isolato tagliava le
    code del segnale analitico (0,5439 contro 0,5695, revisione di Astra,
    rilievo R06).
    """
    n = int(y.size)
    if n < 2:
        return 0.0
    analitico = _segnale_analitico(y)
    somma = 0.0
    somma_elog = 0.0
    for a in range(0, n, ENTROPIA_FETTA):
        fetta = np.abs(analitico[a:a + ENTROPIA_FETTA]).astype(np.float64)
        somma += float(fetta.sum())
        pos = fetta[fetta > 0]
        somma_elog += float(np.sum(pos * np.log2(pos)))
    del analitico
    if somma <= 0:
        return 0.0
    return float((np.log2(somma) - somma_elog / somma) / np.log2(n))


def compute_entropy_h(y: np.ndarray, sr: int, n_fft: int = 2048) -> dict:
    """Acoustic Entropy (Sueur et al. 2008).

    H = Ht * Hf dove Ht è entropia temporale dell'inviluppo di Hilbert e Hf
    entropia spettrale della PSD media. Normalizzate a [0, 1]. H alto =
    "complessità" uniformemente distribuita.

    v0.21.0 (rilievi A15, R13 e A17 della prova pilota). L'inviluppo è quello
    di Hilbert dichiarato, sull'intero segnale; fino alla 0.20.0 era |y|, che
    segue le oscillazioni della portante (un seno stazionario dava 0,987 al
    posto di 1). Con un solo campione Ht vale 0, dove la 0.20.0 dava NaN.
    """
    import librosa

    # Entropia temporale (inviluppo di Hilbert normalizzato)
    H_t_norm = _entropia_temporale_hilbert(y)

    # Entropia spettrale (PSD media normalizzata). v0.21.1 (passata di Argon
    # sulla 0.21.0, rilievo R14). Si calcola sui soli bin con potenza
    # positiva e senza le costanti 1e-12, che spostavano Hf sui segnali
    # attenuati (verificato fino a guadagno 1e-7) e sul silenzio davano -0,0;
    # sulla PSD nulla vale 0.
    S = np.abs(librosa.stft(y, n_fft=n_fft, hop_length=n_fft // 2))
    psd = np.mean(S ** 2, axis=1, dtype=np.float64)
    psd_sum = float(np.sum(psd))
    if psd_sum > 0 and len(psd) > 1:
        p_f = psd[psd > 0] / psd_sum
        H_f_norm = float(-np.sum(p_f * np.log2(p_f)) / np.log2(len(psd)))
    else:
        H_f_norm = 0.0

    H = H_t_norm * H_f_norm + 0.0
    return {
        "h_total": round(H, 4),
        "h_temporal": round(H_t_norm, 4),
        "h_spectral": round(H_f_norm, 4),
    }


# Pavimento dei decibel del BI, relativo al massimo della banda (v0.22.0):
# 1e-12 in potenza, cioè 120 dB sotto il massimo.
BI_PAVIMENTO_RELATIVO = 1e-12


def compute_bioacoustic_index(
    y: np.ndarray, sr: int, lo: float = 2000, hi: float = 8000, n_fft: int = 2048
) -> float:
    """Bioacoustic Index (Boelman et al. 2007).

    Area sotto lo spettro medio in dB nella banda biofonica (2-8 kHz), sopra
    il minimo della banda stessa, in dB·kHz.

    v0.21.0 (rilievo R22 della prova pilota). La somma sui bin è pesata per
    la larghezza del bin in kHz, così l'area resta la stessa al variare
    della finestra; fino alla 0.20.0 era la somma semplice, che raddoppiava
    col raddoppio della finestra. Con la pipeline a 22050 Hz e finestra 2048
    il valore nuovo è il vecchio diviso 92,9 (bin di 10,77 Hz), con lo
    stesso ordinamento fra i file. Le implementazioni di riferimento
    divergono, soundecology divide la somma per la larghezza del bin e
    scikit-maad nella sua versione la moltiplica.

    v0.22.0 (misura dell'08/12/2026 sui segnali attenuati). Il pavimento dei
    decibel è relativo, `BI_PAVIMENTO_RELATIVO` sotto il massimo della banda
    (120 dB), al posto della costante assoluta 1e-12, che sotto i -140 dBFS
    schiacciava lo spettro e cambiava il BI col guadagno; così l'area resta
    la stessa al variare del guadagno, e un bin a potenza nulla sta al
    pavimento. Con lo spettro riscalato sotto un'ampiezza di 1e-12 (passata
    di Argon, rilievo A02) il BI resta uguale fino a un guadagno di 1e-40,
    finché i campioni esistono in singola precisione (un rumore a -20 dBFS
    portato a -820 dBFS, misura del 16/12/2026). Con la banda senza energia
    il BI vale 0.
    Sui segnali con bin nulli nella banda il valore cambia anche ai livelli
    ordinari, perché quei bin stavano a -120 dB assoluti e ora stanno 120 dB
    sotto il massimo della banda (revisione di Astra sulla 0.22.0, rilievo
    N01: tre impulsi in 4096 campioni, picco a -6 dBFS, 487,19 nella 0.21.1
    e 532,30 qui); sui 34 file dell'insieme fissato nessun valore cambia.
    """
    import librosa
    # v0.22.0 (passata di Argon sulla 0.22.0, rilievo A02), spettro riscalato
    # sotto un'ampiezza di 1e-12; il BI è una differenza di decibel, quindi
    # non cambia col fattore.
    S, _ = _spettro_riscalato(np.abs(librosa.stft(y, n_fft=n_fft, hop_length=n_fft // 2)))
    potenza = np.mean(S ** 2, axis=1)
    freqs = librosa.fft_frequencies(sr=sr, n_fft=n_fft)
    mask = (freqs >= lo) & (freqs <= hi)
    if not mask.any():
        return 0.0
    # v0.22.0 (revisione di Astra sulla 0.22.0, rilievo N02). La banda si
    # porta in doppia precisione prima del pavimento: in singola il pavimento
    # di un massimo vicino a 1e-37 scendeva sotto il minimo positivo e si
    # azzerava, e un bin nullo dava -inf e un BI NaN.
    potenza_banda = potenza[mask].astype(np.float64)
    massimo = float(potenza_banda.max())
    if not massimo > 0:
        return 0.0
    band = 10 * np.log10(np.maximum(potenza_banda, massimo * BI_PAVIMENTO_RELATIVO))
    bin_khz = float(freqs[1] - freqs[0]) / 1000.0
    bi = float(np.sum(band - band.min())) * bin_khz
    return round(bi, 2)


# Dominio dei parametri di ADI e AEI (v0.22.0, revisione di Astra sulla 0.22.0,
# rilievo N10). Soglia fra -200 e 0 dB sotto la cella più forte; passo almeno
# largo quanto un bin dello spettrogramma.
ADI_SOGLIA_MINIMA_DB = -200.0


def parametri_adi(sr: int, max_freq, db_threshold, freq_step,
                  n_fft: int = 2048) -> tuple[float, float, int]:
    """Soglia, passo e numero di bande intere di ADI e AEI fino a `max_freq`
    (al più Nyquist), normalizzati una volta e controllati.

    v0.22.0 (revisione di Astra sulla 0.21.0, rilievo N10, e sulla 0.22.0,
    rilievo N10). I parametri sono numeri reali, stringhe e booleani
    compresi fuori; la soglia è finita e sta fra `ADI_SOGLIA_MINIMA_DB` e
    0 dB; il passo è finito e almeno largo quanto un bin (sr / n_fft), così
    le bande restano poche quanto i bin e nessun calcolo esplode (con un
    passo di 1e-6 Hz le bande erano circa dieci miliardi); una frequenza
    massima NaN alza ValueError, una frequenza massima sotto il passo dà
    zero bande. I due motori usano i valori normalizzati restituiti qui.
    Fino alla 0.21.1 con soglia NaN ADI valeva 0 nel legacy e ln 10 in maad,
    e con passo 0 il legacy alzava ZeroDivisionError.
    """
    import math
    import numbers

    def reale(v, nome):
        if isinstance(v, bool) or not isinstance(v, numbers.Real):
            raise ValueError(f"{nome} di ADI e AEI non numerico: {v!r}")
        return float(v)

    soglia = reale(db_threshold, "soglia")
    passo = reale(freq_step, "passo")
    massima = reale(max_freq, "frequenza massima")
    if not math.isfinite(soglia) or not ADI_SOGLIA_MINIMA_DB <= soglia <= 0.0:
        raise ValueError(f"soglia di ADI e AEI fuori dominio: {db_threshold!r}, "
                         f"serve un valore fra {ADI_SOGLIA_MINIMA_DB:g} e 0 dB")
    larghezza_bin = sr / n_fft
    if not math.isfinite(passo) or passo < larghezza_bin:
        raise ValueError(f"passo di ADI e AEI non valido: {freq_step!r}, serve almeno "
                         f"la larghezza di un bin ({larghezza_bin:.2f} Hz)")
    # v0.22.0 (passata di Argon sulla 0.22.0, rilievo A16), anche -inf, che
    # finiva in int(-inf) con OverflowError; +inf vale Nyquist.
    if math.isnan(massima) or massima == -math.inf:
        raise ValueError(f"frequenza massima di ADI e AEI non valida: {max_freq!r}")
    max_f = min(massima, sr / 2)
    return soglia, passo, max(int(max_f // passo), 0)


def adi_aei_senza_bande(db_threshold: float, freq_step: float) -> dict:
    """ADI e AEI indisponibili, quando nessuna banda intera sta sotto la
    frequenza massima (v0.22.0; fino alla 0.21.1 il legacy dava 0 e maad
    alzava TypeError)."""
    return {
        "adi": None,
        "aei": None,
        "bands_count": 0,
        "freq_step_hz": freq_step,
        "db_threshold": db_threshold,
    }


def compute_adi_aei(
    y: np.ndarray,
    sr: int,
    max_freq: float = config.ADI_FREQ_MASSIMA_HZ,
    db_threshold: float = config.ADI_SOGLIA_DB,
    freq_step: float = config.ADI_PASSO_HZ,
    n_fft: int = 2048,
) -> dict:
    """ADI e AEI (Villanueva-Rivera et al. 2011).

    Divide lo spettro in bande intere da freq_step Hz fino a max_freq; per
    ogni banda calcola la frazione di celle tempo-frequenza dello
    spettrogramma sopra db_threshold rispetto alla cella più forte, poi
    applica alle frazioni l'entropia di Shannon (ADI) e l'indice di Gini
    (AEI).

    v0.21.0 (rilievi R20, A18, R21 e A19 della prova pilota). Le frazioni
    contano le celle tempo-frequenza, come Villanueva-Rivera 2011,
    soundecology (`acoustic_diversity`) e scikit-maad; fino alla 0.20.0
    contavano i bin dello spettro medio, che perde l'occupazione nel tempo e
    satura sulle sorgenti a banda larga. Sul silenzio digitale ADI vale 0,
    dove la 0.20.0 dava il massimo (ln 10), e AEI resta 0. Si usano le sole
    bande intere fino a max_freq, come soundecology e come `bands_count` del
    motore maad. La soglia si applica in lineare sulla magnitudine
    (20 log10), senza costruire lo spettrogramma in dB. v0.22.0, parametri
    controllati e normalizzati da `parametri_adi`; senza bande intere ADI e
    AEI valgono None. Le bande sono semiaperte, [k·passo, (k+1)·passo), e il
    bin sul confine conta nella banda superiore; scikit-maad (`index_bw`)
    porta invece i due estremi sul bin più vicino e li comprende tutti e due,
    quindi il bin più vicino a un confine conta in tutte e due le bande.
    """
    import librosa
    db_threshold, freq_step, n_bands = parametri_adi(sr, max_freq, db_threshold,
                                                     freq_step, n_fft)
    if n_bands == 0:
        return adi_aei_senza_bande(db_threshold, freq_step)
    S = np.abs(librosa.stft(y, n_fft=n_fft, hop_length=n_fft // 2))
    freqs = librosa.fft_frequencies(sr=sr, n_fft=n_fft)
    s_max = float(S.max()) if S.size else 0.0
    soglia = s_max * 10 ** (db_threshold / 20.0)
    proportions = []
    for k in range(n_bands):
        lo, hi = k * freq_step, (k + 1) * freq_step
        idx = np.nonzero((freqs >= lo) & (freqs < hi))[0]
        if s_max <= 0 or not idx.size:
            proportions.append(0.0)
            continue
        celle = S[idx[0]:idx[-1] + 1, :]
        proportions.append(np.count_nonzero(celle > soglia) / celle.size)

    p = np.array(proportions)
    p_sum = p.sum() + 1e-12
    p_norm = p / p_sum
    # ADI = Shannon entropy
    p_nz = p_norm[p_norm > 0]
    adi = float(-np.sum(p_nz * np.log(p_nz))) if p_nz.size else 0.0
    # AEI = Gini coefficient
    sorted_p = np.sort(p_norm)
    n = len(sorted_p)
    cum = np.cumsum(sorted_p)
    if n > 0 and cum[-1] > 0:
        aei = float((n + 1 - 2 * np.sum(cum) / cum[-1]) / n)
    else:
        aei = 0.0

    return {
        "adi": round(adi, 4),
        "aei": round(aei, 4),
        "bands_count": len(proportions),
        "freq_step_hz": freq_step,
        "db_threshold": db_threshold,
    }


def _ecoacoustic_summary_legacy(y: np.ndarray, sr: int, extended: bool = False) -> dict:
    """Implementazione custom storica (indici ricalcolati a mano dalle formule
    originali Pieretti/Kasten/Sueur/Boelman/Villanueva-Rivera). Restituisce
    dict con chiavi {aci, ndsi, h_entropy, bi, adi_aei?}."""
    out = {
        "aci": compute_aci(y, sr),
        "ndsi": compute_ndsi(y, sr),
        "h_entropy": compute_entropy_h(y, sr),
        "bi": compute_bioacoustic_index(y, sr),
        "bi_unit": config.BI_UNITA_KHZ,
    }
    if extended:
        out["adi_aei"] = compute_adi_aei(y, sr)
    return out


def motivo_indici_indisponibili(y: np.ndarray) -> str | None:
    """Perché gli indici ecoacustici non si calcolano su `y`, None se si
    calcolano.

    v0.22.0 (revisione di Astra sulla 0.21.0, rilievo R07, e sulla 0.21.1,
    rilievo R09). Sotto due finestre di analisi (`config.ECO_CAMPIONI_MINIMI`)
    il motore maad cadeva con IndexError o ValueError e il legacy dava valori
    senza senso; con campioni non finiti il legacy alzava l'errore di librosa
    e maad prendeva lo spettro per silenzio. La finitezza si legge con una
    somma in doppia precisione, senza la matrice booleana grande quanto il
    segnale.
    """
    n = int(np.size(y))
    if n < config.ECO_CAMPIONI_MINIMI:
        return (f"segnale di {n} campioni, sotto le due finestre di analisi "
                f"({config.ECO_CAMPIONI_MINIMI} campioni)")
    somma = float(np.add.reduce(np.ravel(y), dtype=np.float64))
    if not np.isfinite(somma):
        return "campioni non finiti nel segnale"
    return None


def indici_indisponibili(sr: int, extended: bool, motore: str, motivo: str) -> dict:
    """Dict standard degli indici con tutti i valori a None e il motivo.

    v0.22.0. Il dato indisponibile è None, distinto dallo zero misurato, che
    resta per il silenzio digitale; i lettori scrivono «n.d.»."""
    out = {
        "aci": None,
        "ndsi": {
            "ndsi": None,
            "biophony_energy": None,
            "anthropophony_energy": None,
            "biophony_band_hz": list(config.ECO_BIOPHONY_BAND),
            "anthropophony_band_hz": list(config.ECO_ANTHROPOPHONY_BAND),
        },
        "h_entropy": {"h_total": None, "h_temporal": None, "h_spectral": None},
        "bi": None,
        "bi_unit": config.BI_UNITA_MAAD if motore == "maad" else config.BI_UNITA_KHZ,
        "unavailable_reason": motivo,
    }
    if extended:
        max_f = min(config.ADI_FREQ_MASSIMA_HZ, sr / 2)
        out["adi_aei"] = {
            "adi": None,
            "aei": None,
            "bands_count": int(max_f // config.ADI_PASSO_HZ),
            "freq_step_hz": config.ADI_PASSO_HZ,
            "db_threshold": config.ADI_SOGLIA_DB,
        }
    return out


def ecoacoustic_summary(y: np.ndarray, sr: int, extended: bool = False,
                        backend: str | None = None) -> dict:
    """Orchestrazione: calcola tutti gli indici principali.

    Se `extended=True` include ADI/AEI (più costosi).

    Il parametro `backend` (v0.9.0 Step A) seleziona l'implementazione:
    - None (default): usa `config.ECO_BACKEND` ("legacy" fino a v0.9.x).
    - "legacy": implementazione custom storica.
    - "maad": thin wrapper su scikit-maad (Ulloa et al. 2021).

    L'API pubblica (chiavi del dict risultato) e' identica fra i backend. Il
    flag `--ecoacoustic-backend` del CLI permette di selezionare runtime.
    Il flip del default a "maad" avverra' in v0.10.0 se il parity test passa.
    """
    chosen = backend or config.ECO_BACKEND
    motore = "maad" if chosen == "maad" else "legacy"
    # v0.22.0 (revisione di Astra sulla 0.21.0, rilievo R07). Segnale troppo
    # corto o con campioni non finiti, indici a None nei due motori.
    motivo = motivo_indici_indisponibili(y)
    if motivo is not None:
        res = indici_indisponibili(sr, extended, motore, motivo)
    elif chosen == "maad":
        from .ecoacoustic_maad import ecoacoustic_summary_maad
        res = ecoacoustic_summary_maad(y, sr, extended=extended)
    else:
        res = _ecoacoustic_summary_legacy(y, sr, extended=extended)
    # v0.21.1 (passata di Argon sulla 0.21.0, rilievo R02). Il motore si
    # dichiara nel summary anche fuori dalla CLI, così tabulate separa le
    # serie dei due motori.
    res["backend_used"] = "maad" if chosen == "maad" else "legacy"
    return res
