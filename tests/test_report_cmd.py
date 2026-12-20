"""Test del sotto-comando `soundscape report` (v0.3.0).

I test lavorano sulle fixture audio esistenti in `tests/fixtures/`.
Non richiedono `claude` nel PATH: usano `--no-synth` oppure simulano il
fallback.
"""
import json
import pytest
from pathlib import Path

from tests.conftest import FIXTURES_DIR, ensure_fixtures
from scripts import report_cmd as rc
from scripts import comparison_plots as cp


@pytest.fixture(scope="module", autouse=True)
def _fixtures():
    ensure_fixtures()


def summary_completo(versione: str, revisione: str, **cambi) -> dict:
    """Summary valido per il report di corpus (v0.22.0, revisione di Astra
    sulla 0.22.0, rilievi N12-a e N12-d): i blocchi e le chiavi che report,
    grafici e tabelle leggono, coi motori predefiniti. Le prove cambiano un
    campo solo."""
    from scripts import config
    s = {"version": versione, "calc_revision": revisione,
         "metadata": {"filename": "file.wav", "duration_s": 3.0},
         "technical": {"levels": {"dynamic_range_db": 20.0},
                       "lufs": {"integrated_lufs": -23.0}},
         "spectral": {"bands_schafer": {"Mid": {"energy_pct": 50.0}},
                      "timbre": {"spectral_centroid_hz": 1000.0}},
         "ecoacoustic": {"backend_used": config.ECO_BACKEND},
         "semantic": {"enabled": True, "backend": config.SEMANTIC_BACKEND},
         "clap": {"enabled": True}}
    s.update(cambi)
    return s


def test_iter_audio_paths(tmp_path):
    # Crea tre wav fittizi + un txt da ignorare
    (tmp_path / "a.wav").write_bytes(b"RIFF")
    (tmp_path / "b.mp3").write_bytes(b"ID3")
    (tmp_path / "ignoreme.txt").write_text("not audio")
    (tmp_path / "c.flac").write_bytes(b"fLaC")
    paths = rc._iter_audio_paths(tmp_path)
    names = [p.name for p in paths]
    assert set(names) == {"a.wav", "b.mp3", "c.flac"}


def test_summary_cache_valid_true(tmp_path):
    from scripts.version import skill_version
    audio = tmp_path / "file.wav"
    audio.write_bytes(b"x")
    summary = tmp_path / "file_summary.json"
    # v0.19.3: la cache richiede anche la versione compatibile (major.minor);
    # v0.21.1: e la stessa revisione del calcolo.
    from scripts import config
    # v0.22.0 (revisione di Astra sulla 0.21.0, rilievo N12), e il summary
    # completo dei blocchi che il report legge.
    summary.write_text(json.dumps(summary_completo(skill_version(),
                                                   config.REVISIONE_CALCOLO)))
    # Summary è appena scritto quindi è più recente del wav
    import time
    time.sleep(0.01)
    import os
    os.utime(summary, None)  # forza mtime corrente
    assert rc._summary_cache_valid(audio, summary)


def test_summary_cache_invalid_on_version_mismatch(tmp_path):
    """v0.19.3 (C6): un summary di una minor precedente non viene riusato."""
    audio = tmp_path / "file.wav"
    audio.write_bytes(b"x")
    summary = tmp_path / "file_summary.json"
    # Passata di Argon sulla 0.22.0, rilievi A17 e A18, da un summary valido
    # con la sola versione minore cambiata e la revisione del calcolo
    # corrente, così la prova cade togliendo il controllo della minor
    # (verificato con un mutante).
    from scripts import config
    summary.write_text(json.dumps(summary_completo("0.18.0", config.REVISIONE_CALCOLO)))
    import time, os
    time.sleep(0.01)
    os.utime(summary, None)
    assert not rc._summary_cache_valid(audio, summary)


def test_summary_cache_valid_same_minor_different_patch(tmp_path):
    """Una patch della stessa minor con la stessa revisione del calcolo ha
    gli stessi valori, quindi la cache resta valida (dalla v0.21.1 conta la
    revisione del calcolo, non la sola minor)."""
    from scripts import config
    from scripts.version import skill_version
    audio = tmp_path / "file.wav"
    audio.write_bytes(b"x")
    summary = tmp_path / "file_summary.json"
    minor = skill_version().rsplit(".", 1)[0]
    summary.write_text(json.dumps(summary_completo(f"{minor}.99",
                                                   config.REVISIONE_CALCOLO)))
    import time, os
    time.sleep(0.01)
    os.utime(summary, None)
    assert rc._summary_cache_valid(audio, summary)


def test_summary_cache_valid_false_when_audio_newer(tmp_path):
    """v0.22.0 (revisione di Astra sulla 0.22.0, rilievo N12-d), da un
    summary valido, così la prova cade togliendo il controllo del tempo."""
    from scripts import config
    from scripts.version import skill_version
    audio = tmp_path / "file.wav"
    summary = tmp_path / "file_summary.json"
    summary.write_text(json.dumps(summary_completo(skill_version(), config.REVISIONE_CALCOLO)))
    # Tocca l'audio dopo: summary è più vecchio
    import time
    time.sleep(0.02)
    audio.write_bytes(b"x")
    assert not rc._summary_cache_valid(audio, summary)


def test_summary_cache_valid_false_when_missing(tmp_path):
    audio = tmp_path / "file.wav"
    audio.write_bytes(b"x")
    summary = tmp_path / "file_summary.json"
    assert not rc._summary_cache_valid(audio, summary)


@pytest.mark.models
def test_run_corpus_report_smoke(tmp_path):
    """Smoke test: due fixture audio + no_synth, verifica artefatti prodotti.

    Non invoca claude. Verifica che il PDF di corpus viene prodotto con
    placeholder per la sintesi.
    """
    # Prepara corpus con 2 fixture WAV
    corpus_dir = tmp_path / "corpus"
    corpus_dir.mkdir()
    import shutil
    shutil.copy(FIXTURES_DIR / "pink_noise.wav", corpus_dir / "pink_noise.wav")
    shutil.copy(FIXTURES_DIR / "transient_dense.wav", corpus_dir / "transient_dense.wav")

    out_dir = tmp_path / "out"
    meta = rc.run_corpus_report(
        folder=corpus_dir,
        output_dir=out_dir,
        corpus_title="Test Corpus",
        rerun=False,
        yes=True,
        model="opus",
        no_synth=True,
    )

    assert meta["n_files"] == 2
    assert meta["synth_fallback"] is True  # no_synth attivo
    pdf_path = Path(meta["pdf_path"])
    assert pdf_path.exists()
    assert pdf_path.stat().st_size > 20_000  # almeno 20 KB

    # Verifica almeno 4 grafici comparativi (CLAP skippato se no embedding)
    plots_dir = out_dir / "comparison"
    assert plots_dir.exists()
    pngs = list(plots_dir.glob("*.png"))
    assert len(pngs) >= 4

    # Verifica metadata di run
    run_meta_path = out_dir / "corpus_run_metadata.json"
    assert run_meta_path.exists()

    # Verifica prompt salvato
    prompt_path = out_dir / "corpus_synth_prompt.md"
    assert prompt_path.exists()
    prompt_text = prompt_path.read_text(encoding="utf-8")
    assert "Test Corpus" in prompt_text
    assert "{GOLDEN_PATH}" not in prompt_text  # tutti i placeholder risolti
    assert "{CORPUS_TITLE}" not in prompt_text


@pytest.mark.models
def test_merge_markdown_into_pdf(tmp_path):
    """Genera PDF parziale, scrive un markdown fittizio, lancia merge, verifica."""
    corpus_dir = tmp_path / "corpus"
    corpus_dir.mkdir()
    import shutil
    shutil.copy(FIXTURES_DIR / "pink_noise.wav", corpus_dir / "pink_noise.wav")
    shutil.copy(FIXTURES_DIR / "sine_50hz.wav", corpus_dir / "sine_50hz.wav")

    out_dir = tmp_path / "out"
    meta = rc.run_corpus_report(
        folder=corpus_dir,
        output_dir=out_dir,
        corpus_title="Merge Test",
        yes=True,
        no_synth=True,
    )

    pdf_path = Path(meta["pdf_path"])
    size_before = pdf_path.stat().st_size

    # Scrivi un markdown fittizio con contenuti riconoscibili
    md_path = out_dir / "fake_synth.md"
    md_path.write_text(
        "# Sintesi di test\n\n"
        "Questo è un paragrafo che contiene la stringa riconoscibile XYZMERGE123.\n\n"
        "## Sezione 2\n\n"
        "Altro contenuto con accenti: perché, più, già.\n",
        encoding="utf-8"
    )

    new_pdf = rc.merge_markdown_into_pdf(pdf_path, md_path)
    assert new_pdf.exists()

    # Il PDF dovrebbe essere cambiato (contiene ora il testo della sintesi)
    size_after = new_pdf.stat().st_size
    assert size_after != size_before

    # Ricarica metadata
    run_meta = json.loads((out_dir / "corpus_run_metadata.json").read_text())
    assert run_meta["synth_fallback"] is False
    assert run_meta["synth_md_path"] == str(md_path)


# =====================================================================
# v0.21.1, revisione di Astra sulla 0.21.1 (lotto W0211). Ogni prova di
# questa sezione cade sulla 0.21.0 e passa sulla 0.21.1.
# =====================================================================

def _summary_recente(tmp_path, contenuto: dict):
    import os
    import time
    audio = tmp_path / "file.wav"
    audio.write_bytes(b"x")
    summary = tmp_path / "file_summary.json"
    summary.write_text(json.dumps(contenuto))
    time.sleep(0.01)
    os.utime(summary, None)
    return audio, summary


def test_cache_invalida_su_un_summary_della_0210(tmp_path):
    """Rilievo N01 di Astra. La 0.21.1 cambia valori nei casi limite e ha la
    stessa minor della 0.21.0, quindi la regola sulla sola minor riusava i
    summary della 0.21.0 nei report nuovi. v0.22.0 (revisione di Astra sulla
    0.22.0, rilievo N12-d), stessa minor della versione corrente e revisione
    del calcolo diversa, così la prova cade togliendo quel controllo."""
    from scripts import config
    from scripts.version import skill_version
    minor = skill_version().rsplit(".", 1)[0]
    audio, summary = _summary_recente(tmp_path, summary_completo(
        f"{minor}.0", f"{minor}.0-precedente"))
    assert config.REVISIONE_CALCOLO != f"{minor}.0-precedente"
    assert not rc._summary_cache_valid(audio, summary)


def test_cache_invalida_con_un_altro_motore(tmp_path):
    """Rilievo N02 di Astra. Il report analizza col motore predefinito; un
    summary fatto con l'altro motore portava un'altra scala del BI nello
    stesso report."""
    from scripts import config
    from scripts.version import skill_version
    altro = "maad" if config.ECO_BACKEND != "maad" else "legacy"
    audio, summary = _summary_recente(tmp_path, summary_completo(
        skill_version(), config.REVISIONE_CALCOLO,
        ecoacoustic={"backend_used": altro}))
    assert not rc._summary_cache_valid(audio, summary)


def test_radar_di_corpus_con_scale_del_bi_diverse(tmp_path, monkeypatch):
    """Rilievo N02 di Astra. Il radar del report di corpus normalizzava
    insieme BI di scale diverse; ora l'asse resta a metà raggio e lo dice."""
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
    summaries = [
        {"metadata": {"filename": "a.wav"}, "ecoacoustic": {"aci": 600.0, "bi": 22.98, "bi_unit": "dB·kHz",
                                                             "ndsi": {"ndsi": 0.2}, "h_entropy": {"h_total": 0.9}}},
        {"metadata": {"filename": "b.wav"}, "ecoacoustic": {"aci": 500.0, "bi": 111.62,
                                                             "bi_unit": "scikit-maad, soundecology",
                                                             "ndsi": {"ndsi": 0.5}, "h_entropy": {"h_total": 0.8}}},
    ]
    cp.plot_ecoacoustic_radar(cp.extract_entries(summaries), tmp_path / "radar.png")
    assert etichette[3] == "BI n.d. (scale diverse)"
    assert [v[3] for v in tracciati] == [0.5, 0.5]

