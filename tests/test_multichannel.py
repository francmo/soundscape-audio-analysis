import numpy as np
import pytest
import soundfile as sf
from tests.conftest import FIXTURES_DIR, ensure_fixtures
from scripts.io_loader import load_audio_multichannel
from scripts.multichannel import multichannel_summary


@pytest.fixture(scope="module", autouse=True)
def _fixtures():
    ensure_fixtures()


def test_multichannel_714():
    mc = load_audio_multichannel(FIXTURES_DIR / "multichannel_714.wav")
    assert mc["n_channels"] == 12
    assert mc["layout"] == "7.1.4"
    summary = multichannel_summary(mc)
    per_ch = summary["per_channel"]
    labels = [r["label"] for r in per_ch]
    assert labels[0] == "L"
    assert labels[1] == "R"
    assert labels[3] == "LFE"
    assert "Tfl" in labels
    assert "Trr" in labels
    comp = summary["comparison"]
    assert comp["loudest_channel"]
    assert comp["quietest_channel"]


def test_load_multichannel_resample_44100_to_48000_no_off_by_one(tmp_path):
    """Regressione v0.4.1: file stereo 44100 Hz risampleato a 48000 Hz non
    deve piu' scatenare ValueError da off-by-one della pre-allocazione.

    Durata ~88 sec per riprodurre il crash originale con input length che
    genera int(n * 48000/44100) = N e librosa che restituisce N+1.

    v0.21.0 (rilievo A24 della prova pilota). 88 s a 44100 Hz fanno un
    rapporto esatto (4.224.000 campioni a 48000 Hz) e non esercitavano il
    caso; un campione in più rende il rapporto non intero, e una
    preallocazione senza allineamento torna a cadere.
    """
    sr_orig = 44100
    sr_target = 48000
    duration_s = 88.0
    n = int(duration_s * sr_orig) + 1
    rng = np.random.default_rng(42)
    data = (rng.standard_normal((n, 2)) * 0.05).astype(np.float32)
    wav_path = tmp_path / "stereo_44k.wav"
    sf.write(str(wav_path), data, sr_orig)

    mc = load_audio_multichannel(wav_path, sr=sr_target)
    assert mc["sr"] == sr_target
    assert mc["n_channels"] == 2
    expected = int(n * sr_target / sr_orig)
    assert abs(len(mc["channels"][0]) - expected) <= 2
    # I due canali devono avere la stessa lunghezza dopo l'allineamento
    assert len(mc["channels"][0]) == len(mc["channels"][1])
    # Anche il downmix deve essere coerente
    assert len(mc["downmix_mono"]) == len(mc["channels"][0])


def test_load_multichannel_no_resample_when_sr_matches(tmp_path):
    """Se sr_orig == target sr, la funzione non deve risamplare e deve
    restituire esattamente gli stessi campioni del file originale."""
    sr = 48000
    n = int(2.0 * sr)
    rng = np.random.default_rng(7)
    data = (rng.standard_normal((n, 2)) * 0.05).astype(np.float32)
    wav_path = tmp_path / "stereo_48k.wav"
    # subtype FLOAT per preservare i float32 bit-wise (default WAV e' PCM_16)
    sf.write(str(wav_path), data, sr, subtype="FLOAT")

    mc = load_audio_multichannel(wav_path, sr=sr)
    assert mc["sr"] == sr
    assert len(mc["channels"][0]) == n
    assert len(mc["channels"][1]) == n
    # Verifica bit-wise che i dati siano invariati (nessun resample applicato)
    np.testing.assert_array_equal(mc["channels"][0], data[:, 0])
    np.testing.assert_array_equal(mc["channels"][1], data[:, 1])



def test_canale_muto_senza_banda_dominante():
    """Rilievo R28 della prova pilota. Un canale muto non ha banda dominante.
    La 0.20.0 prendeva la prima banda a parità di zeri e lo dichiarava
    Sub-bass."""
    from scripts.multichannel import analyze_channels
    sr = 22050
    t = np.arange(sr) / sr
    tono = (0.3 * np.sin(2 * np.pi * 1000 * t)).astype(np.float32)
    res = analyze_channels([tono, np.zeros(sr, dtype=np.float32)], sr, "stereo")
    assert res[0]["dominant_band"] == "Mid"
    assert res[1]["dominant_band"] is None


def test_canale_con_energia_fuori_dalle_bande_senza_banda_dominante():
    """Passata di Argon sulla 0.21.0, rilievo R03. Un canale con un tono a
    22 kHz, campionato a 48 kHz, ha campioni diversi da zero e tutte le
    quote delle sette bande a zero; la 0.21.0 guardava i campioni e lo
    dichiarava Sub-bass, mentre narrativa e tabella di corpus dicono non
    determinata."""
    from scripts.multichannel import analyze_channels
    sr = 48000
    t = np.arange(2 * sr) / sr
    alto = (0.3 * np.sin(2 * np.pi * 22000 * t)).astype(np.float32)
    res = analyze_channels([alto], sr, "mono")
    assert all(v["energy_pct"] == 0.0 for v in res[0]["bands_schafer"].values())
    assert res[0]["dominant_band"] is None
