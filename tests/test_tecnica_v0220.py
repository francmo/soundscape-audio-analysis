"""Prove della 0.22.0 su clipping, DC offset e picco del file misurati sul
segnale nativo (audit di giugno 2026, confermato dalla revisione di Astra).

Fino alla 0.21.1 clipping e DC offset si misuravano sul downmix a 22050 Hz,
dove un canale tosato accanto a uno pulito restava sotto la soglia e due DC
opposti si annullavano. Le prove nuove cadono sulla 0.21.1 e passano sulla
0.22.0; quelle col nome che contiene «guardia» passano anche sulla 0.21.1.
"""
from __future__ import annotations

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
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(wav),
                        "-codec:a", "libmp3lame", "-b:a", "192k", str(mp3)])
    if r.returncode != 0:
        pytest.skip("codificatore MP3 assente")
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
    diagnosi = str(_build_diagnosi_table(tech, {}, styles)._cellvalues)
    assert "per canale" in diagnosi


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
