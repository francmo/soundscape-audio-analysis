import numpy as np
import pytest
from tests.conftest import FIXTURES_DIR, ensure_fixtures
from scripts.io_loader import load_audio_mono
from scripts.ecoacoustic import ecoacoustic_summary, compute_aci, compute_ndsi, compute_entropy_h, ndsi_water_caveat


@pytest.fixture(scope="module", autouse=True)
def _fixtures():
    ensure_fixtures()


def test_summary_pink():
    y, sr = load_audio_mono(FIXTURES_DIR / "pink_noise.wav")
    out = ecoacoustic_summary(y, sr)
    assert "aci" in out
    assert "ndsi" in out
    assert "h_entropy" in out
    assert "bi" in out
    assert -1 <= out["ndsi"]["ndsi"] <= 1
    assert 0 <= out["h_entropy"]["h_total"] <= 1


def test_aci_sine_vs_transient():
    """Transient dense deve avere ACI più alto di un seno puro.

    v0.21.0 (rilievo A25 della prova pilota). La fixture sine_50hz ha il seno
    fuori dalla banda dell'ACI e rumore rosa, quindi la prova confrontava due
    rumori. Il seno è ora sintetico a 4 kHz e l'ACI si misura nella banda
    3,9-4,1 kHz attorno al tono. Su tutta la banda 2-8 kHz, come proponeva il
    revisore, il seno vale più dei transienti (543 contro 463), perché l'ACI
    si normalizza bin per bin e i bin lontani dal tono, sul fondo numerico,
    contano come rumore.
    """
    y2, sr = load_audio_mono(FIXTURES_DIR / "transient_dense.wav")
    t = np.arange(2 * sr) / sr
    y1 = (0.5 * np.sin(2 * np.pi * 4000 * t)).astype(np.float32)
    aci_sine = compute_aci(y1, sr, min_freq=3900, max_freq=4100)
    aci_trans = compute_aci(y2, sr, min_freq=3900, max_freq=4100)
    assert aci_trans > aci_sine


def test_h_bounds():
    y, sr = load_audio_mono(FIXTURES_DIR / "pink_noise.wav")
    h = compute_entropy_h(y, sr)
    for k in ("h_total", "h_spectral", "h_temporal"):
        assert 0 <= h[k] <= 1


# --- v0.14 INT-5: caveat NDSI su ambienti idrici ---

def test_ndsi_caveat_fires_on_water_dominant_band():
    """Caso A: NDSI alto ma banda 2-8 kHz dominata dall'acqua."""
    nd = {"ndsi": 0.711, "biophony_energy": 16.7, "anthropophony_energy": 2.8}
    classifier = {"top_global": [{"name": "Water", "score": 0.1613},
                                 {"name": "Animal", "score": 0.045}]}
    out = ndsi_water_caveat(nd, classifier)
    assert "caveat" in out
    assert out["caveat"]["type"] == "water_dominant_biophony_band"
    assert out["ndsi"] == 0.711  # valore non alterato


def test_ndsi_caveat_absent_on_real_biophony():
    """Guardia, con biofonia animale reale (Bird) più forte dell'acqua, niente
    caveat. v0.21.0 (rilievo R32 della prova pilota). Water a 0,02 stava già
    sotto la soglia dell'acqua (0,10) e la prova non esercitava il confronto
    fra acqua e biofonia; a 0,20 la soglia è superata e decide il confronto."""
    nd = {"ndsi": 0.6}
    classifier = {"top_global": [{"name": "Bird", "score": 0.34},
                                 {"name": "Water", "score": 0.20}]}
    out = ndsi_water_caveat(nd, classifier)
    assert "caveat" not in out


def test_ndsi_caveat_absent_on_low_ndsi():
    """Su NDSI basso (non biofonico) il caveat non si applica."""
    nd = {"ndsi": 0.1}
    classifier = {"top_global": [{"name": "Water", "score": 0.5}]}
    out = ndsi_water_caveat(nd, classifier)
    assert "caveat" not in out


# =====================================================================
# v0.21.0, rilievi della prova pilota del 30/11/2026. Ogni prova di questa
# sezione cade sulla 0.20.0 e passa sulla 0.21.0.
# =====================================================================

SR = 22050


def _rumore(secondi: float, seme: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seme)
    return (rng.standard_normal(int(secondi * SR)) * 0.1).astype(np.float32)


def _magnitudini_banda(y, sr, lo=2000, hi=8000, n_fft=2048):
    import librosa
    S = np.abs(librosa.stft(y, n_fft=n_fft, hop_length=n_fft // 2))
    f = librosa.fft_frequencies(sr=sr, n_fft=n_fft)
    return S[(f >= lo) & (f <= hi), :]


def test_aci_un_blocco_coincide_con_scikit_maad():
    """Rilievi A12 e R10. Su un blocco solo l'ACI coincide con
    acoustic_complexity_index di scikit-maad sulla stessa matrice di
    magnitudini, che divide per la somma di tutti i frame (Pieretti 2011).
    La 0.20.0 escludeva l'ultimo frame dal denominatore."""
    from maad.features import acoustic_complexity_index
    y = _rumore(10)
    ref = float(acoustic_complexity_index(_magnitudini_banda(y, SR))[2])
    assert compute_aci(y, SR, j_seconds=60.0) == pytest.approx(ref, rel=1e-4)


@pytest.mark.parametrize("secondi, blocchi", [(10, [(0, 107), (107, 216)]),
                                              (8, [(0, 107), (107, 173)])])
def test_aci_blocco_finale_corto_unito_al_precedente(secondi, blocchi):
    """Decisione dell'08/12/2026, blocchi da 5 s (107 frame); l'ultimo blocco
    parziale conta da solo se dura almeno metà blocco, altrimenti si unisce al
    precedente. 10 s di rumore fanno 216 frame, due avanzati che si uniscono
    al secondo blocco; 8 s fanno 173 frame, un resto di 66 che resta un
    blocco a sé. Ogni blocco coincide con scikit-maad. La 0.20.0 sommava un
    blocco di due frame a sé (1100,30 su 10 s)."""
    from maad.features import acoustic_complexity_index
    y = _rumore(secondi)
    Sb = _magnitudini_banda(y, SR)
    assert Sb.shape[1] == blocchi[-1][1]
    ref = sum(float(acoustic_complexity_index(Sb[:, a:b])[2]) for a, b in blocchi)
    assert compute_aci(y, SR) == pytest.approx(ref, rel=1e-4)


def test_aci_entro_il_limite_teorico_sul_silenzio_digitale():
    """Ogni blocco vale al massimo due per bin, perché |a - b| <= a + b.
    Sulla fixture con silenzio digitale fra i richiami la 0.20.0 superava
    il limite dividendo per quasi zero."""
    y, sr = load_audio_mono(FIXTURES_DIR / "biofonia_sintetica.wav")
    Sb = _magnitudini_banda(y, sr)
    fpj = int(5.0 * sr / 1024)
    interi, resto = divmod(Sb.shape[1], fpj)
    n_blocchi = max(interi, 1) + (1 if interi and 2 * resto >= fpj else 0)
    assert compute_aci(y, sr) <= 2 * Sb.shape[0] * n_blocchi


def test_entropia_temporale_dall_inviluppo_di_hilbert():
    """Rilievi A15 e R13. L'entropia temporale usa l'inviluppo di Hilbert,
    come dichiara il docstring e come seewave::H di Sueur. Un seno
    stazionario ha inviluppo costante, quindi entropia temporale 1; la 0.20.0
    usava |y|, che segue le oscillazioni della portante."""
    t = np.arange(3 * SR) / SR
    y = (0.5 * np.sin(2 * np.pi * 1000 * t)).astype(np.float32)
    assert compute_entropy_h(y, SR)["h_temporal"] > 0.999


def _entropia_riferimento(env: np.ndarray) -> float:
    p = env / env.sum()
    p = p[p > 0]
    return float(-np.sum(p * np.log2(p)) / np.log2(env.size))


def test_entropia_finita_su_un_campione():
    """Rilievo A17. Con un solo campione la normalizzazione divideva per
    log2(1) = 0 e dava NaN."""
    h = compute_entropy_h(np.array([0.3], dtype=np.float32), SR)
    assert all(np.isfinite(v) for v in h.values())
    # Revisione di Astra sulla 0.21.0, rilievo R07. Il valore atteso, non solo
    # la finitezza.
    assert h["h_temporal"] == 0.0
    assert h["h_total"] == 0.0


def test_adi_conta_le_celle_tempo_frequenza():
    """Rilievo R20. ADI e AEI contano, per banda, le celle tempo-frequenza
    sopra soglia (Villanueva-Rivera 2011, soundecology), e coincidono con
    acoustic_diversity_index e acoustic_eveness_index di scikit-maad sulla
    stessa matrice di magnitudini. Segnale con due toni centrati su un bin, a
    3,5 kHz sempre presente e a 1,5 kHz per un quarto del tempo, con rampe
    che tengono vuote le altre bande (maad conta due volte il bin di confine
    fra bande vicine, qui senza energia). La 0.20.0 contava i bin dello
    spettro medio, dove i due toni pesano quasi uguale."""
    import librosa
    from maad.features import acoustic_diversity_index, acoustic_eveness_index
    from scripts.ecoacoustic import compute_adi_aei
    t = np.arange(8 * SR) / SR

    def rampa(a, b, r):
        g = np.minimum(np.clip((t - a) / r, 0, 1), np.clip((b - t) / r, 0, 1))
        return 0.5 - 0.5 * np.cos(np.pi * g)

    f_sempre, f_quarto = 325 * SR / 2048, 139 * SR / 2048
    y = rampa(0, 8, 0.05) * (0.3 * np.sin(2 * np.pi * f_sempre * t)
                             + 0.3 * rampa(3, 5, 0.02) * np.sin(2 * np.pi * f_quarto * t))
    y = y.astype(np.float32)
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=1024))
    f = librosa.fft_frequencies(sr=SR, n_fft=2048)
    rif_adi = float(acoustic_diversity_index(S, f, fmax=10000, bin_step=1000, dB_threshold=-50))
    rif_aei = float(acoustic_eveness_index(S, f, fmax=10000, bin_step=1000, dB_threshold=-50))
    res = compute_adi_aei(y, SR)
    # v0.21.1 (passata di Argon, rilievo R11). Tolleranza alla quarta cifra,
    # come dice il CHANGELOG (scarti misurati 1,2e-5 e 4,5e-6).
    assert res["adi"] == pytest.approx(rif_adi, abs=1e-4)
    assert res["aei"] == pytest.approx(rif_aei, abs=1e-4)


@pytest.mark.parametrize("backend", ["legacy", "maad"])
def test_adi_aei_nulli_sul_silenzio_digitale(backend):
    """Rilievi A18 e R21. Sul silenzio digitale nessuna banda è occupata,
    quindi ADI e AEI valgono 0. La 0.20.0 normalizzava sul massimo, zero, e
    dava il massimo di ADI (ln 10) in tutti e due i motori."""
    zeri = np.zeros(2 * SR, dtype=np.float32)
    res = ecoacoustic_summary(zeri, SR, extended=True, backend=backend)["adi_aei"]
    assert res["adi"] == 0.0
    assert res["aei"] == 0.0


def test_adi_solo_bande_intere_fino_a_max_freq():
    """Rilievo A19. Con max_freq 2500 le bande intere da 1000 Hz sono due,
    come `bands_count` del motore maad; dalla 0.22.0 il wrapper maad passa
    alla libreria le bande intere più mezzo passo, e scikit-maad 1.4.3 tronca
    alle bande intere (la regola di soundecology non è verificata alla
    fonte). La 0.20.0 ne aggiungeva una terza fino a 3000 Hz, oltre max_freq.
    Rafforzata nella 0.21.1 (passata di Argon, rilievo R10). Oltre al
    conteggio, il calcolo. Con un tono a 495 Hz e uno a 2196 Hz, centrati su
    un bin e con rampe che tengono vuote le altre bande, è occupata una sola
    banda intera e ADI vale 0; la banda parziale 2000-2500 Hz, sotto max_freq
    e fuori dalle bande intere, porterebbe nel calcolo il secondo tono e ADI
    sopra lo zero."""
    from scripts.ecoacoustic import compute_adi_aei
    assert compute_adi_aei(_rumore(3), SR, max_freq=2500)["bands_count"] == 2
    t = np.arange(4 * SR) / SR
    g = np.minimum(np.clip(t / 0.05, 0, 1), np.clip((4 - t) / 0.05, 0, 1))
    rampa = 0.5 - 0.5 * np.cos(np.pi * g)
    toni = rampa * (0.3 * np.sin(2 * np.pi * 46 * SR / 2048 * t)
                    + 0.3 * np.sin(2 * np.pi * 204 * SR / 2048 * t))
    assert compute_adi_aei(toni.astype(np.float32), SR, max_freq=2500)["adi"] == 0.0


def test_bi_area_indipendente_dalla_finestra():
    """Rilievo R22. BI è un'area in dB·kHz, quindi resta la stessa con la
    finestra di 2048 e di 4096 campioni su un rumore colorato lungo (pendenza
    di 20 dB fra 2 e 8 kHz). La 0.20.0 sommava i bin senza la loro
    larghezza e raddoppiava col raddoppio della finestra."""
    from scripts.ecoacoustic import compute_bioacoustic_index
    rng = np.random.default_rng(7)
    x = rng.standard_normal(120 * SR)
    f = np.fft.rfftfreq(x.size, 1 / SR)
    guadagno_db = np.interp(f, [0, 2000, 8000, SR / 2], [0, 0, -20, -20])
    y = np.fft.irfft(np.fft.rfft(x) * 10 ** (guadagno_db / 20), n=x.size) * 0.05
    y = y.astype(np.float32)
    bi_2048 = compute_bioacoustic_index(y, SR, n_fft=2048)
    bi_4096 = compute_bioacoustic_index(y, SR, n_fft=4096)
    assert 0.95 < bi_4096 / bi_2048 < 1.05
    # Revisione di Astra, rilievo R12. Anche il valore assoluto, perché il
    # rapporto reggerebbe con una scala sbagliata. Pendenza di 20 dB su 6 kHz,
    # area sopra il minimo 0,5 * 20 * 6 = 60 dB·kHz.
    assert bi_2048 == pytest.approx(60.0, rel=0.03)


# =====================================================================
# v0.21.0, revisione di Astra sul diff della prima stesura (lotto V021,
# 08/12/2026). Le prove di questa sezione cadono sulla prima stesura
# (commit 1cd9a83) e passano sulla 0.21.0, salvo i casi che il docstring
# segna come guardia.
# =====================================================================

def test_aci_indipendente_dal_guadagno():
    """Revisione di Astra sulla 0.21.0, rilievo R05. Senza epsilon nel
    denominatore l'ACI di un segnale e della sua copia attenuata di 260 dB
    coincidono; con l'epsilon 1e-12 la copia attenuata scendeva."""
    y = _rumore(10)
    assert compute_aci(y * np.float32(1e-13), SR) == pytest.approx(compute_aci(y, SR), rel=1e-4)


@pytest.mark.parametrize("backend", ["legacy", "maad"])
def test_adi_aei_indipendenti_dal_guadagno(backend):
    """Revisione di Astra, rilievo R08. ADI e AEI usano una soglia relativa,
    quindi una registrazione e la sua copia attenuata danno gli stessi valori.
    La guardia del motore maad sulla somma della PSD sotto 1e-12 azzerava
    la copia attenuata. Il caso maad cade sulla prima stesura; il caso legacy
    passa anche lì ed è di guardia."""
    t = np.arange(4 * SR) / SR
    y = (0.3 * np.sin(2 * np.pi * 1500 * t) + 0.3 * np.sin(2 * np.pi * 3500 * t)).astype(np.float32)
    forte = ecoacoustic_summary(y, SR, extended=True, backend=backend)["adi_aei"]
    debole = ecoacoustic_summary(y * np.float32(1e-7), SR, extended=True, backend=backend)["adi_aei"]
    assert debole["adi"] == pytest.approx(forte["adi"], abs=1e-3)
    assert debole["aei"] == pytest.approx(forte["aei"], abs=1e-3)


@pytest.mark.parametrize("segnale", ["impulso", "rumore_modulato"])
def test_entropia_temporale_sul_segnale_intero(segnale):
    """Revisione di Astra sulla 0.21.0, rilievo R06. L'inviluppo si calcola
    sull'intero segnale e coincide con scipy.signal.hilbert. Su un impulso
    isolato in 2^21 campioni il calcolo a blocchi della prima stesura dava
    0,5439 contro 0,5695, perché tagliava le code del segnale analitico. Il
    caso dell'impulso cade sulla prima stesura; il rumore modulato passa
    anche lì ed è di guardia."""
    from scipy.signal import hilbert
    n = 1 << 21
    if segnale == "impulso":
        y = np.zeros(n)
        y[1 << 19] = 1.0
    else:
        t = np.arange(n) / SR
        y = (np.random.default_rng(3).standard_normal(n) * (1 + 0.8 * np.sin(2 * np.pi * 0.2 * t)))
        y = y.astype(np.float32)
    rif = _entropia_riferimento(np.abs(hilbert(y.astype(np.float64))))
    assert compute_entropy_h(y, SR)["h_temporal"] == pytest.approx(rif, abs=1e-4)


# =====================================================================
# v0.21.1, passata di Argon sulla 0.21.0 (lotto R0210). Ogni prova di
# questa sezione cade sulla 0.21.0 e passa sulla 0.21.1.
# =====================================================================

@pytest.mark.parametrize("n,segnale", [(65537, "impulso"), (100003, "impulso"),
                                       (22051, "rampa_ai_bordi")])
def test_entropia_temporale_alla_lunghezza_esatta(n, segnale):
    """Passata di Argon sulla 0.21.0, rilievo R06. Fino a 2^22 campioni
    l'inviluppo si calcola alla lunghezza esatta e coincide con
    scipy.signal.hilbert anche su lunghezze dispari e prime. La 0.21.0 usava
    sempre la lunghezza veloce con zeri in coda, e si scostava di 3,5e-2
    sull'impulso isolato e di 1,4e-3 sulla rampa con l'energia ai bordi."""
    from scipy.signal import hilbert
    from scripts.ecoacoustic import _entropia_temporale_hilbert
    if segnale == "impulso":
        y = np.zeros(n)
        y[n // 3] = 1.0
    else:
        y = np.linspace(1.0, -1.0, n) + 0.1 * np.random.default_rng(1).standard_normal(n)
    rif = _entropia_riferimento(np.abs(hilbert(y)))
    assert _entropia_temporale_hilbert(y) == pytest.approx(rif, abs=1e-9)


def test_motore_maad_indipendente_dal_guadagno():
    """Rilievo R09 di Argon. La guardia del motore maad sulla somma della PSD
    sotto 1e-12 azzerava ACI, NDSI, H e BI a guadagno 1e-7, dove ADI restava
    calcolato; ora il silenzio è l'assenza di valori positivi."""
    y = (np.random.default_rng(3).standard_normal(10 * SR) * 0.1).astype(np.float32)
    pieno = ecoacoustic_summary(y, SR, backend="maad")
    basso = ecoacoustic_summary(y * np.float32(1e-7), SR, backend="maad")
    # Revisione di Astra sulla 0.21.1, rilievo R09. Riferimento non nullo a
    # guadagno pieno, così un indice sempre a zero non passa.
    assert pieno["aci"] > 0 and pieno["ndsi"]["ndsi"] != 0
    assert pieno["h_entropy"]["h_total"] > 0 and pieno["bi"] > 0
    assert basso["aci"] == pytest.approx(pieno["aci"], rel=1e-3)
    assert basso["ndsi"]["ndsi"] == pytest.approx(pieno["ndsi"]["ndsi"], abs=1e-3)
    assert basso["h_entropy"]["h_total"] == pytest.approx(pieno["h_entropy"]["h_total"], abs=1e-3)
    assert basso["bi"] == pytest.approx(pieno["bi"], rel=1e-3)


def test_aci_ultimo_blocco_con_almeno_due_frame(monkeypatch):
    """Rilievo R13 di Argon. Con due frame per blocco e un frame di resto,
    l'ultimo blocco restava di un frame solo, senza differenze, e l'ultima
    transizione si perdeva; ora si unisce al blocco precedente. Un bin nella
    banda con magnitudini 1, 2, 1, 2, 4 dà 1/3 + 3/7 = 0,7619 (0,6667 nella
    0.21.0)."""
    import librosa
    S = np.zeros((1025, 5))
    S[200] = [1.0, 2.0, 1.0, 2.0, 4.0]
    monkeypatch.setattr(librosa, "stft", lambda y, n_fft, hop_length: S)
    assert compute_aci(np.zeros(8), SR, j_seconds=0.1) == pytest.approx(1 / 3 + 3 / 7, abs=0.005)


def test_entropia_senza_zero_negativo_e_spettrale_indipendente_dal_guadagno():
    """Rilievo R14 di Argon. Sul silenzio h_total e h_spectral valevano -0,0,
    e la costante 1e-12 sulla somma della PSD spostava h_spectral sui
    segnali molto attenuati (h_total 0,9777 contro 0,9883 a guadagno 1e-7)."""
    import math
    muto = compute_entropy_h(np.zeros(SR, dtype=np.float32), SR)
    assert muto["h_total"] == 0.0 and muto["h_spectral"] == 0.0
    assert math.copysign(1.0, muto["h_total"]) == 1.0
    assert math.copysign(1.0, muto["h_spectral"]) == 1.0
    y = (np.random.default_rng(3).standard_normal(10 * SR) * 0.1).astype(np.float32)
    pieno = compute_entropy_h(y, SR)
    basso = compute_entropy_h(y * np.float32(1e-7), SR)
    assert basso["h_spectral"] == pytest.approx(pieno["h_spectral"], abs=1e-4)
    assert basso["h_total"] == pytest.approx(pieno["h_total"], abs=1e-4)


@pytest.mark.parametrize("n, ramo", [(4999, "esatto"), (5003, "veloce")])
def test_entropia_temporale_ai_due_lati_della_soglia(monkeypatch, n, ramo):
    """Revisione di Astra sulla 0.21.1, rilievo R06. Con la soglia abbassata
    a 4999 campioni, un impulso a 4999 campioni usa la lunghezza esatta e
    coincide con scipy.signal.hilbert; a 5003 campioni usa la lunghezza
    veloce (5040) e coincide con hilbert(y, N=5040) troncato, che sull'impulso
    si scosta dal calcolo esatto. Un ritorno alla lunghezza esatta a ogni
    durata, o alla lunghezza veloce a ogni durata, fa cadere un caso."""
    from scipy import fft as sp_fft
    from scipy.signal import hilbert
    import scripts.ecoacoustic as eco
    monkeypatch.setattr(eco, "HILBERT_LUNGHEZZA_ESATTA", 4999)
    y = np.zeros(n)
    y[n // 3] = 1.0
    esatto = _entropia_riferimento(np.abs(hilbert(y)))
    veloce = _entropia_riferimento(np.abs(hilbert(y, N=sp_fft.next_fast_len(n))[:n]))
    valore = eco._entropia_temporale_hilbert(y)
    if ramo == "esatto":
        assert valore == pytest.approx(esatto, abs=1e-9)
    else:
        assert abs(veloce - esatto) > 1e-3
        assert valore == pytest.approx(veloce, abs=1e-9)


# Prova di guardia della stessa revisione, che passa anche sulla 0.21.0.

def test_entropia_temporale_in_float32_alla_lunghezza_esatta():
    """Prova di guardia (revisione di Astra sulla 0.21.1, rilievo R06). Il
    segnale della pipeline è float32 e il calcolo resta in singola
    precisione; su un rumore a lunghezza dispari l'entropia coincide con
    scipy.signal.hilbert in doppia precisione entro 1e-6."""
    from scipy.signal import hilbert
    from scripts.ecoacoustic import _entropia_temporale_hilbert
    y = (np.random.default_rng(4).standard_normal(22051) * 0.1).astype(np.float32)
    rif = _entropia_riferimento(np.abs(hilbert(y.astype(np.float64))))
    assert _entropia_temporale_hilbert(y) == pytest.approx(rif, abs=1e-6)

