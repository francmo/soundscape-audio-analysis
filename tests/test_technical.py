from pathlib import Path
import numpy as np
import pytest

from tests.conftest import FIXTURES_DIR, ensure_fixtures
from scripts.io_loader import load_metadata, load_audio_mono
from scripts.technical import compute_levels, compute_lufs, detect_clipping, detect_dc_offset


@pytest.fixture(scope="module", autouse=True)
def _fixtures():
    ensure_fixtures()


def test_metadata_pink_noise():
    meta = load_metadata(FIXTURES_DIR / "pink_noise.wav")
    assert meta["codec"]
    assert meta["sr"] == 22050
    assert meta["channels"] == 1
    assert 2.5 < meta["duration_s"] < 3.5


def test_levels_pink_noise():
    y, sr = load_audio_mono(FIXTURES_DIR / "pink_noise.wav")
    lvl = compute_levels(y)
    # Peak vicino al livello target -10 dBFS
    assert -12 < lvl["peak_dbfs"] < -5
    # RMS sotto il peak
    assert lvl["rms_dbfs"] < lvl["peak_dbfs"]
    # Dinamica di un rumore costante è bassa
    assert lvl["dynamic_range_db"] < 15


def test_clipping_none():
    y, _ = load_audio_mono(FIXTURES_DIR / "pink_noise.wav")
    clip = detect_clipping(y)
    assert clip["samples"] == 0
    assert clip["verdict"] == "assente"


def test_dc_offset_negligible():
    y, _ = load_audio_mono(FIXTURES_DIR / "pink_noise.wav")
    dc = detect_dc_offset(y)
    assert abs(dc["offset"]) < 0.005
    assert dc["verdict"] == "ok"


def test_lufs_smoke():
    """Smoke test: LUFS deve ritornare un numero ragionevole."""
    lufs = compute_lufs(FIXTURES_DIR / "pink_noise.wav")
    assert lufs.get("integrated_lufs") is not None
    # pink_noise -20 dBFS ~ -25/-30 LUFS
    assert -40 < lufs["integrated_lufs"] < -10



def test_rumore_di_fondo_senza_frame_riempiti():
    """Rilievo R25 della prova pilota: i frame RMS coprono solo il segnale.
    Su un seno stazionario di ampiezza 0,5 il rumore di fondo (P5 dei frame)
    è il livello RMS vero, 20 log10(0,5 / radice di 2) = -9,03 dB, e la
    dinamica è nulla, anche con un file più corto di un frame. La 0.20.0
    riempiva di zeri i frame ai bordi e su 1 s dava -10,98."""
    sr = 22050
    t = np.arange(sr) / sr
    y = (0.5 * np.sin(2 * np.pi * 1000 * t)).astype(np.float32)
    lvl = compute_levels(y)
    assert lvl["noise_floor_db"] == pytest.approx(-9.03, abs=0.1)
    assert lvl["dynamic_range_db"] < 0.1
    corto = compute_levels(y[:2205])
    assert corto["noise_floor_db"] == pytest.approx(-9.03, abs=0.1)



def test_rumore_di_fondo_vede_la_coda_dopo_l_ultimo_frame():
    """Revisione di Astra sulla 0.21.0, rilievo R14: con i soli frame interi
    (center=False) la coda dopo l'ultimo frame restava fuori. Su 5000
    campioni, 4096 a zero e gli ultimi 904 a 1, la prima stesura vedeva un
    solo frame muto (dinamica 0 dB); la finestra finale ancorata alla fine
    porta nei percentili l'evento della coda."""
    y = np.zeros(5000, dtype=np.float32)
    y[4096:] = 1.0
    lvl = compute_levels(y)
    assert lvl["dynamic_range_db"] > 100
