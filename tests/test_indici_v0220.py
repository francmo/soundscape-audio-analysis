"""Prove della 0.22.0 sugli indici ecoacustici e sui loro lettori.

Ogni sezione dice da quale rilievo viene. Le prove nuove cadono sulla 0.21.1
e passano sulla 0.22.0; quelle col nome che contiene «guardia» passano anche
sulla 0.21.1 e tengono fermo un comportamento che la correzione non deve
toccare.
"""
from __future__ import annotations

import numpy as np
import pytest

from scripts import report_styles
from scripts.ecoacoustic import ecoacoustic_summary

SR = 22050


def _rumore(n: int, seme: int = 7) -> np.ndarray:
    return (np.random.default_rng(seme).standard_normal(n) * 0.1).astype(np.float32)


def _indici(eco: dict) -> list:
    return [eco["aci"], eco["ndsi"]["ndsi"], eco["h_entropy"]["h_total"],
            eco["h_entropy"]["h_spectral"], eco["bi"],
            eco["adi_aei"]["adi"], eco["adi_aei"]["aei"]]


def _cattura_radar(monkeypatch):
    from matplotlib.projections.polar import PolarAxes
    etichette, tracciati = [], []
    orig_etichette, orig_plot = PolarAxes.set_xticklabels, PolarAxes.plot

    def cattura_etichette(self, labels, *a, **k):
        etichette.extend(labels)
        return orig_etichette(self, labels, *a, **k)

    def cattura_plot(self, *a, **k):
        tracciati.append(list(a[1]))
        return orig_plot(self, *a, **k)

    monkeypatch.setattr(PolarAxes, "set_xticklabels", cattura_etichette)
    monkeypatch.setattr(PolarAxes, "plot", cattura_plot)
    return etichette, tracciati


# ===========================================================================
# Dato indisponibile distinto dallo zero (revisione di Astra sulla 0.21.0,
# rilievo R07, e sulla 0.21.1, rilievo R09)
# ===========================================================================

@pytest.mark.parametrize("backend", ["legacy", "maad"])
@pytest.mark.parametrize("n", [0, 1, 100, 3071])
def test_indici_indisponibili_sotto_due_finestre(backend, n):
    """Sotto 3072 campioni il motore maad cadeva (IndexError, ValueError) e
    il legacy dava valori senza senso, su un campione NDSI 0,714 e ADI ln 10."""
    eco = ecoacoustic_summary(_rumore(n), SR, extended=True, backend=backend)
    assert all(v is None for v in _indici(eco))
    assert "3072" in eco["unavailable_reason"]
    assert eco["adi_aei"]["bands_count"] == 10
    assert eco["backend_used"] == backend


@pytest.mark.parametrize("backend", ["legacy", "maad"])
def test_indici_indisponibili_con_campioni_non_finiti(backend):
    """Con un NaN nel segnale il legacy alzava l'errore di librosa e maad
    prendeva lo spettro per silenzio."""
    y = _rumore(3 * SR)
    y[1000] = np.nan
    eco = ecoacoustic_summary(y, SR, extended=True, backend=backend)
    assert all(v is None for v in _indici(eco))
    assert "non finiti" in eco["unavailable_reason"]


def test_motore_maad_ritorni_non_finiti_della_libreria(monkeypatch):
    """Un NaN o un infinito restituito da scikit-maad valeva 0, confuso con lo
    zero misurato; ora è None."""
    import maad.features as mf
    monkeypatch.setattr(mf, "acoustic_complexity_index",
                        lambda S: (None, None, float("nan")))
    monkeypatch.setattr(mf, "soundscape_index",
                        lambda *a, **k: (float("nan"), 1.0, float("inf"), 1.0))
    monkeypatch.setattr(mf, "bioacoustics_index", lambda *a, **k: float("inf"))
    monkeypatch.setattr(mf, "acoustic_diversity_index", lambda *a, **k: float("nan"))
    monkeypatch.setattr(mf, "acoustic_eveness_index", lambda *a, **k: float("-inf"))
    monkeypatch.setattr(mf, "spectral_entropy",
                        lambda *a, **k: (float("nan"), 0, 0, 0, 0, 0))
    eco = ecoacoustic_summary(_rumore(3 * SR), SR, extended=True, backend="maad")
    assert eco["aci"] is None and eco["bi"] is None
    assert eco["ndsi"]["ndsi"] is None and eco["ndsi"]["anthropophony_energy"] is None
    assert eco["h_entropy"]["h_total"] is None and eco["h_entropy"]["h_spectral"] is None
    assert eco["adi_aei"]["adi"] is None and eco["adi_aei"]["aei"] is None


def test_motore_maad_spettro_con_nan_non_e_silenzio(monkeypatch):
    """Una PSD di zeri e NaN seguiva il ramo del silenzio, con gli indici a 0."""
    import scripts.ecoacoustic_maad as em
    orig = em._compute_spectrogram

    def spettro_corrotto(y, sr, n_fft=2048):
        Sxx, fn = orig(y, sr, n_fft=n_fft)
        Sxx = np.zeros_like(Sxx)
        Sxx[5, 3] = np.nan
        return Sxx, fn

    monkeypatch.setattr(em, "_compute_spectrogram", spettro_corrotto)
    eco = ecoacoustic_summary(_rumore(3 * SR), SR, extended=True, backend="maad")
    assert all(v is None for v in _indici(eco))


def test_radar_indici_indisponibili_a_meta_raggio(tmp_path, monkeypatch):
    """Il radar leggeva un indice mancante come 0, cioè ACI, H e BI al centro
    e NDSI 0, che dopo lo spostamento in [0, 1] sta a metà raggio come un
    rapporto bilanciato misurato."""
    from scripts.plotting import plot_ecoacoustic_radar
    etichette, tracciati = _cattura_radar(monkeypatch)
    eco = {"aci": None, "ndsi": {"ndsi": None}, "h_entropy": {"h_total": None},
           "bi": None, "bi_unit": "dB·kHz", "adi_aei": {"adi": None, "aei": None}}
    plot_ecoacoustic_radar(eco, tmp_path / "radar.png")
    per_asse = dict(e.split("\n", 1) for e in etichette)
    assert all(per_asse[a] == "n.d." for a in ("ACI", "NDSI", "H", "BI", "ADI"))
    assert tracciati[0][:5] == pytest.approx([0.5] * 5)


def test_commento_e_tabella_con_indici_indisponibili():
    """Il commento diceva «NDSI vicino a zero» e «entropia bassa (0.00)» su
    indici mancanti; ora dice il motivo, e la tabella lo riporta."""
    from scripts.report_pdf import _build_eco_table, _eco_radar_commentary
    eco = {"aci": None, "ndsi": {"ndsi": None}, "h_entropy": {"h_total": None},
           "bi": None, "bi_unit": "dB·kHz",
           "unavailable_reason": "segnale di 100 campioni"}
    testo = _eco_radar_commentary(eco)
    assert "non disponibili" in testo and "100 campioni" in testo
    assert "NDSI" not in testo and "entropia" not in testo
    styles = report_styles.build_styles(report_styles.register_fonts())
    celle = str(_build_eco_table(eco, styles)._cellvalues)
    assert "Indici non disponibili" in celle and "100 campioni" in celle


@pytest.mark.parametrize("backend", ["legacy", "maad"])
def test_guardia_indici_calcolati_da_3072_campioni(backend):
    """Prova di guardia. Da 3072 campioni i due motori calcolano."""
    eco = ecoacoustic_summary(_rumore(3072), SR, extended=True, backend=backend)
    assert "unavailable_reason" not in eco
    assert all(v is not None and np.isfinite(v) for v in _indici(eco))


@pytest.mark.parametrize("backend", ["legacy", "maad"])
def test_guardia_silenzio_digitale_resta_zero_misurato(backend):
    """Prova di guardia. Sul silenzio digitale gli indici restano 0, zero
    misurato, distinto dal dato indisponibile."""
    eco = ecoacoustic_summary(np.zeros(2 * SR, dtype=np.float32), SR,
                              extended=True, backend=backend)
    assert "unavailable_reason" not in eco
    assert _indici(eco) == [0.0] * 7


# ===========================================================================
# Parametri di ADI e AEI (revisione di Astra sulla 0.21.0, rilievi N10 e R09)
# ===========================================================================

def _adi_del_motore(backend):
    if backend == "maad":
        from scripts.ecoacoustic_maad import compute_adi_aei
    else:
        from scripts.ecoacoustic import compute_adi_aei
    return compute_adi_aei


@pytest.mark.parametrize("backend", ["legacy", "maad"])
@pytest.mark.parametrize("soglia", [float("nan"), float("inf"), float("-inf")])
def test_adi_soglia_non_finita_rifiutata(backend, soglia):
    """Con soglia NaN ADI valeva 0 nel legacy e ln 10 in maad."""
    with pytest.raises(ValueError):
        _adi_del_motore(backend)(_rumore(3 * SR), SR, db_threshold=soglia)


@pytest.mark.parametrize("backend", ["legacy", "maad"])
@pytest.mark.parametrize("passo", [0.0, -1000.0])
def test_adi_passo_non_positivo_rifiutato(backend, passo):
    """Con passo 0 il legacy alzava ZeroDivisionError, con un passo negativo
    i due motori calcolavano su zero bande."""
    with pytest.raises(ValueError):
        _adi_del_motore(backend)(_rumore(3 * SR), SR, freq_step=passo)


@pytest.mark.parametrize("backend", ["legacy", "maad"])
def test_guardia_adi_passo_nan_rifiutato(backend):
    """Prova di guardia. Un passo NaN alzava già ValueError nella 0.21.1,
    dalla conversione a intero del numero di bande."""
    with pytest.raises(ValueError):
        _adi_del_motore(backend)(_rumore(3 * SR), SR, freq_step=float("nan"))


@pytest.mark.parametrize("backend", ["legacy", "maad"])
def test_adi_senza_bande_intere_indisponibile(backend):
    """Con la frequenza massima sotto il passo il legacy dava ADI e AEI 0 e
    maad alzava TypeError."""
    res = _adi_del_motore(backend)(_rumore(3 * SR), SR, max_freq=500.0)
    assert res["adi"] is None and res["aei"] is None
    assert res["bands_count"] == 0


def test_guardia_maad_conta_le_sole_bande_intere(monkeypatch):
    """Prova di guardia (Astra R09 sulla 0.21.0, V021-R09-a sulla 0.22.0).
    Con max_freq 2500 maad conta floor(fmax / passo) = 2 bande, le stesse di
    `bands_count`; la 0.21.1 passava 2500 e la libreria troncava da sé, la
    0.22.0 passa le bande intere più mezzo passo. Lo scarto vero, coi passi
    frazionari, sta nella prova sul passo di 625,2 Hz."""
    import maad.features as mf
    visti = []
    orig_adi, orig_aei = mf.acoustic_diversity_index, mf.acoustic_eveness_index

    def adi(*a, **k):
        visti.append(("adi", k["fmax"], k["bin_step"]))
        return orig_adi(*a, **k)

    def aei(*a, **k):
        visti.append(("aei", k["fmax"], k["bin_step"]))
        return orig_aei(*a, **k)

    monkeypatch.setattr(mf, "acoustic_diversity_index", adi)
    monkeypatch.setattr(mf, "acoustic_eveness_index", aei)
    from scripts.ecoacoustic_maad import compute_adi_aei
    import math
    res = compute_adi_aei(_rumore(3 * SR), SR, max_freq=2500.0)
    assert res["bands_count"] == 2
    # v0.22.0 (revisione di Astra sulla 0.22.0, rilievo V021-R09-a). maad
    # riceve le bande intere più mezzo passo e conta floor(fmax / passo).
    assert [v[0] for v in visti] == ["adi", "aei"]
    assert all(math.floor(fmax / passo) == 2 for _, fmax, passo in visti)


@pytest.mark.parametrize("backend", ["legacy", "maad"])
def test_guardia_adi_di_serie_con_dieci_bande(backend):
    """Prova di guardia. Coi parametri di serie a 22050 Hz le bande intere
    sono dieci e ADI e AEI sono numeri finiti."""
    res = _adi_del_motore(backend)(_rumore(3 * SR), SR)
    assert res["bands_count"] == 10
    assert np.isfinite(res["adi"]) and np.isfinite(res["aei"])


# ===========================================================================
# Commento del radar e tabella con gate di dominio e caveat sull'acqua
# (revisione di Astra sulla 0.21.0, rilievo N04, e sulla 0.21.1, rilievo R04-b)
# ===========================================================================

def _eco_letto(**extra) -> dict:
    eco = {"aci": 641.0, "ndsi": {"ndsi": 0.71}, "h_entropy": {"h_total": 0.91},
           "bi": 300.0, "bi_unit": "dB·kHz"}
    eco.update(extra)
    return eco


def test_commento_del_radar_fuori_dominio():
    """Col radar il PDF toglie la tabella, e il commento diceva «NDSI
    positivo indica predominanza biofonica» e «BI elevato supporta la lettura
    biofonica» anche con il gate di dominio scattato."""
    from scripts.report_pdf import _eco_radar_commentary
    gate = {"out_of_domain": True, "dominant_class": "Music",
            "dominant_score": 0.62, "reason": "..."}
    testo = _eco_radar_commentary(_eco_letto(domain_gate=gate))
    assert "Fuori dominio" in testo and "Music 0.62" in testo
    assert "predominanza" not in testo and "lettura biofonica" not in testo
    assert "paesaggio" not in testo


def test_commento_del_radar_col_caveat_sull_acqua():
    """Col caveat sull'acqua il commento leggeva l'NDSI come biofonia."""
    from scripts.report_pdf import _eco_radar_commentary
    ndsi = {"ndsi": 0.71, "caveat": {"type": "water_dominant_biophony_band",
                                     "water_score": 0.4, "biophony_animal_score": 0.02,
                                     "message": "..."}}
    testo = _eco_radar_commentary(_eco_letto(ndsi=ndsi))
    assert "dominata dall'acqua" in testo and "energia idrica" in testo
    assert "predominanza biofonica" not in testo
    assert "supporta la lettura biofonica" not in testo


def test_tabella_col_caveat_sull_acqua():
    """La tabella riportava il gate e l'NDSI, il caveat sull'acqua no."""
    from scripts.report_pdf import _build_eco_table
    ndsi = {"ndsi": 0.71, "caveat": {"type": "water_dominant_biophony_band",
                                     "water_score": 0.4, "water_label": "Stream",
                                     "biophony_animal_score": 0.02}}
    styles = report_styles.build_styles(report_styles.register_fonts())
    celle = str(_build_eco_table(_eco_letto(ndsi=ndsi), styles)._cellvalues)
    assert "Caveat NDSI" in celle and "Stream 0.40" in celle
    # Revisione di Astra sulla 0.22.0, rilievo V021-N04-a. Senza classe
    # vincente (summary precedenti) il testo dice «classi idriche», perché il
    # punteggio è il massimo fra quelle classi.
    del ndsi["caveat"]["water_label"]
    celle = str(_build_eco_table(_eco_letto(ndsi=ndsi), styles)._cellvalues)
    assert "classi idriche 0.40" in celle and "Water 0.40" not in celle


def test_guardia_commento_del_radar_nel_dominio():
    """Prova di guardia. Nel dominio e senza caveat il commento resta quello
    della 0.21.1."""
    from scripts.report_pdf import _eco_radar_commentary
    gate = {"out_of_domain": False, "reason": ""}
    testo = _eco_radar_commentary(_eco_letto(domain_gate=gate))
    assert testo.startswith("NDSI positivo indica predominanza biofonica")
    assert "BI elevato (300.0 dB·kHz) supporta la lettura biofonica" in testo


# ===========================================================================
# NDSI e BI del motore legacy sotto i -140 dBFS (misura dell'08/12/2026)
# ===========================================================================

def test_ndsi_e_bi_del_legacy_indipendenti_dal_guadagno():
    """Le costanti 1e-12 di NDSI e BI cambiavano i due indici a guadagno 1e-7
    (circa -160 dBFS), dove ACI, H e ADI del legacy restavano uguali."""
    from scripts.ecoacoustic import compute_bioacoustic_index, compute_ndsi
    y = _rumore(10 * SR, seme=3)
    basso = y * np.float32(1e-7)
    ndsi_pieno, ndsi_basso = compute_ndsi(y, SR)["ndsi"], compute_ndsi(basso, SR)["ndsi"]
    bi_pieno, bi_basso = compute_bioacoustic_index(y, SR), compute_bioacoustic_index(basso, SR)
    # Riferimento non nullo a guadagno pieno, così un indice sempre a zero
    # non passa.
    assert ndsi_pieno > 0.5 and bi_pieno > 1.0
    assert ndsi_basso == ndsi_pieno
    assert bi_basso == bi_pieno


def test_guardia_ndsi_e_bi_del_legacy_sul_silenzio():
    """Prova di guardia. Sul silenzio digitale NDSI e BI del legacy valgono 0."""
    from scripts.ecoacoustic import compute_bioacoustic_index, compute_ndsi
    zeri = np.zeros(2 * SR, dtype=np.float32)
    assert compute_ndsi(zeri, SR)["ndsi"] == 0.0
    assert compute_bioacoustic_index(zeri, SR) == 0.0


# ===========================================================================
# Motore maad sull'ampiezza (revisione di Astra sulla 0.21.0, rilievo R11, e
# sulla 0.21.1, rilievo R04-b)
# ===========================================================================

UNITA_MAAD_AMPIEZZA = "scikit-maad, soundecology, ampiezza"


@pytest.mark.parametrize("fixture", ["pink_noise.wav", "transient_dense.wav", "sine_50hz.wav"])
def test_maad_aci_e_adi_vicini_al_legacy_su_un_blocco(fixture):
    """Con la PSD al posto dell'ampiezza il motore maad dava sul rumore rosa
    ACI 539,74 contro 319,27 e ADI 0,77 contro 2,30 del legacy. Sui file di
    un blocco solo i due motori coincidono a meno delle differenze dello
    spettrogramma (centratura e finestra)."""
    from scripts.io_loader import load_audio_mono
    from tests.conftest import FIXTURES_DIR, ensure_fixtures
    ensure_fixtures()
    y, sr = load_audio_mono(FIXTURES_DIR / fixture)
    leg = ecoacoustic_summary(y, sr, extended=True, backend="legacy")
    mad = ecoacoustic_summary(y, sr, extended=True, backend="maad")
    assert mad["aci"] == pytest.approx(leg["aci"], rel=0.02)
    assert mad["adi_aei"]["adi"] == pytest.approx(leg["adi_aei"]["adi"], abs=0.01)
    # Revisione di Astra sulla 0.22.0, rilievo V021-R11, anche AEI.
    assert mad["adi_aei"]["aei"] == pytest.approx(leg["adi_aei"]["aei"], abs=0.02)


def test_maad_bi_sull_ampiezza_e_unita_dichiarata():
    """Il BI di maad sulla PSD aveva i dB raddoppiati. Sull'ampiezza, su un
    rumore stazionario, vale il BI del legacy in dB·kHz diviso il prodotto
    delle due larghezze del bin, in kHz e in Hz (circa 8,63 volte)."""
    from scripts.io_loader import load_audio_mono
    from tests.conftest import FIXTURES_DIR, ensure_fixtures
    ensure_fixtures()
    y, sr = load_audio_mono(FIXTURES_DIR / "pink_noise.wav")
    leg = ecoacoustic_summary(y, sr, backend="legacy")
    mad = ecoacoustic_summary(y, sr, backend="maad")
    larghezza_hz = 22050 / 2048
    atteso = leg["bi"] / (larghezza_hz / 1000.0 * larghezza_hz)
    assert mad["bi"] == pytest.approx(atteso, rel=0.03)
    assert mad["bi_unit"] == UNITA_MAAD_AMPIEZZA


def test_soglie_del_bi_di_maad_sull_ampiezza():
    """Radar e commento applicavano al BI di maad le soglie della somma dei
    bin (50000 e 20000); sull'ampiezza valgono divise per la larghezza del
    bin in Hz, 4644,0 e 1857,6."""
    from scripts.plotting import _bi_radar
    from scripts.report_pdf import _eco_radar_commentary
    base = {"aci": 300.0, "ndsi": {"ndsi": 0.1}, "h_entropy": {"h_total": 0.6},
            "bi_unit": UNITA_MAAD_AMPIEZZA}
    # Revisione di Astra sulla 0.22.0, rilievo N13, un valore lontano dal
    # mezzo raggio, che le due scale mettono in punti diversi (0,215 contro
    # 0,02 della somma dei bin).
    assert _bi_radar(dict(base, bi=1000.0)) == pytest.approx(1000.0 / 4643.99, rel=1e-4)
    # Rilievo W0211-R04-b, una cifra decimale e la scala dichiarata.
    assert "BI elevato (1900.0 sulla scala di scikit-maad)" in _eco_radar_commentary(
        dict(base, bi=1900.0))
    assert "BI elevato" not in _eco_radar_commentary(dict(base, bi=1800.0))


def test_bi_di_maad_della_0211_senza_soglie():
    """Il BI di maad della 0.21.x ha una scala senza soglie tarate: a metà
    raggio, e il commento lo dice al posto della lettura."""
    from scripts.plotting import _bi_radar
    from scripts.report_pdf import _eco_radar_commentary
    eco = {"aci": 300.0, "ndsi": {"ndsi": 0.1}, "h_entropy": {"h_total": 0.6},
           "bi": 25000.0, "bi_unit": "scikit-maad, soundecology"}
    assert _bi_radar(eco) == 0.5
    # Revisione di Astra sulla 0.22.0, rilievo N13, anche un valore che la
    # somma dei bin metteva lontano dal mezzo raggio.
    assert _bi_radar(dict(eco, bi=5000.0)) == 0.5
    testo = _eco_radar_commentary(eco)
    assert "senza soglie" in testo and "BI elevato" not in testo


def test_guardia_maad_ndsi_ed_entropia_sulla_psd():
    """Prova di guardia. NDSI ed entropia di maad restano sulla PSD, come
    vogliono `soundscape_index` e `spectral_entropy`, quindi hanno i valori
    della 0.21.1 (misura dell'08/12/2026 sul rumore rosa della fixture)."""
    from scripts.io_loader import load_audio_mono
    from tests.conftest import FIXTURES_DIR, ensure_fixtures
    ensure_fixtures()
    y, sr = load_audio_mono(FIXTURES_DIR / "pink_noise.wav")
    mad = ecoacoustic_summary(y, sr, backend="maad")
    assert mad["ndsi"]["ndsi"] == 0.161
    assert mad["h_entropy"] == {"h_total": 0.7483, "h_temporal": 0.9905,
                                "h_spectral": 0.7555}


# ===========================================================================
# Revisione di Astra sulla 0.22.0 (lotto X0220): ingresso pubblico di maad,
# spettro non valido, indisponibilità parziale (rilievi V021-R07,
# W0211-R09-a, W0211-R09-c e N13)
# ===========================================================================

def test_ingresso_pubblico_maad_con_segnale_corto():
    """Rilievo V021-R07. La guardia dei 3072 campioni stava solo nel
    dispatcher comune; `ecoacoustic_summary_maad`, ingresso pubblico, cadeva."""
    from scripts.ecoacoustic_maad import ecoacoustic_summary_maad
    eco = ecoacoustic_summary_maad(_rumore(100), SR, extended=True)
    assert all(v is None for v in _indici(eco))
    assert "3072" in eco["unavailable_reason"]


@pytest.mark.parametrize("guasto", ["vuoto", "negativo", "righe"])
def test_spettro_non_valido_indisponibile(monkeypatch, guasto):
    """Rilievo W0211-R09-a. Uno spettro senza frame o con potenze negative
    seguiva il ramo del silenzio e dava zero misurato; uno con righe diverse
    dalle frequenze passava alla libreria."""
    import scripts.ecoacoustic_maad as em
    orig = em._compute_spectrogram

    def guasta(y, sr, n_fft=2048):
        Sxx, fn = orig(y, sr, n_fft=n_fft)
        if guasto == "vuoto":
            return Sxx[:, :0], fn
        if guasto == "negativo":
            return -Sxx, fn
        return Sxx[:-1, :], fn

    monkeypatch.setattr(em, "_compute_spectrogram", guasta)
    eco = em.ecoacoustic_summary_maad(_rumore(3 * SR), SR, extended=True)
    # Passata di Argon sulla 0.22.0, rilievo A17, tutti gli indici, H compresa.
    assert all(v is None for v in _indici(eco))
    assert "scikit-maad" in eco["unavailable_reason"]
    if guasto == "negativo":
        Sxx, fn = orig(_rumore(3 * SR), SR)
        assert em._spettro_valido(-Sxx, fn) is False


@pytest.mark.parametrize("funzione, indice", [
    ("acoustic_complexity_index", "ACI"),
    ("soundscape_index", "NDSI"),
    ("bioacoustics_index", "BI"),
    ("acoustic_diversity_index", "ADI"),
    ("acoustic_eveness_index", "AEI"),
    ("spectral_entropy", "H"),
])
def test_un_ritorno_non_finito_alla_volta(monkeypatch, funzione, indice):
    """Rilievi W0211-R09-c e N13. Un ritorno non finito alla volta: l'indice
    colpito vale None e il motivo lo nomina, gli altri restano misurati."""
    import maad.features as mf
    vere = {"acoustic_complexity_index": lambda S: (None, None, float("nan")),
            "soundscape_index": lambda *a, **k: (float("nan"), 1.0, 1.0, 1.0),
            "bioacoustics_index": lambda *a, **k: float("inf"),
            "acoustic_diversity_index": lambda *a, **k: float("nan"),
            "acoustic_eveness_index": lambda *a, **k: float("nan"),
            "spectral_entropy": lambda *a, **k: (float("nan"), 0, 0, 0, 0, 0)}
    monkeypatch.setattr(mf, funzione, vere[funzione])
    eco = ecoacoustic_summary(_rumore(3 * SR), SR, extended=True, backend="maad")
    valori = {"ACI": eco["aci"], "NDSI": eco["ndsi"]["ndsi"], "BI": eco["bi"],
              "ADI": eco["adi_aei"]["adi"], "AEI": eco["adi_aei"]["aei"],
              "H": eco["h_entropy"]["h_total"]}
    assert valori.pop(indice) is None
    assert all(v is not None for v in valori.values())
    assert eco["unavailable_reason"].endswith(indice)


def test_commento_con_indisponibilita_parziale():
    """Rilievo W0211-R09-c. Con ACI e BI misurati sotto le soglie e NDSI e H
    indisponibili il commento dichiarava indisponibili tutti gli indici."""
    from scripts.report_pdf import _eco_radar_commentary
    eco = {"aci": 300.0, "ndsi": {"ndsi": None}, "h_entropy": {"h_total": None},
           "bi": 20.0, "bi_unit": "dB·kHz",
           "unavailable_reason": "ritorno non finito di scikit-maad per NDSI, H"}
    testo = _eco_radar_commentary(eco)
    assert "NDSI e entropia non disponibili" in testo
    assert "Indici ecoacustici non disponibili" not in testo


@pytest.mark.parametrize("backend", ["legacy", "maad"])
def test_tutti_i_campi_sotto_due_finestre_e_sul_silenzio(backend):
    """Passata di Argon sulla 0.22.0, rilievo A17 (era una falsa guardia, che
    saltava le asserzioni nuove con una condizione). Sotto due finestre anche
    H temporale e le due energie di NDSI valgono None, e sul silenzio
    digitale valgono zero, nei due motori."""
    corto = ecoacoustic_summary(_rumore(100), SR, extended=True, backend=backend)
    assert corto["h_entropy"]["h_temporal"] is None
    assert corto["ndsi"]["biophony_energy"] is None
    assert corto["ndsi"]["anthropophony_energy"] is None
    zeri = ecoacoustic_summary(np.zeros(2 * SR, dtype=np.float32), SR, extended=True,
                               backend=backend)
    assert zeri["h_entropy"]["h_temporal"] == 0.0
    assert zeri["ndsi"]["biophony_energy"] == 0.0
    assert zeri["ndsi"]["anthropophony_energy"] == 0.0



# ===========================================================================
# Revisione di Astra sulla 0.22.0 (lotto X0220): parametri e confini di ADI
# e AEI (rilievi V021-R09-a, V021-R09-b, V021-R11 e N10)
# ===========================================================================

@pytest.mark.parametrize("backend", ["legacy", "maad"])
@pytest.mark.parametrize("cambio", [{"freq_step": 1.0}, {"db_threshold": "-50"},
                                    {"db_threshold": 10.0}, {"db_threshold": -500.0},
                                    {"max_freq": True}])
def test_parametri_di_adi_fuori_dominio(backend, cambio):
    """Rilievo N10. Un passo più stretto di un bin (con 1e-6 Hz circa dieci
    miliardi di bande), una soglia testuale, positiva o oltre -200 dB e un
    booleano passavano il controllo o arrivavano al calcolo."""
    with pytest.raises(ValueError):
        _adi_del_motore(backend)(_rumore(3 * SR), SR, **cambio)


def test_guardia_passo_frazionario_stesse_bande_in_maad(monkeypatch):
    """Prova di guardia (rilievo V021-R09-a). Con un passo di 625,2 Hz maad
    conta 15 bande, le stesse di `bands_count`; la prima stesura della 0.22.0
    passava 15 · 625,2 e maad ne contava 14. Sulla 0.21.1, che passava la
    frequenza massima, il conteggio tornava."""
    import math
    import maad.features as mf
    visti = []
    orig_adi, orig_aei = mf.acoustic_diversity_index, mf.acoustic_eveness_index

    def spia(orig):
        def f(*a, **k):
            visti.append(math.floor((k["fmax"] - k.get("fmin", 0)) / k["bin_step"]))
            return orig(*a, **k)
        return f

    monkeypatch.setattr(mf, "acoustic_diversity_index", spia(orig_adi))
    monkeypatch.setattr(mf, "acoustic_eveness_index", spia(orig_aei))
    from scripts.ecoacoustic_maad import compute_adi_aei
    res = compute_adi_aei(_rumore(3 * SR), SR, freq_step=625.2)
    assert res["bands_count"] == 15 and visti == [15, 15]
    # Passata di Argon sulla 0.22.0, rilievo A01, anche ADI e AEI e a 16 kHz,
    # dove la frequenza massima di serie scende a Nyquist (8 bande).
    visti.clear()
    rumore16 = (np.random.default_rng(2).standard_normal(3 * 16000) * 0.1).astype(np.float32)
    res = compute_adi_aei(rumore16, 16000)
    assert res["bands_count"] == 8 and visti == [8, 8]


def test_banda_residua_col_massimo_globale():
    """Rilievo V021-R09-b. Un tono a 2200 Hz, nella banda residua fra 2000 e
    2500 Hz, è la cella più forte e fissa la soglia, ma resta fuori dalle due
    bande intere. Riferimento numerico per il motore maad, le sue funzioni
    sullo stesso spettrogramma in ampiezza con le due bande; il legacy dà
    gli stessi valori con la frequenza massima a 2000 Hz e valori diversi con
    la banda 2000-3000, che contiene il tono."""
    from maad.features import acoustic_diversity_index, acoustic_eveness_index
    import scripts.ecoacoustic as eco
    import scripts.ecoacoustic_maad as em
    t = np.arange(3 * SR) / SR
    rumore = np.random.default_rng(9).standard_normal(t.size) * 0.02
    from scipy.signal import butter, sosfilt
    basso = sosfilt(butter(8, 900, fs=SR, output="sos"), rumore)
    y = (0.5 * np.sin(2 * np.pi * 2200 * t) + basso).astype(np.float32)
    A, fn = em._spettrogramma_ampiezza(y, SR)
    rif_adi = acoustic_diversity_index(A, fn, fmax=2000, bin_step=1000, dB_threshold=-50)
    rif_aei = acoustic_eveness_index(A, fn, fmax=2000, bin_step=1000, dB_threshold=-50)
    mad = em.compute_adi_aei(y, SR, max_freq=2500.0)
    assert mad["adi"] == pytest.approx(rif_adi, abs=1e-4)
    assert mad["aei"] == pytest.approx(rif_aei, abs=1e-4)
    leg = eco.compute_adi_aei(y, SR, max_freq=2500.0)
    assert leg == eco.compute_adi_aei(y, SR, max_freq=2000.0)
    assert leg["adi"] != eco.compute_adi_aei(y, SR, max_freq=3000.0)["adi"]


def test_soglia_di_adi_ai_due_lati_nei_due_motori():
    """Rilievo V021-R11. Un tono a 500 Hz fissa la cella più forte, un
    secondo tono a 1500 Hz sta 4 dB sopra o sotto la soglia di -50 dB. Nei
    due motori ADI cresce quando il secondo tono passa sopra la soglia; con
    la PSD letta come ampiezza (0.21.1) i decibel raddoppiavano, maad vedeva
    la seconda banda vuota anche a -46 dB e ADI restava 0 nei due casi. Il
    legacy conta qualche cella in più a -54 dB nei frame di bordo dello
    spettrogramma centrato di librosa (0,11 contro 0 di maad)."""
    t = np.arange(3 * SR) / SR

    def due_toni(db_relativi):
        return (0.5 * np.sin(2 * np.pi * 500 * t)
                + 0.5 * 10 ** (db_relativi / 20) * np.sin(2 * np.pi * 1500 * t)).astype(np.float32)

    for backend in ("legacy", "maad"):
        sopra = _adi_del_motore(backend)(due_toni(-46.0), SR, max_freq=2000.0)
        sotto = _adi_del_motore(backend)(due_toni(-54.0), SR, max_freq=2000.0)
        assert sopra["adi"] > sotto["adi"] + 0.25, backend
    sopra_mad = _adi_del_motore("maad")(due_toni(-46.0), SR, max_freq=2000.0)
    sopra_leg = _adi_del_motore("legacy")(due_toni(-46.0), SR, max_freq=2000.0)
    assert sopra_mad["adi"] == pytest.approx(sopra_leg["adi"], abs=0.03)
    assert sopra_mad["aei"] == pytest.approx(sopra_leg["aei"], abs=0.02)



# ===========================================================================
# Revisione di Astra sulla 0.22.0 (lotto X0220): caveat sull'acqua, confronto
# coi profili, payload e scala del BI di maad (rilievi V021-N04-a,
# V021-N04-b e W0211-R04-b)
# ===========================================================================

def test_caveat_sull_acqua_con_la_classe_vincente():
    """Rilievo V021-N04-a. Con Stream a 0,40 e Water assente il caveat
    attribuiva 0,40 a Water."""
    from scripts.ecoacoustic import ndsi_water_caveat
    classificatore = {"model_name": "PANNs CNN14",
                      "top_global": [{"name": "Stream", "score": 0.40},
                                     {"name": "Bird", "score": 0.02}]}
    caveat = ndsi_water_caveat({"ndsi": 0.71}, classificatore)["caveat"]
    assert caveat["water_label"] == "Stream" and caveat["classifier"] == "PANNs CNN14"
    assert "Stream 0.400" in caveat["message"] and "Water 0" not in caveat["message"]


@pytest.mark.parametrize("eco", [
    {"domain_gate": {"out_of_domain": True}, "ndsi": {"ndsi": 0.71}},
    {"ndsi": {"ndsi": 0.71, "caveat": {"type": "water_dominant_biophony_band"}}},
])
def test_confronto_grm_senza_lettura_ambientale(eco):
    """Rilievo V021-N04-b. Il confronto coi profili leggeva un delta di NDSI
    positivo come «maggiore presenza biofonica» anche fuori dominio o con il
    caveat sull'acqua."""
    from scripts.comparison import compare_to_profile
    profilo = {"id": "x", "title": "X", "author": "A", "year": 2000,
               "source_type": "literature_based",
               "spectral": {"centroid_hz_mean": 1000.0, "flatness_mean": 0.1, "bands_pct": {}},
               "dynamic": {}, "ecoacoustic": {"ndsi": 0.10}}
    out = compare_to_profile({"spectral": {}, "technical": {}, "ecoacoustic": eco}, profilo)
    assert "presenza biofonica" not in out["narrative_it"]
    assert "senza lettura ambientale" in out["narrative_it"]


def test_payload_con_caveat_e_motivo():
    """Rilievo V021-N04-b. Il payload dell'agente portava il gate e perdeva
    caveat sull'acqua e motivo degli indici indisponibili."""
    from scripts.agent_payload import build_agent_payload
    caveat = {"type": "water_dominant_biophony_band", "water_label": "Stream"}
    payload = build_agent_payload({"metadata": {"filename": "x.wav"}, "ecoacoustic": {
        "ndsi": {"ndsi": 0.71, "caveat": caveat}, "unavailable_reason": "motivo"}}, "")
    assert payload["ecoacoustic"]["ndsi_caveat"] == caveat
    assert payload["ecoacoustic"]["unavailable_reason"] == "motivo"


def test_radar_dichiara_la_scala_di_maad(tmp_path, monkeypatch):
    """Rilievo W0211-R04-b. Il radar mostrava il BI di maad sull'ampiezza
    col solo numero."""
    from scripts.plotting import plot_ecoacoustic_radar
    etichette, _ = _cattura_radar(monkeypatch)
    eco = {"aci": 300.0, "ndsi": {"ndsi": 0.1}, "h_entropy": {"h_total": 0.6},
           "bi": 1000.0, "bi_unit": "scikit-maad, soundecology, ampiezza"}
    plot_ecoacoustic_radar(eco, tmp_path / "radar.png")
    assert dict(e.split("\n", 1) for e in etichette)["BI"] == "1000.0 scikit-maad"



# ===========================================================================
# Revisione di Astra sulla 0.22.0 (lotto X0220): BI del legacy coi bin nulli
# e ai guadagni estremi (rilievi N01 e N02)
# ===========================================================================

def test_bi_legacy_con_bin_nulli_e_pavimento_relativo():
    """Rilievo N01. Il controesempio di Astra, tre impulsi in 4096 campioni
    con picco a -6 dBFS e 139 bin nulli nella banda: 487,19 con la costante
    assoluta della 0.21.1, 532,30 col pavimento 120 dB sotto il massimo della
    banda. Il cambio è voluto e dichiarato nel CHANGELOG."""
    from scripts.ecoacoustic import compute_bioacoustic_index
    y = np.zeros(4096, dtype=np.float32)
    y[0], y[512], y[1024] = -0.25, 0.5, -0.25
    assert compute_bioacoustic_index(y, SR) == 532.30


@pytest.mark.parametrize("guadagno", [1e-15, 1e-18, 1e-20])
def test_ndsi_e_bi_del_legacy_fino_a_guadagno_1e_20(guadagno):
    """Rilievo N02. Il dominio verificato arriva a guadagno 1e-20; la 0.21.1
    dava BI 0 già a 1e-15, e un pavimento in singola precisione poteva
    azzerarsi e dare un BI NaN."""
    from scripts.ecoacoustic import compute_bioacoustic_index, compute_ndsi
    y = _rumore(5 * SR, seme=3)
    basso = y * np.float32(guadagno)
    assert compute_bioacoustic_index(basso, SR) == compute_bioacoustic_index(y, SR)
    assert compute_ndsi(basso, SR)["ndsi"] == compute_ndsi(y, SR)["ndsi"]



# ===========================================================================
# Passata di Argon sulla 0.22.0 (lotto A0220): bin deboli ai guadagni
# estremi, frequenza massima, commento con ADI e AEI, caveat col
# classificatore (rilievi A02, A12, A14 e A16)
# ===========================================================================

def test_bi_coi_bin_deboli_uguale_a_guadagno_1e_20():
    """Rilievo A02. Un tono e un rumore 100 dB sotto, nella banda del BI: a
    guadagno 1e-20 il quadrato in singola precisione azzerava i bin del
    rumore e il BI scendeva; con lo spettro riscalato resta uguale."""
    from scripts.ecoacoustic import compute_bioacoustic_index
    t = np.arange(5 * SR) / SR
    y = (0.5 * np.sin(2 * np.pi * 4000 * t)
         + 1e-5 * np.random.default_rng(2).standard_normal(t.size)).astype(np.float32)
    assert compute_bioacoustic_index(y * np.float32(1e-20), SR) == compute_bioacoustic_index(y, SR)
    # A 1e-30 i campioni del rumore restano normali in singola precisione; la
    # 0.21.1 e la prima stesura della 0.22.0 davano NDSI e BI 0.
    from scripts.ecoacoustic import compute_ndsi
    rumore = _rumore(10 * SR)
    attenuato = rumore * np.float32(1e-30)
    assert compute_ndsi(attenuato, SR)["ndsi"] == compute_ndsi(rumore, SR)["ndsi"]
    assert compute_bioacoustic_index(attenuato, SR) == compute_bioacoustic_index(rumore, SR)


@pytest.mark.parametrize("backend", ["legacy", "maad"])
def test_guardia_frequenza_massima_meno_infinito_rifiutata(backend):
    """Prova di guardia (rilievo A16). Con max_freq -inf la 0.21.1 alzava già
    ValueError per un caso, perché -inf // passo vale NaN e int(NaN) alza
    ValueError; dalla 0.22.0 il controllo è esplicito."""
    with pytest.raises(ValueError):
        _adi_del_motore(backend)(_rumore(3 * SR), SR, max_freq=float("-inf"))


def test_commento_con_adi_indisponibile():
    """Rilievo A12. Con i quattro indici di base misurati e ADI indisponibile
    in modalità estesa il commento taceva ADI e motivo."""
    from scripts.report_pdf import _eco_radar_commentary
    eco = _eco_letto(adi_aei={"adi": None, "aei": 0.4},
                     unavailable_reason="ritorno non finito di scikit-maad per ADI")
    testo = _eco_radar_commentary(eco)
    assert "ADI non disponibile" in testo and "scikit-maad per ADI" in testo


def test_caveat_sull_acqua_col_classificatore_nel_testo():
    """Rilievo A14. Il testo del caveat nel PDF leggeva la classe e ignorava
    il classificatore che il caveat porta."""
    from scripts.report_pdf import _testo_caveat_acqua
    eco = {"ndsi": {"ndsi": 0.71, "caveat": {"type": "water_dominant_biophony_band",
                                              "water_score": 0.4, "water_label": "Stream",
                                              "biophony_animal_score": 0.02,
                                              "classifier": "PANNs CNN14"}}}
    assert "PANNs CNN14" in _testo_caveat_acqua(eco)
