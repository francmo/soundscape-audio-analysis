"""Prove della 0.22.0 su statistiche del benchmark, report di corpus e
profili GRM (revisione di Astra sulla 0.21.0, rilievi R10, N12 e N11).

Le prove nuove cadono sulla 0.21.1 e passano sulla 0.22.0; quelle col nome
che contiene «guardia» passano anche sulla 0.21.1.
"""
from __future__ import annotations

import json
import os
import shutil
import time
from pathlib import Path

import pytest

from scripts import benchmark_stats as bs
from scripts import config
from scripts import report_cmd as rc
from scripts.version import skill_version
from tests.conftest import FIXTURES_DIR, ensure_fixtures


@pytest.fixture(scope="module", autouse=True)
def _fixtures():
    ensure_fixtures()


def _summary_completo(**extra) -> dict:
    s = {"version": skill_version(), "calc_revision": config.REVISIONE_CALCOLO,
         "metadata": {"filename": "file.wav"}, "technical": {}, "spectral": {},
         "ecoacoustic": {}, "semantic": {"enabled": True}, "clap": {"enabled": True}}
    s.update(extra)
    return s


def _summary_recente(tmp_path, contenuto: dict):
    audio = tmp_path / "file.wav"
    audio.write_bytes(b"x")
    summary = tmp_path / "file_summary.json"
    summary.write_text(json.dumps(contenuto))
    time.sleep(0.01)
    os.utime(summary, None)
    return audio, summary


# ===========================================================================
# paired_ttest (rilievo R10)
# ===========================================================================

def test_paired_ttest_lunghezze_diverse_rifiutate():
    """Liste di lunghezze diverse davano p 1, come un confronto valido non
    significativo."""
    with pytest.raises(ValueError):
        bs.paired_ttest([50, 52, 51], [60, 61])


def test_paired_ttest_punteggi_non_finiti_rifiutati():
    with pytest.raises(ValueError):
        bs.paired_ttest([50, float("nan"), 51], [60, 61, 62])


def test_guardia_paired_ttest_una_coppia():
    """Prova di guardia. Con una sola coppia resta la convenzione p 1."""
    pt = bs.paired_ttest([50], [60])
    assert pt.p == 1.0 and pt.significant is False


# ===========================================================================
# Cache del report di corpus (rilievo N12)
# ===========================================================================

def test_cache_invalida_su_un_summary_incompleto(tmp_path):
    """Un JSON recente con la sola versione bastava a saltare l'analisi."""
    audio, summary = _summary_recente(tmp_path, {
        "version": skill_version(), "calc_revision": config.REVISIONE_CALCOLO})
    assert not rc._summary_cache_valid(audio, summary)


@pytest.mark.parametrize("blocco", ["semantic", "clap"])
def test_cache_invalida_con_semantica_o_clap_spenti(tmp_path, blocco):
    audio, summary = _summary_recente(tmp_path, _summary_completo(**{blocco: {"enabled": False}}))
    assert not rc._summary_cache_valid(audio, summary)


def test_cache_invalida_con_vocabolari_diversi(tmp_path):
    """La cache riusava un summary fatto con altri vocabolari CLAP."""
    audio, summary = _summary_recente(tmp_path, _summary_completo(
        clap={"enabled": True, "custom_vocabularies": [{"content_sha256": "aaa"}]}))
    assert not rc._summary_cache_valid(audio, summary, [])
    assert not rc._summary_cache_valid(audio, summary, ["bbb"])
    assert rc._summary_cache_valid(audio, summary, ["aaa"])


def test_guardia_cache_valida_su_un_summary_completo(tmp_path):
    """Prova di guardia. Un summary completo della revisione corrente resta
    valido."""
    audio, summary = _summary_recente(tmp_path, _summary_completo())
    assert rc._summary_cache_valid(audio, summary)


# ===========================================================================
# Report di corpus con un file fallito (rilievo N12)
# ===========================================================================

def test_report_conta_i_soli_file_analizzati(tmp_path, monkeypatch):
    """n_files e durata venivano dalla scansione iniziale, anche con file
    esclusi dal calcolo."""
    from scripts import cli
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    for nome in ("pink_noise.wav", "transient_dense.wav", "sine_50hz.wav"):
        shutil.copy(FIXTURES_DIR / nome, corpus / nome)
    vero = cli._analyze_single

    def analisi(**kw):
        if kw["audio_path"].name == "sine_50hz.wav":
            raise RuntimeError("decodifica fallita")
        return vero(**kw)

    monkeypatch.setattr(cli, "_analyze_single", analisi)
    out = tmp_path / "out"
    meta = rc.run_corpus_report(folder=corpus, output_dir=out, corpus_title="Prova",
                                rerun=True, yes=True, model="opus", no_synth=True)
    assert meta["n_files"] == 2
    assert meta["n_files_requested"] == 3 and meta["n_files_failed"] == 1
    assert meta["failed_files"][0]["file"] == "sine_50hz.wav"
    assert "decodifica fallita" in meta["failed_files"][0]["errore"]
    assert meta["duration_total_s"] == pytest.approx(7.0, abs=0.1)
    salvato = json.loads((out / "corpus_run_metadata.json").read_text(encoding="utf-8"))
    assert salvato["n_files"] == 2
    from pypdf import PdfReader
    testo = PdfReader(meta["pdf_path"]).pages[0].extract_text()
    assert "2 su 3 richiesti" in testo and "sine_50hz.wav" in testo


# ===========================================================================
# Profili audio_derived con la revisione del calcolo (rilievo N11)
# ===========================================================================

def test_profilo_derivato_porta_versione_e_revisione(tmp_path, monkeypatch):
    from scripts import profiles
    monkeypatch.setattr(config, "PROFILES_DIR", tmp_path)
    prof = profiles.build_profile_from_audio(
        [str(FIXTURES_DIR / "pink_noise.wav")], "prova_derivata", {"title": "Prova"})
    assert prof["skill_version"] == skill_version()
    assert prof["calc_revision"] == config.REVISIONE_CALCOLO
    salvato = json.loads((tmp_path / "prova_derivata.json").read_text(encoding="utf-8"))
    assert salvato["calc_revision"] == config.REVISIONE_CALCOLO


@pytest.mark.parametrize("revisione", [None, "0.20.0"])
def test_confronto_segnala_un_profilo_di_un_altra_revisione(revisione):
    from scripts.comparison import compare_to_profile
    profilo = {"id": "x", "title": "X", "author": "A", "year": 2000,
               "source_type": "audio_derived",
               "spectral": {"centroid_hz_mean": 1000.0, "flatness_mean": 0.1,
                            "bands_pct": {"Mid": 50.0}},
               "dynamic": {"dynamic_range_db": 20.0}}
    if revisione:
        profilo["calc_revision"] = revisione
    summary = {"spectral": {"timbre": {"spectral_centroid_hz": 1200.0,
                                       "spectral_flatness": 0.2},
                            "bands_schafer": {"Mid": {"energy_pct": 40.0}}},
               "technical": {"levels": {"dynamic_range_db": 25.0}}}
    out = compare_to_profile(summary, profilo)
    assert "rigenerare" in out["profile_stale"]
    assert "Attenzione" in out["narrative_it"]


def test_guardia_confronto_con_un_profilo_letterario():
    """Prova di guardia. I profili literature_based restano senza avviso."""
    from scripts.comparison import compare_to_profile
    profilo = {"id": "x", "title": "X", "author": "A", "year": 2000,
               "source_type": "literature_based",
               "spectral": {"centroid_hz_mean": 1000.0, "flatness_mean": 0.1,
                            "bands_pct": {"Mid": 50.0}},
               "dynamic": {"dynamic_range_db": 20.0}}
    out = compare_to_profile({"spectral": {}, "technical": {}}, profilo)
    assert "profile_stale" not in out
