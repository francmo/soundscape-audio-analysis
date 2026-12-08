import numpy as np
import pytest
from tests.conftest import FIXTURES_DIR, ensure_fixtures
from scripts.io_loader import load_audio_mono
from scripts.spectral import (
    spectral_summary, compute_stft_mean, compute_bands, onset_analysis,
    compute_bands_schafer_alert, compute_timbre, top_peaks,
)


@pytest.fixture(scope="module", autouse=True)
def _fixtures():
    ensure_fixtures()


def test_spectral_summary_pink():
    y, sr = load_audio_mono(FIXTURES_DIR / "pink_noise.wav")
    duration = len(y) / sr
    out = spectral_summary(y, sr, duration)
    # Almeno le 7 bande
    assert set(out["bands_schafer"].keys()) == {
        "Sub-bass", "Bass", "Low-mid", "Mid", "High-mid", "Presence", "Brilliance"
    }
    # Le 7 bande (20 Hz-sr/2) coprono la maggior parte dell'energia audio.
    # Per pink noise una quota resta sotto 20 Hz, accettiamo >50%.
    total = sum(b["energy_pct"] for b in out["bands_schafer"].values())
    assert 50 < total <= 100, f"somma bande anomala: {total}"


def test_bands_dominant_on_sine_50():
    y, sr = load_audio_mono(FIXTURES_DIR / "sine_50hz.wav")
    _S, spec, freqs = compute_stft_mean(y, sr)
    bands = compute_bands(spec, freqs, sr)
    # La banda Sub-bass deve essere dominante
    dominant = max(bands.items(), key=lambda kv: kv[1]["energy_pct"])[0]
    assert dominant == "Sub-bass", f"dominant era {dominant}"


def test_onset_density_label_media_e_densa():
    y1, sr1 = load_audio_mono(FIXTURES_DIR / "pink_noise.wav")
    d1 = len(y1) / sr1
    o1 = onset_analysis(y1, sr1, d1)
    y2, sr2 = load_audio_mono(FIXTURES_DIR / "transient_dense.wav")
    d2 = len(y2) / sr2
    o2 = onset_analysis(y2, sr2, d2)
    # v0.21.0 (rilievo R34 della prova pilota). La prova portava
    # density_label nel nome e non lo leggeva.
    # Revisione di Astra sulla 0.21.0, rilievo R25. La categoria si confronta
    # col tasso non arrotondato, come lo classifica il produttore, e le due
    # fixture devono cadere in categorie diverse (1,0 e 4,75 eventi al
    # secondo, media e densa).
    from scripts.locale_it import categoria_densita
    assert o2["events_per_sec"] > o1["events_per_sec"]
    assert o1["density_label"] == categoria_densita(o1["events_count"] / d1)
    assert o2["density_label"] == categoria_densita(o2["events_count"] / d2)
    assert o1["density_label"] != o2["density_label"]
    # v0.21.1 (passata di Argon, rilievo R16). Anche le etichette attese,
    # perché il confronto con categoria_densita non vedrebbe due soglie
    # scambiate dentro categoria_densita stessa.
    from scripts.locale_it import DENSITA_EVENTI
    assert o1["density_label"] == DENSITA_EVENTI["media"]
    assert o2["density_label"] == DENSITA_EVENTI["densa"]
    # Revisione di Astra sulla 0.21.1, rilievo R16. Anche la parola che il
    # lettore vede, perché uno scambio dei testi nel dizionario passerebbe.
    assert o1["density_label"].startswith("media")
    assert o2["density_label"].startswith("densa")


# =====================================================================
# v0.13.0 (Intervento B dossier P&T): alert sub-bass+bass anomalo.
# =====================================================================


def test_bands_alert_triggers_above_threshold():
    """Quando Sub-bass + Bass > 60%, alert ritorna dict con warning e
    messaggio italiano. Caso scuola: B 41.48 + 40.66 = 82.14%."""
    bands = {
        "Sub-bass": {"energy_pct": 41.48},
        "Bass": {"energy_pct": 40.66},
        "Low-mid": {"energy_pct": 5.0},
        "Mid": {"energy_pct": 5.0},
        "High-mid": {"energy_pct": 4.0},
        "Presence": {"energy_pct": 2.0},
        "Brilliance": {"energy_pct": 1.86},
    }
    alert = compute_bands_schafer_alert(bands)
    assert alert is not None
    assert alert["level"] == "warning"
    assert alert["low_sum_pct"] == pytest.approx(82.14, abs=0.01)
    assert "sub-bass+bass" in alert["message"].lower()
    assert "handling" in alert["message"]


def test_bands_alert_silent_below_threshold():
    """Sotto soglia, alert ritorna None. Caso tipico: A bagno
    domestico, distribuzione bilanciata."""
    bands = {
        "Sub-bass": {"energy_pct": 12.0},
        "Bass": {"energy_pct": 18.0},
        "Low-mid": {"energy_pct": 15.0},
        "Mid": {"energy_pct": 20.0},
        "High-mid": {"energy_pct": 18.0},
        "Presence": {"energy_pct": 10.0},
        "Brilliance": {"energy_pct": 7.0},
    }
    alert = compute_bands_schafer_alert(bands)
    assert alert is None


def test_bands_alert_custom_threshold():
    """Soglia configurabile."""
    bands = {
        "Sub-bass": {"energy_pct": 25.0},
        "Bass": {"energy_pct": 20.0},
    }
    # 45% sub+bass: sotto default 60%, sopra soglia custom 40%
    assert compute_bands_schafer_alert(bands) is None
    assert compute_bands_schafer_alert(bands, threshold_pct=40.0) is not None


def test_spectral_summary_includes_bands_alert_field():
    """spectral_summary deve sempre includere il campo bands_schafer_alert,
    None se sotto soglia. Su pink_noise (distribuzione roughly piatta),
    sub-bass+bass non dovrebbe superare 60%."""
    y, sr = load_audio_mono(FIXTURES_DIR / "pink_noise.wav")
    duration = len(y) / sr
    out = spectral_summary(y, sr, duration)
    assert "bands_schafer_alert" in out
    # v0.21.0 (rilievo R35 della prova pilota). Il docstring promette None
    # sotto soglia e la prova controllava solo la chiave.
    assert out["bands_schafer_alert"] is None


# =====================================================================
# v0.15.0: spectral spread + flux in compute_timbre.
# =====================================================================


def test_timbre_includes_spread_and_flux():
    """compute_timbre ritorna spread e flux con valori non negativi."""
    y, sr = load_audio_mono(FIXTURES_DIR / "pink_noise.wav")
    t = compute_timbre(y, sr)
    assert "spectral_spread_hz" in t and "spectral_flux" in t
    assert t["spectral_spread_hz"] >= 0
    assert t["spectral_flux"] >= 0


def test_timbre_spread_flux_discriminate_noise_vs_sine():
    """Pink noise (banda larga, instabile) deve avere spread e flux
    maggiori di un seno puro (banda stretta, stabile)."""
    yp, srp = load_audio_mono(FIXTURES_DIR / "pink_noise.wav")
    ys, srs = load_audio_mono(FIXTURES_DIR / "sine_50hz.wav")
    tp = compute_timbre(yp, srp)
    ts = compute_timbre(ys, srs)
    assert tp["spectral_spread_hz"] > ts["spectral_spread_hz"]
    assert tp["spectral_flux"] > ts["spectral_flux"]


# =====================================================================
# v0.21.0, rilievi della prova pilota del 30/11/2026. Ogni prova di questa
# sezione cade sulla 0.20.0 e passa sulla 0.21.0.
# =====================================================================


def test_bande_energia_dalla_potenza_media():
    """Rilievi A5 e R19. L'energia di banda è la potenza media nel tempo. Un
    tono continuo in Bass e un tono di ampiezza doppia presente un quarto del
    tempo in Mid hanno la stessa energia, quindi la stessa quota. La 0.20.0
    elevava al quadrato la media delle magnitudini e pesava il tono
    intermittente un quarto."""
    sr = 22050
    t = np.arange(8 * sr) / sr
    acceso = ((t >= 3.0) & (t < 5.0)).astype(np.float64)
    y = 0.1 * np.sin(2 * np.pi * 120 * t) + 0.2 * acceso * np.sin(2 * np.pi * 1000 * t)
    _S, spec, freqs = compute_stft_mean(y.astype(np.float32), sr)
    bands = compute_bands(spec, freqs, sr)
    assert bands["Bass"]["energy_pct"] == pytest.approx(50, abs=2)
    assert bands["Mid"]["energy_pct"] == pytest.approx(50, abs=2)


@pytest.mark.parametrize("sr, banda", [(22050, "Brilliance"), (8000, "High-mid"),
                                       (13600, "Brilliance")])
def test_bande_comprendono_il_bin_di_nyquist(sr, banda):
    """Rilievo A6. La banda che arriva a Nyquist contiene il bin a sr/2, e
    una sola banda lo contiene. Un segnale alternato (frequenza di Nyquist)
    sta tutto lì; la 0.20.0 lasciava fuori il bin."""
    y = (0.5 * (-1.0) ** np.arange(2 * sr)).astype(np.float32)
    _S, spec, freqs = compute_stft_mean(y, sr)
    bands = compute_bands(spec, freqs, sr)
    assert bands[banda]["energy_pct"] > 99
    assert sum(b["energy_pct"] for b in bands.values()) <= 100.01


def test_top_peaks_oltre_i_primi_50_bin():
    """Rilievo A8. Top_peaks scorre tutti i bin in ordine di magnitudine. Con
    un picco largo 80 bin (40 Hz, dentro la deduplicazione di 50 Hz) i 50 bin
    più forti stanno tutti lì; la 0.20.0 guardava solo quelli e restituiva un
    picco, lasciando fuori i quattro picchi stretti."""
    freqs = np.arange(4000) * 0.5
    spectrum = np.full(freqs.size, 1e-3)
    spectrum[(freqs >= 300) & (freqs < 340)] = 10.0
    for f0 in (600, 900, 1200, 1500):
        spectrum[int(f0 / 0.5)] = 1.0
    peaks = top_peaks(spectrum, freqs, k=5)
    assert len(peaks) == 5
    assert sorted(round(p["freq_hz"], -2) for p in peaks)[1:] == [600, 900, 1200, 1500]


def test_bands_alert_scatta_oltre_la_soglia():
    """Rilievo A9. L'allarme scatta oltre la soglia, come dicono docstring e
    config («supera la soglia»). Con Sub-bass più Bass a 60,00 esatti resta
    spento; la 0.20.0 lo accendeva già alla soglia."""
    bands = {"Sub-bass": {"energy_pct": 30.0}, "Bass": {"energy_pct": 30.0}}
    assert compute_bands_schafer_alert(bands) is None
    bands["Bass"]["energy_pct"] = 30.01
    assert compute_bands_schafer_alert(bands) is not None


# =====================================================================
# v0.21.0, revisione di Astra sul diff della prima stesura (lotto V021,
# 08/12/2026). Le prove di questa sezione cadono sulla prima stesura
# (commit 1cd9a83) e passano sulla 0.21.0.
# =====================================================================

def test_bande_pesano_nyquist_come_meta_di_un_bin_interno():
    """Revisione di Astra sulla 0.21.0, rilievo R01. Nello spettro
    monolaterale un bin interno porta anche la frequenza negativa, quindi il
    bin di Nyquist pesa la metà. Un seno a 1 kHz di ampiezza 1 (potenza 0,5)
    e un segnale alternato di ampiezza 0,5 (potenza 0,25) stanno nel
    rapporto 2 a 1; la prima stesura contava il bin di Nyquist per intero."""
    sr = 22050
    t = np.arange(2 * sr) / sr
    y = (np.sin(2 * np.pi * 1000 * t) + 0.5 * (-1.0) ** np.arange(2 * sr)).astype(np.float32)
    _S, spec, freqs = compute_stft_mean(y, sr)
    bands = compute_bands(spec, freqs, sr)
    assert bands["Mid"]["energy_pct"] == pytest.approx(200 / 3, abs=0.5)
    assert bands["Brilliance"]["energy_pct"] == pytest.approx(100 / 3, abs=0.5)


def test_top_peaks_vuoto_sul_silenzio():
    """Revisione di Astra sulla 0.21.0, rilievo R03. Sul silenzio la lista
    dei picchi è vuota; la prima stesura restituiva cinque frequenze di
    magnitudine zero."""
    freqs = np.arange(2049) * (22050 / 4096)
    assert top_peaks(np.zeros(freqs.size), freqs, k=5) == []


def test_banda_dominante_non_determinata_sul_silenzio():
    """Revisione di Astra, rilievo R17. Con tutte le quote a zero la
    narrativa dice «non determinata», come la tabella dei canali dice n.d.;
    prima prendeva la prima banda, Sub-bass."""
    from scripts.narrative import _classify_bands_dominant
    muto = {nome: {"energy_pct": 0.0} for nome in ("Sub-bass", "Bass", "Mid")}
    assert _classify_bands_dominant(muto) == "non determinata"
    assert _classify_bands_dominant({"Sub-bass": {"energy_pct": 0.0},
                                     "Mid": {"energy_pct": 3.0}}) == "Mid"


# Prove di guardia della stessa revisione, che passano anche sulla prima
# stesura e restano contro le regressioni.

def test_spettro_medio_uguale_alla_radice_della_potenza_media():
    """Revisione di Astra, rilievo N06. La somma a blocchi dei quadrati dà lo
    stesso spettro della formula diretta, senza la matrice temporanea.
    Rafforzata nella 0.21.1 (passata di Argon, rilievo R05). Con l'hop di
    serie i 30 s davano 646 frame, un blocco solo da 4096; con hop 64 i frame
    sono 10.336, tre blocchi, e un accumulo che tenesse solo l'ultimo blocco
    cade."""
    sr = 22050
    y = (np.random.default_rng(9).standard_normal(30 * sr) * 0.1).astype(np.float32)
    S, spec, _f = compute_stft_mean(y, sr, hop=64)
    assert S.shape[1] > 2 * 4096
    diretto = np.sqrt(np.mean(S.astype(np.float64) ** 2, axis=1))
    np.testing.assert_allclose(spec, diretto, rtol=1e-5)


def test_spectral_summary_allarme_su_un_segnale_dominato_dalle_basse():
    """Revisione di Astra, rilievo R26. Oltre al caso negativo sul rumore
    rosa, spectral_summary deve portare l'allarme su un segnale dominato
    dalle basse (seno a 40 Hz)."""
    sr = 22050
    t = np.arange(3 * sr) / sr
    y = (0.5 * np.sin(2 * np.pi * 40 * t)).astype(np.float32)
    out = spectral_summary(y, sr, 3.0)
    assert out["bands_schafer_alert"] is not None


# =====================================================================
# v0.21.1, passata di Argon sulla 0.21.0 (lotto R0210). Ogni prova di
# questa sezione cade sulla 0.21.0 e passa sulla 0.21.1.
# =====================================================================

def test_banda_dominante_con_una_quota_non_numerica():
    """Passata di Argon sulla 0.21.0, rilievo R03. Una quota None vale zero;
    la 0.21.0 confrontava None col numero e sollevava TypeError."""
    from scripts.narrative import _classify_bands_dominant
    bande = {"Sub-bass": {"energy_pct": None}, "Mid": {"energy_pct": 3.0}}
    assert _classify_bands_dominant(bande) == "Mid"


def test_allarme_delle_basse_spento_su_una_quota_non_finita():
    """Rilievo R07 di Argon. Con una quota NaN il confronto `<=` era falso e
    l'allarme scattava con «nan%»."""
    bande = {"Sub-bass": {"energy_pct": float("nan")}, "Bass": {"energy_pct": 10.0}}
    assert compute_bands_schafer_alert(bande) is None


def test_top_peaks_salta_i_bin_non_finiti():
    """Rilievo R08 di Argon. Un NaN finiva in testa all'ordinamento
    decrescente e il primo confronto con lo zero chiudeva la lista vuota."""
    freqs = np.arange(2049) * (22050 / 4096)
    spettro = np.zeros(freqs.size)
    for b, a in ((100, 3.0), (500, 2.0), (900, 1.0)):
        spettro[b] = a
    spettro[1500] = np.nan
    picchi = top_peaks(spettro, freqs, k=3)
    assert len(picchi) == 3
    # La media mobile su 5 bin sparge ogni picco su 5 bin uguali, quindi la
    # frequenza può cadere a due bin dal centro (circa 11 Hz).
    for picco, b in zip(picchi, (100, 500, 900)):
        assert abs(picco["freq_hz"] - freqs[b]) < 11


def test_banda_dominante_ignora_le_quote_non_finite():
    """Revisione di Astra sulla 0.21.1, rilievo R03. Con un NaN prima di una
    quota valida la banda restava non determinata, con l'ordine inverso
    usciva Mid, e una quota infinita vinceva su tutte; ora contano le sole
    quote finite e positive, in qualunque ordine."""
    from scripts.narrative import _classify_bands_dominant
    nan, inf = float("nan"), float("inf")
    assert _classify_bands_dominant({"Sub-bass": {"energy_pct": nan}, "Mid": {"energy_pct": 3.0}}) == "Mid"
    assert _classify_bands_dominant({"Mid": {"energy_pct": 3.0}, "Sub-bass": {"energy_pct": nan}}) == "Mid"
    assert _classify_bands_dominant({"Sub-bass": {"energy_pct": inf}, "Mid": {"energy_pct": 3.0}}) == "Mid"
    assert _classify_bands_dominant({"Sub-bass": {"energy_pct": nan}, "Mid": {"energy_pct": None}}) == "non determinata"


def test_allarme_delle_basse_spento_con_valori_infiniti():
    """Revisione di Astra sulla 0.21.1, rilievo R07. Con una quota infinita
    l'allarme usciva con «inf%», con una soglia meno infinito scattava anche
    su quote nulle."""
    assert compute_bands_schafer_alert({"Sub-bass": {"energy_pct": float("inf")},
                                        "Bass": {"energy_pct": 1.0}}) is None
    nulle = {"Sub-bass": {"energy_pct": 0.0}, "Bass": {"energy_pct": 0.0}}
    assert compute_bands_schafer_alert(nulle, threshold_pct=float("-inf")) is None


def test_top_peaks_trova_il_picco_accanto_ai_bin_non_finiti():
    """Revisione di Astra sulla 0.21.1, rilievo R08. Con un NaN su ciascun
    lato del picco tutte le finestre della media mobile che lo contengono
    diventavano NaN e la lista usciva vuota."""
    freqs = np.arange(2049) * (22050 / 4096)
    spettro = np.zeros(freqs.size)
    spettro[100] = 3.0
    spettro[99] = spettro[101] = np.nan
    picchi = top_peaks(spettro, freqs, k=1)
    assert len(picchi) == 1 and abs(picchi[0]["freq_hz"] - freqs[100]) < 11


# Prove di guardia della stessa passata, che passano anche sulla 0.21.0;
# ognuna cade su un mutante mirato del codice (esiti nella candidatura).

def test_tabella_di_corpus_senza_banda_dominante_sul_silenzio():
    """Prova di guardia (passata di Argon sulla 0.21.0, rilievo R11). La
    tabella di corpus dice n.d. sul silenzio dalla 0.21.0, e la prova che lo
    controlla mancava; la prova sul silenzio guardava la sola narrativa."""
    from scripts import report_styles
    from scripts.report_pdf import _corpus_metadata_table
    muto = {n: {"energy_pct": 0.0} for n in ("Sub-bass", "Bass", "Mid")}
    summaries = [{"metadata": {"filename": "muto.wav"}, "spectral": {"bands_schafer": muto}},
                 {"metadata": {"filename": "tono.wav"},
                  "spectral": {"bands_schafer": dict(muto, Mid={"energy_pct": 90.0})}}]
    stili = report_styles.build_styles(report_styles.register_fonts())
    tabella = _corpus_metadata_table({}, summaries, stili)
    colonna = [getattr(riga[5], "text", riga[5]) for riga in tabella._cellvalues[1:]]
    assert colonna == ["n.d.", "Mid"]


def test_bande_pesano_la_componente_continua_come_meta():
    """Prova di guardia (passata di Argon sulla 0.21.0, rilievo R11). Il bin
    di DC pesa la metà, come quello di Nyquist, e le quote si calcolano
    sull'energia totale, componente continua compresa. Seno a 1 kHz di
    ampiezza 1 (potenza 0,5) più componente continua 0,5 (potenza 0,25), Mid
    al 66,67 per cento; col bin di DC a peso pieno 54,63."""
    sr = 22050
    t = np.arange(4 * sr) / sr
    y = (0.5 + np.sin(2 * np.pi * 1000 * t)).astype(np.float32)
    _S, spec, freqs = compute_stft_mean(y, sr)
    assert compute_bands(spec, freqs, sr)["Mid"]["energy_pct"] == pytest.approx(200 / 3, abs=0.5)
