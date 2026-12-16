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
    """Il radar leggeva un indice mancante come 0, cioè ACI 0, NDSI -1 sul
    bordo antropofonico, H e BI al centro."""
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


def test_maad_riceve_le_sole_bande_intere(monkeypatch):
    """Il wrapper passava a maad fmax 2500 e dichiarava due bande; ora maad
    riceve 2000, le stesse bande di `bands_count`."""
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
    res = compute_adi_aei(_rumore(3 * SR), SR, max_freq=2500.0)
    assert res["bands_count"] == 2
    assert visti == [("adi", 2000.0, 1000.0), ("aei", 2000.0, 1000.0)]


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
                                     "water_score": 0.4, "biophony_animal_score": 0.02}}
    styles = report_styles.build_styles(report_styles.register_fonts())
    celle = str(_build_eco_table(_eco_letto(ndsi=ndsi), styles)._cellvalues)
    assert "Caveat NDSI" in celle and "Water 0.40" in celle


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
    assert _bi_radar(dict(base, bi=2322.0)) == pytest.approx(2322.0 / 4643.99, rel=1e-4)
    assert "BI elevato (1900)" in _eco_radar_commentary(dict(base, bi=1900.0))
    assert "BI elevato" not in _eco_radar_commentary(dict(base, bi=1800.0))


def test_bi_di_maad_della_0211_senza_soglie():
    """Il BI di maad della 0.21.x ha una scala senza soglie tarate: a metà
    raggio, e il commento lo dice al posto della lettura."""
    from scripts.plotting import _bi_radar
    from scripts.report_pdf import _eco_radar_commentary
    eco = {"aci": 300.0, "ndsi": {"ndsi": 0.1}, "h_entropy": {"h_total": 0.6},
           "bi": 25000.0, "bi_unit": "scikit-maad, soundecology"}
    assert _bi_radar(eco) == 0.5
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
