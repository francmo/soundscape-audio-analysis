"""Prove della 0.22.0 su clipping, DC offset e picco del file misurati sul
segnale nativo (audit di giugno 2026, confermato dalla revisione di Astra).

Fino alla 0.21.1 clipping e DC offset si misuravano sul downmix a 22050 Hz,
dove un canale tosato accanto a uno pulito restava sotto la soglia e due DC
opposti si annullavano. Le prove nuove cadono sulla 0.21.1 e passano sulla
0.22.0; quelle col nome che contiene «guardia» passano anche sulla 0.21.1.
"""
from __future__ import annotations

import json
import shutil
import subprocess

import numpy as np
import pytest
import soundfile as sf

from scripts import report_styles
from scripts.io_loader import load_audio_mono
from scripts.technical import technical_summary

SR_NATIVO = 44100

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg assente")


def _stereo_tosato(tmp_path):
    """Canale sinistro con un seno tosato a fondo scala, destro quasi muto:
    il downmix arriva a circa 0,5 e resta sotto la soglia di 0,999."""
    t = np.arange(2 * SR_NATIVO) / SR_NATIVO
    sx = np.clip(1.3 * np.sin(2 * np.pi * 440 * t), -1.0, 1.0)
    dx = 0.01 * np.random.default_rng(1).standard_normal(t.size)
    path = tmp_path / "tosato.wav"
    sf.write(path, np.column_stack([sx, dx]), SR_NATIVO, subtype="PCM_16")
    return path


def _stereo_dc_opposti(tmp_path):
    """DC +0,02 a sinistra e -0,02 a destra, che nel downmix si annullano."""
    rng = np.random.default_rng(2)
    n = 2 * SR_NATIVO
    sx = 0.02 + 0.05 * rng.standard_normal(n)
    dx = -0.02 + 0.05 * rng.standard_normal(n)
    path = tmp_path / "dc_opposti.wav"
    sf.write(path, np.column_stack([sx, dx]), SR_NATIVO, subtype="FLOAT")
    return path


# --- Prove nuove, cadono sulla 0.21.1 e passano sulla 0.22.0 ---------------

def test_clipping_di_un_canale_visto_sul_segnale_nativo(tmp_path):
    path = _stereo_tosato(tmp_path)
    y, _ = load_audio_mono(path)
    assert np.max(np.abs(y)) < 0.6  # il dato di partenza, il downmix sta sotto la soglia
    tech = technical_summary(path, y)
    clip = tech["clipping"]
    assert clip["verdict"] == "presente"
    assert clip["per_channel"][0] > 0 and clip["per_channel"][1] == 0
    assert clip["total_samples"] == 2 * 2 * SR_NATIVO
    assert "segnale nativo, 2 canali a 44100 Hz" == clip["source"]


def test_dc_opposti_visti_sul_segnale_nativo(tmp_path):
    path = _stereo_dc_opposti(tmp_path)
    y, _ = load_audio_mono(path)
    assert abs(float(np.mean(y))) < 0.005  # nel downmix i due DC si annullano
    dc = technical_summary(path, y)["dc_offset"]
    assert dc["verdict"] == "da correggere"
    assert abs(dc["offset"]) == pytest.approx(0.02, abs=0.002)
    assert dc["per_channel"][0] == pytest.approx(0.02, abs=0.002)
    assert dc["per_channel"][1] == pytest.approx(-0.02, abs=0.002)


def test_picco_del_file_nei_livelli(tmp_path):
    path = _stereo_tosato(tmp_path)
    y, _ = load_audio_mono(path)
    livelli = technical_summary(path, y)["levels"]
    assert livelli["sample_peak_native_dbfs"] == pytest.approx(0.0, abs=0.01)
    assert livelli["peak_dbfs"] < -4.0  # il picco del segnale di analisi resta il suo


def test_percorso_ffmpeg_e_bundle_coincidono(tmp_path):
    from scripts.io_loader import load_audio_bundle
    from scripts.technical import statistiche_native
    path = _stereo_dc_opposti(tmp_path)
    dati, sr = sf.read(path, always_2d=True, dtype="float32")
    da_ffmpeg = statistiche_native(path)
    in_memoria = statistiche_native(data=dati, sr=sr)
    dal_bundle = load_audio_bundle(path, channels_meta=2, want_panns=False,
                                   want_clap=False)["nativi"]
    for stat in (in_memoria, dal_bundle):
        assert stat["channels"] == da_ffmpeg["channels"] == 2
        assert stat["frames"] == da_ffmpeg["frames"] == 2 * SR_NATIVO
        assert stat["clipped_per_channel"] == da_ffmpeg["clipped_per_channel"]
        assert stat["peak_per_channel"] == pytest.approx(da_ffmpeg["peak_per_channel"], abs=1e-7)
        assert stat["dc_per_channel"] == pytest.approx(da_ffmpeg["dc_per_channel"], abs=1e-9)
    assert da_ffmpeg["sr"] == SR_NATIVO


def test_formato_con_perdita_letto_con_ffmpeg(tmp_path):
    from scripts.technical import statistiche_native
    wav = _stereo_tosato(tmp_path)
    mp3 = tmp_path / "tosato.mp3"
    # Revisione di Astra sulla 0.22.0, rilievo N12, si salta solo se il
    # codificatore manca davvero, e un altro errore fa cadere la prova.
    codificatori = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"],
                                  capture_output=True, text=True).stdout
    if "libmp3lame" not in codificatori:
        pytest.skip("codificatore MP3 assente")
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(wav),
                        "-codec:a", "libmp3lame", "-b:a", "192k", str(mp3)])
    assert r.returncode == 0
    stat = statistiche_native(mp3)
    assert stat["channels"] == 2 and stat["sr"] == SR_NATIVO
    assert stat["frames"] == pytest.approx(2 * SR_NATIVO, abs=3000)
    assert stat["peak_per_channel"][0] > 0.9 > stat["peak_per_channel"][1]


def test_lettura_nativa_non_riuscita_ripiega_sul_downmix(tmp_path):
    y = (0.1 * np.random.default_rng(3).standard_normal(22050)).astype(np.float32)
    tech = technical_summary(tmp_path / "assente.wav", y)
    assert "downmix" in tech["clipping"]["source"]
    assert "downmix" in tech["dc_offset"]["source"]
    assert "sample_peak_native_dbfs" not in tech["levels"]


def test_tabelle_del_pdf_con_picco_del_file_e_canali(tmp_path):
    from scripts.report_pdf import _build_diagnosi_table, _build_livelli_table
    path = _stereo_tosato(tmp_path)
    y, _ = load_audio_mono(path)
    tech = technical_summary(path, y)
    styles = report_styles.build_styles(report_styles.register_fonts())
    livelli = str(_build_livelli_table(tech, styles)._cellvalues)
    assert "Picco del file" in livelli and "frequenza nativa" in livelli
    celle = _build_diagnosi_table(tech, {}, styles)._cellvalues
    # Revisione di Astra sulla 0.22.0, rilievo N12, la riga del clipping da
    # sola, perché «per canale» può venire anche dalla riga del DC.
    clipping = next(str(r[1]) for r in celle if "Clipping" in str(r[0]))
    assert "per canale" in clipping


# --- Prova di guardia, passa anche sulla 0.21.1 ---------------------------

def test_guardia_mono_pulito_senza_difetti(tmp_path):
    rng = np.random.default_rng(4)
    path = tmp_path / "mono.wav"
    sf.write(path, 0.1 * rng.standard_normal(22050 * 2), 22050, subtype="PCM_16")
    y, _ = load_audio_mono(path)
    tech = technical_summary(path, y)
    assert tech["clipping"]["verdict"] == "assente"
    assert tech["clipping"]["samples"] == 0
    assert tech["dc_offset"]["verdict"] == "ok"


# --- Revisione di Astra sulla 0.22.0 (lotto X0220), prove nuove -------------

def test_campioni_non_finiti_rendono_la_diagnosi_non_valutabile():
    """Rilievo N03. Con un NaN nel primo canale il DC valeva NaN, il
    confronto con la soglia era falso e il verdetto usciva «ok» anche col
    secondo canale oltre soglia; ora i non finiti si contano a parte, il DC
    del secondo canale resta misurato e l'esito è «non valutabile»."""
    from scripts.technical import clipping_nativo, dc_offset_nativo, statistiche_native
    dati = np.column_stack([np.zeros(1000), np.full(1000, 0.02)]).astype(np.float32)
    dati[10, 0] = np.nan
    for ordine in (dati, dati[:, ::-1]):
        nat = statistiche_native(data=ordine, sr=SR_NATIVO)
        assert nat["non_finite_samples"] == 1
        dc = dc_offset_nativo(nat)
        assert dc["verdict"] == "non valutabile"
        assert 0.02 in [pytest.approx(v) for v in dc["per_channel"]]
        assert clipping_nativo(nat)["verdict"] == "non valutabile"


def test_ripiego_su_un_downmix_vuoto_non_valutabile(tmp_path):
    """Rilievo N03. Senza campioni il ripiego dava zero campioni tosati e DC
    zero, cioè un verdetto pulito."""
    tech = technical_summary(tmp_path / "assente.wav", np.zeros(0, dtype=np.float32))
    assert tech["clipping"]["verdict"] == "non valutabile"
    assert tech["dc_offset"]["verdict"] == "non valutabile"


def test_flusso_troncato_ed_errori_di_ffmpeg(tmp_path, monkeypatch):
    """Rilievo N04. Un frame incompleto in coda passava come misura valida,
    un errore d'avvio sfuggiva al ripiego, e l'errore di ffmpeg si perdeva."""
    import subprocess as sp
    from scripts import technical
    from scripts.technical import LetturaNativaNonRiuscita, statistiche_native
    path = _stereo_tosato(tmp_path)

    class Processo:
        def __init__(self, dati, codice, errore=b""):
            import io
            self.stdout = io.BytesIO(dati)
            self.codice = codice
            self.errore = errore

        def wait(self):
            return self.codice

        def kill(self):
            pass

    vero = sp.Popen

    def finto(dati, codice, errore=b""):
        # Sostituisce il solo flusso f32le delle statistiche native; gli altri
        # processi (ebur128 del LUFS) restano veri.
        def popen(cmd, *a, **k):
            if "f32le" not in cmd:
                return vero(cmd, *a, **k)
            if errore:
                k["stderr"].write(errore)
            return Processo(dati, codice)
        return popen

    validi = np.zeros((4, 2), dtype="<f4").tobytes()
    monkeypatch.setattr(technical.subprocess, "Popen", finto(validi + b"\x00", 0))
    with pytest.raises(LetturaNativaNonRiuscita, match="troncato"):
        statistiche_native(path, canali=2, sr=SR_NATIVO)
    monkeypatch.setattr(technical.subprocess, "Popen", finto(validi, 1, b"decodifica interrotta"))
    with pytest.raises(LetturaNativaNonRiuscita, match="decodifica interrotta"):
        statistiche_native(path, canali=2, sr=SR_NATIVO)

    def non_parte(cmd, *a, **k):
        if "f32le" not in cmd:
            return vero(cmd, *a, **k)
        raise OSError("eseguibile mancante")
    monkeypatch.setattr(technical.subprocess, "Popen", non_parte)
    y, _ = load_audio_mono(path)
    tech = technical_summary(path, y, canali=2, sr_nativo=SR_NATIVO)
    # Dalla passata di Argon sulla 0.22.0 (rilievo A04) il motivo sta in un
    # campo suo, `fallback_reason`.
    assert "avvio di ffmpeg non riuscito" in tech["clipping"]["fallback_reason"]
    assert "downmix" in tech["dc_offset"]["source"]


def test_soglia_del_conteggio_conservata():
    """Rilievo N06. La soglia del conteggio restava fuori dalle statistiche e
    il blocco del clipping dichiarava quella di serie."""
    from scripts.technical import clipping_nativo, statistiche_native
    nat = statistiche_native(data=np.array([[0.95]], dtype=np.float32), sr=SR_NATIVO, soglia=0.90)
    clip = clipping_nativo(nat)
    assert clip["samples"] == 1 and clip["threshold"] == pytest.approx(0.90)


def test_pdf_e_payload_dicono_l_origine_della_diagnosi(tmp_path, monkeypatch):
    """Rilievo N05. Col ripiego sul downmix il PDF mostrava solo valore ed
    esito, e il payload solo i verdetti."""
    from scripts import technical
    from scripts.report_pdf import _build_diagnosi_table
    from scripts.agent_payload import build_agent_payload
    path = _stereo_tosato(tmp_path)
    vero = technical.subprocess.Popen

    def non_parte(cmd, *a, **k):
        if "f32le" not in cmd:
            return vero(cmd, *a, **k)
        raise OSError("eseguibile mancante")
    monkeypatch.setattr(technical.subprocess, "Popen", non_parte)
    y, _ = load_audio_mono(path)
    tech = technical_summary(path, y, canali=2, sr_nativo=SR_NATIVO)
    styles = report_styles.build_styles(report_styles.register_fonts())
    celle = _build_diagnosi_table(tech, {}, styles)._cellvalues
    esito = {nome: next(str(r[2]) for r in celle if nome in str(r[0]))
             for nome in ("Clipping", "Offset DC")}
    assert "misura sul downmix" in esito["Clipping"]
    assert "misura sul downmix" in esito["Offset DC"]
    payload = build_agent_payload({"technical": tech, "metadata": {"filename": "x.wav"}}, "")
    assert "downmix" in payload["technical"]["clipping_source"]


def test_percorsi_coincidono_oltre_un_blocco_col_difetto_in_coda(tmp_path):
    """Revisione di Astra sulla 0.22.0, rilievo N12. Il confronto fra i
    percorsi passava su conteggi nulli e sotto un blocco; qui 1,2 milioni di
    frame, oltre il blocco di 2^20, con 500 campioni tosati in coda al solo
    canale destro."""
    from scripts.io_loader import load_audio_bundle
    from scripts.technical import statistiche_native
    rng = np.random.default_rng(5)
    n = 1_200_000
    dati = 0.1 * rng.standard_normal((n, 2))
    dati[-500:, 1] = 1.0
    path = tmp_path / "lungo.wav"
    sf.write(path, dati, SR_NATIVO, subtype="PCM_16")
    letti, sr = sf.read(path, always_2d=True, dtype="float32")
    da_ffmpeg = statistiche_native(path)
    for stat in (statistiche_native(data=letti, sr=sr),
                 load_audio_bundle(path, channels_meta=2, want_panns=False,
                                   want_clap=False)["nativi"]):
        assert stat["frames"] == da_ffmpeg["frames"] == n
        assert stat["clipped_per_channel"] == da_ffmpeg["clipped_per_channel"]
        assert stat["peak_per_channel"] == pytest.approx(da_ffmpeg["peak_per_channel"], abs=1e-7)
    assert da_ffmpeg["clipped_per_channel"][1] >= 500


def test_la_cli_usa_le_statistiche_del_bundle(tmp_path, monkeypatch):
    """Revisione di Astra sulla 0.22.0, rilievo N12. Per un WAV la CLI deve
    prendere le statistiche native dal bundle, senza una seconda decodifica
    con ffmpeg."""
    from scripts import cli, technical
    vere = technical.statistiche_native
    chiamate = []

    def spia(path=None, **k):
        chiamate.append("dati" if k.get("data") is not None else "ffmpeg")
        return vere(path, **k)

    monkeypatch.setattr(technical, "statistiche_native", spia)
    wav = _stereo_tosato(tmp_path)
    (tmp_path / "out").mkdir()
    r = cli._analyze_single(audio_path=wav, output_dir=tmp_path / "out", do_semantic=False,
                            do_birdnet=False, ecoacoustic_mode="basic", do_agent=False,
                            multichannel_mode="auto", report_format="json",
                            compare_mode="none", lang="it", do_clap=False,
                            narrative_mode="none", no_graphics=True)
    assert chiamate == ["dati"]
    import json as _json
    summary = _json.loads(open(r["summary_json"], encoding="utf-8").read())
    assert summary["technical"]["clipping"]["verdict"] == "presente"
    assert summary["technical"]["clipping"]["source"].startswith("segnale nativo")


def test_pdf_dal_summary_riletto_con_i_null(tmp_path):
    """Revisione di Astra sulla 0.22.0, rilievo R0210-R12-c. Un offset DC
    null, un elemento null di per_channel e una quota di banda null facevano
    cadere la formattazione numerica del PDF rigenerato dal summary riletto;
    la prima resa dai dati in memoria scriveva invece -inf."""
    from scripts import report_pdf, serialization
    path = _stereo_tosato(tmp_path)
    y, _ = load_audio_mono(path)
    tech = technical_summary(path, y)
    tech["dc_offset"]["offset"] = None
    tech["dc_offset"]["per_channel"] = [None, 0.01]
    tech["lufs"]["true_peak_db"] = float("-inf")
    summary = {"version": "0.22.0", "metadata": {"filename": "tosato.wav", "duration_s": 2.0},
               "technical": tech, "hum": {},
               "spectral": {"bands_schafer": {"Mid": {"energy_pct": None, "energy_db": None,
                                                      "range_hz": [500, 2000]}},
                            "timbre": {}, "onsets": {}, "hifi_lofi": {}},
               "ecoacoustic": {}, "semantic": {"enabled": False}, "clap": {"enabled": False}}
    riletto = json.loads(serialization.dumps(summary))
    for i, s in enumerate((summary, riletto)):
        out = tmp_path / f"r{i}.pdf"
        report_pdf.build_report(summary=s, output_path=out, rank_grm=[], agent_text="",
                                plot_paths={})
        from pypdf import PdfReader
        testo = "".join(p.extract_text() for p in PdfReader(out).pages)
        assert "-inf" not in testo


# --- Passata di Argon sulla 0.22.0 (lotto A0220), prove nuove ---------------

def test_ripiego_con_campioni_non_finiti_non_valutabile(tmp_path, monkeypatch):
    """Rilievo A03. Con la lettura nativa fallita e un NaN nel downmix il
    ripiego dava clipping «assente» e DC «ok»."""
    from scripts import technical
    vero = technical.subprocess.Popen

    def non_parte(cmd, *a, **k):
        if "f32le" not in cmd:
            return vero(cmd, *a, **k)
        raise OSError("eseguibile mancante")
    monkeypatch.setattr(technical.subprocess, "Popen", non_parte)
    path = _stereo_tosato(tmp_path)
    y, _ = load_audio_mono(path)
    y = y.copy()
    y[100] = np.nan
    tech = technical_summary(path, y, canali=2, sr_nativo=SR_NATIVO)
    assert tech["clipping"]["verdict"] == "non valutabile"
    assert tech["dc_offset"]["verdict"] == "non valutabile"
    assert "avvio di ffmpeg" in tech["clipping"]["fallback_reason"]


def test_dati_nativi_vuoti_e_di_tre_dimensioni():
    """Rilievo A03. Un ingresso vuoto dava None e una seconda lettura con
    ffmpeg; tre dimensioni cadevano a metà calcolo."""
    from scripts.technical import clipping_nativo, statistiche_native
    nat = statistiche_native(data=np.zeros((0, 2), dtype=np.float32), sr=SR_NATIVO)
    assert nat["frames"] == 0
    assert clipping_nativo(nat)["verdict"] == "non valutabile"
    with pytest.raises(ValueError):
        statistiche_native(data=np.zeros((2, 2, 2), dtype=np.float32), sr=SR_NATIVO)


def test_pdf_e_payload_col_motivo_del_ripiego(tmp_path, monkeypatch):
    """Rilievo A04. Il motivo del ripiego stava solo in `source` e il PDF lo
    perdeva; il payload non portava i motivi né l'origine del DC."""
    from scripts import technical
    from scripts.agent_payload import build_agent_payload
    from scripts.report_pdf import _build_diagnosi_table
    vero = technical.subprocess.Popen

    def non_parte(cmd, *a, **k):
        if "f32le" not in cmd:
            return vero(cmd, *a, **k)
        raise OSError("eseguibile mancante")
    monkeypatch.setattr(technical.subprocess, "Popen", non_parte)
    path = _stereo_tosato(tmp_path)
    y, _ = load_audio_mono(path)
    tech = technical_summary(path, y, canali=2, sr_nativo=SR_NATIVO)
    styles = report_styles.build_styles(report_styles.register_fonts())
    celle = _build_diagnosi_table(tech, {}, styles)._cellvalues
    clipping = next(str(r[2]) for r in celle if "Clipping" in str(r[0]))
    assert "avvio di ffmpeg non riuscito" in clipping
    payload = build_agent_payload({"technical": tech, "metadata": {"filename": "x.wav"}}, "")
    assert "avvio di ffmpeg" in payload["technical"]["clipping_fallback_reason"]
    assert "downmix" in payload["technical"]["dc_offset_source"]
    assert "sample_peak_native_dbfs" in payload["technical"]


def test_pdf_coi_null_nel_precheck_nell_hum_e_nella_semantica(tmp_path):
    """Rilievo A10. Precheck con LUFS non finito, picchi dell'hum, quote
    semantiche, densità degli eventi, sezioni, parlato e CLAP null facevano
    cadere la formattazione del PDF."""
    from scripts import report_pdf, serialization
    summary = {"version": "0.22.0", "metadata": {"filename": "x.wav", "duration_s": 2.0},
               "technical": {"levels": {}, "lufs": {}, "clipping": {}, "dc_offset": {}},
               "hum": {"peaks": [{"target_hz": 50, "found_hz": None, "magnitude_db": None,
                                  "ratio_db": None, "verdict": "assente"}],
                       "bin_hz": None},
               "spectral": {"bands_schafer": {}, "timbre": {},
                            "onsets": {"events_count": 3, "events_per_sec": None,
                                       "density_label": "rada"},
                            "hifi_lofi": {}},
               "ecoacoustic": {},
               "structure": {"enabled": True, "window_seconds": None,
                             "sections": [{"id": "S1", "t_start_s": None, "t_end_s": None,
                                           "duration_s": None, "signature_label": "x",
                                           "mean_rms_db": None}]},
               "narrative": {"enabled": True,
                             "segments": [{"t_start_s": None, "t_end_s": None,
                                           "text": "segmento"}]},
               "speech": {"enabled": True, "language": "it", "language_probability": None,
                          "duration_speech_s": None, "duration_total_s": None,
                          "segments": []},
               "semantic": {"enabled": True,
                            "precheck": {"requires_normalization": True, "lufs": float("-inf"),
                                         "threshold_lufs": -45, "gain_db": float("inf")},
                            "classifier": {"model_name": "PANNs", "top_global": [],
                                           "top_dominant_frames": [{"name": "Rain", "pct": None}],
                                           "timeline": [{"t_start_s": None, "t_end_s": None,
                                                         "top": []}]}},
               "clap": {"enabled": True, "segment_seconds": None, "top_global": [],
                        "timeline": [{"t_start_s": 0.0, "t_end_s": 10.0,
                                      "top": [{"prompt": "pioggia", "score": None}]}]}}
    riletto = json.loads(serialization.dumps(summary))
    out = tmp_path / "null.pdf"
    report_pdf.build_report(summary=riletto, output_path=out, rank_grm=[], agent_text="",
                            plot_paths={})
    assert out.stat().st_size > 1000


def test_flusso_a_pezzi_dispari_uguale_ai_dati_del_bundle(tmp_path, monkeypatch):
    """Rilievo A17 della passata di Argon. Il flusso di ffmpeg arriva a pezzi
    che tagliano i frame a metà (3, 5, 7, 11, 13 e 1021 byte, mai multipli
    degli 8 byte di un frame stereo); il resto si ricongiunge al pezzo dopo e
    le statistiche coincidono con quelle dei dati letti in un colpo."""
    from itertools import cycle
    from scripts import technical
    from scripts.technical import statistiche_native
    path = _stereo_tosato(tmp_path)
    dati, _ = sf.read(path, dtype="float32", always_2d=True)
    flusso = dati.astype("<f4").tobytes()

    class Pezzi:
        def __init__(self, b):
            self.b, self.i, self.misure = b, 0, cycle([3, 5, 7, 11, 13, 1021])

        def read(self, n):
            k = min(n, next(self.misure))
            out = self.b[self.i:self.i + k]
            self.i += len(out)
            return out

        def close(self):
            pass

    class Processo:
        def __init__(self):
            self.stdout = Pezzi(flusso)

        def wait(self):
            return 0

        def kill(self):
            pass

    vero = technical.subprocess.Popen
    monkeypatch.setattr(technical.subprocess, "Popen",
                        lambda cmd, *a, **k: Processo() if "f32le" in cmd else vero(cmd, *a, **k))
    a_pezzi = statistiche_native(path, canali=2, sr=SR_NATIVO)
    in_un_colpo = statistiche_native(data=dati, sr=SR_NATIVO)
    assert a_pezzi["frames"] == dati.shape[0]
    assert a_pezzi == in_un_colpo
