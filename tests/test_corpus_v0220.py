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
    """Summary valido per il report di corpus, un campo solo cambiato per
    prova (revisione di Astra sulla 0.22.0, rilievi N12-a e N12-d). Scritto
    qui per intero, così la prova gira anche sulla copia della 0.21.1."""
    s = {"version": skill_version(), "calc_revision": config.REVISIONE_CALCOLO,
         "metadata": {"filename": "file.wav", "duration_s": 3.0},
         "technical": {"levels": {"dynamic_range_db": 20.0},
                       "lufs": {"integrated_lufs": -23.0}},
         "spectral": {"bands_schafer": {"Mid": {"energy_pct": 50.0}},
                      "timbre": {"spectral_centroid_hz": 1000.0}},
         "ecoacoustic": {"backend_used": config.ECO_BACKEND},
         "semantic": {"enabled": True, "backend": config.SEMANTIC_BACKEND},
         "clap": {"enabled": True}}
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


@pytest.mark.parametrize("cambio", [
    {"semantic": {"enabled": False, "backend": "panns"}},
    {"clap": {"enabled": False}},
    {"clap": {"enabled": "false"}},
    {"semantic": {"enabled": True, "backend": "yamnet"}},
    {"technical": {}},
    {"spectral": {"bands_schafer": {"Mid": None}, "timbre": {}}},
    {"ecoacoustic": {}},
    {"metadata": {"filename": "altro.wav", "duration_s": 3.0}},
])
def test_cache_invalida_su_un_summary_non_valido(tmp_path, cambio):
    """Revisione di Astra sulla 0.21.0, rilievo N12, e sulla 0.22.0, rilievo
    N12-a. Un campo solo cambiato rispetto a un summary valido: semantica o
    CLAP spente, anche con «false» come stringa, backend YAMNet mentre il PDF
    dichiara PANNs, blocchi vuoti, bande con una voce nulla, motore non
    dichiarato, summary di un altro file."""
    audio, summary = _summary_recente(tmp_path, _summary_completo(**cambio))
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

@pytest.mark.models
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
    # Revisione di Astra sulla 0.22.0, rilievo N12-c. La durata del report
    # viene dai summary rappresentati anche quando la stima iniziale manca.
    monkeypatch.setattr(rc, "_estimate_duration_s", lambda p: 0.0)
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
    assert "Durata totale: 7 s" in testo


# ===========================================================================
# Profili audio_derived con la revisione del calcolo (rilievo N11)
# ===========================================================================

def test_profilo_derivato_porta_versione_e_revisione(tmp_path, monkeypatch):
    from scripts import profiles
    monkeypatch.setattr(config, "PROFILES_DIR", tmp_path)
    prof = profiles.build_profile_from_audio(
        [str(FIXTURES_DIR / "pink_noise.wav")], "prova_derivata",
        {"title": "Prova", "author": "A", "year": 2026})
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


def test_report_fermo_su_nomi_di_uscita_uguali(tmp_path, monkeypatch):
    """Revisione di Astra sulla 0.22.0, rilievo N12-b. «a b.wav» e «a_b.wav»
    scrivevano lo stesso summary, e il report poteva rappresentare due volte
    lo stesso audio; ora si ferma prima dell'analisi e li elenca."""
    import click
    from scripts import cli
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    for nome in ("a b.wav", "a_b.wav"):
        shutil.copy(FIXTURES_DIR / "pink_noise.wav", corpus / nome)

    def analisi(**kw):
        raise RuntimeError("analisi da non eseguire")

    monkeypatch.setattr(cli, "_analyze_single", analisi)
    with pytest.raises(click.ClickException, match="stesso nome di uscita"):
        rc.run_corpus_report(folder=corpus, output_dir=tmp_path / "out", corpus_title="Prova",
                             rerun=True, yes=True, model="opus", no_synth=True)


def test_radar_di_corpus_estremi_sui_soli_valori_misurati(tmp_path, monkeypatch):
    """Revisione di Astra sulla 0.22.0, rilievo W0211-R09-b. Il radar di
    corpus metteva 0 al posto di un valore mancante prima di calcolare
    minimo e massimo; con ACI 100, 200 e mancante i raggi erano 0,5, 1 e 0,
    ora 0, 1 e metà raggio, col titolo che lo dichiara."""
    from matplotlib.projections.polar import PolarAxes
    from scripts import comparison_plots as cp
    tracciati, titoli = [], []
    orig_plot, orig_titolo = PolarAxes.plot, PolarAxes.set_title

    def cattura_plot(self, *a, **k):
        tracciati.append(list(a[1]))
        return orig_plot(self, *a, **k)

    def cattura_titolo(self, testo, *a, **k):
        titoli.append(testo)
        return orig_titolo(self, testo, *a, **k)

    monkeypatch.setattr(PolarAxes, "plot", cattura_plot)
    monkeypatch.setattr(PolarAxes, "set_title", cattura_titolo)
    summaries = [{"metadata": {"filename": f"{n}.wav"},
                  "ecoacoustic": {"aci": aci, "bi": 10.0, "bi_unit": "dB·kHz",
                                  "ndsi": {"ndsi": 0.1}, "h_entropy": {"h_total": 0.5}}}
                 for n, aci in (("a", 100.0), ("b", 200.0), ("c", None))]
    cp.plot_ecoacoustic_radar(cp.extract_entries(summaries), tmp_path / "radar.png")
    assert [t[0] for t in tracciati] == pytest.approx([0.0, 1.0, 0.5])
    assert "1 valore non disponibile" in titoli[-1]


@pytest.mark.parametrize("alpha", [0.0, 1.0, float("inf"), float("nan"), "x"])
def test_paired_ttest_alpha_fuori_dominio(alpha):
    """Revisione di Astra sulla 0.22.0, rilievo V021-R10. Con alpha infinito
    old=[0, 0], new=[0, 1] usciva significativo."""
    with pytest.raises(ValueError):
        bs.paired_ttest([0, 0, 1], [0, 1, 1], alpha=alpha)


def test_paired_ttest_esito_non_finito_e_un_errore(monkeypatch):
    """Revisione di Astra sulla 0.22.0, rilievo V021-R10. Un NaN di SciPy
    usciva come confronto valido con p 1."""
    from types import SimpleNamespace
    from scipy import stats
    monkeypatch.setattr(stats, "ttest_rel",
                        lambda b, a: SimpleNamespace(statistic=float("nan"), pvalue=float("nan")))
    with pytest.raises(ValueError):
        bs.paired_ttest([50, 52, 51], [60, 59, 63])


def test_profilo_derivato_senza_null_e_validato(tmp_path, monkeypatch):
    """Revisione di Astra sulla 0.22.0, rilievo V021-N11-a. Con file tutti
    sotto due finestre aci e ndsi uscivano null, e senza anno year e
    tradition null, contro i tipi dello schema."""
    import numpy as np
    import soundfile as sf
    from scripts import profiles
    monkeypatch.setattr(config, "PROFILES_DIR", tmp_path)
    corto = tmp_path / "corto.wav"
    sf.write(corto, (0.1 * np.random.default_rng(1).standard_normal(1000)).astype(np.float32), 22050)
    prof = profiles.build_profile_from_audio([str(corto)], "corto",
                                             {"title": "Corto", "author": "A", "year": 2026})
    assert "aci" not in prof.get("ecoacoustic", {}) and "ndsi" not in prof.get("ecoacoustic", {})
    assert "tradition" not in prof
    assert profiles.validate_profile(prof) == []
    assert profiles.validate_profile(dict(prof, year=None)) != []
    # L'anno resta obbligatorio, come nel comando `profile build`.
    with pytest.raises(ValueError, match="year"):
        profiles.build_profile_from_audio([str(corto)], "senza_anno", {"title": "X"})


def test_pdf_del_confronto_dice_le_fonti_e_la_revisione_superata(tmp_path):
    """Revisione di Astra sulla 0.22.0, rilievo V021-N11-b. Il riquadro
    attribuiva ogni profilo alla letteratura e la tabella ignorava la
    revisione superata, che restava solo nella narrativa del primo posto."""
    from scripts import report_pdf, report_styles
    styles = report_styles.build_styles(report_styles.register_fonts())
    rank = [{"profile_title": "A", "profile_author": "x", "cosine_distance": 0.1,
             "source_type": "literature_based", "narrative_it": ""},
            {"profile_title": "B", "profile_author": "y", "cosine_distance": 0.2,
             "source_type": "audio_derived", "profile_stale": "superata", "narrative_it": ""}]
    celle = str(report_pdf._build_confronto_grm_block(rank, styles)[0]._cellvalues)
    assert "revisione superata" in celle
    from pypdf import PdfReader
    out = tmp_path / "grm.pdf"
    report_pdf.build_report(summary={"metadata": {"filename": "x.wav"}, "technical": {},
                                     "spectral": {}, "ecoacoustic": {}, "semantic": {},
                                     "clap": {}},
                            output_path=out, rank_grm=rank, agent_text="", plot_paths={})
    testo = "".join(p.extract_text() for p in PdfReader(out).pages)
    assert "derivati da audio" in testo


def test_tabulate_tiene_i_punteggi_nulli_e_scarta_le_radici_non_oggetto(tmp_path):
    """Revisione di Astra sulla 0.22.0, rilievi N09 e N10. Un punteggio
    misurato di 0,0 lasciava la cella vuota (con due campioni a 0,0 e 0,4 la
    mediana era 0,4), e un summary con radice null fermava tabulate."""
    import csv
    from scripts.corpus_csv import run_tabulate
    cartella = tmp_path / "corpus" / "g"
    cartella.mkdir(parents=True)
    base = {"version": skill_version(), "calc_revision": config.REVISIONE_CALCOLO,
            "metadata": {"duration_s": 3.0}, "technical": {}, "spectral": {},
            "ecoacoustic": {"backend_used": "legacy"}, "clap": {}}
    for nome, punteggio in (("a", 0.0), ("b", 0.4)):
        dati = dict(base, semantic={"classifier": {"top_global": [{"name": "Rain", "score": punteggio}]}})
        (cartella / f"{nome}_summary.json").write_text(json.dumps(dati), encoding="utf-8")
    (cartella / "c_summary.json").write_text("null", encoding="utf-8")
    out = run_tabulate(tmp_path / "corpus", group_by_parent=True)
    campioni = list(csv.DictReader(open(out["campioni"], encoding="utf-8")))
    assert sorted(r["panns_score"] for r in campioni) == ["0.0", "0.4"]
    gruppi = list(csv.DictReader(open(out["gruppi"], encoding="utf-8")))
    assert float(gruppi[0]["panns_score"]) == pytest.approx(0.2)


def test_payload_ridotto_maschera_il_nome_del_file(tmp_path):
    """Revisione di Astra sulla 0.22.0, rilievo N08. La CLI passa all'agente
    il payload ridotto, dove il nome del file sta in `file.name`, e la
    maschera copriva solo `metadata`."""
    from scripts.agent_bridge import AGENT_PAYLOAD_MASK, _sanitize_summary_for_agent
    from scripts.agent_payload import write_agent_payload
    payload = tmp_path / "x_agent_payload.json"
    write_agent_payload({"metadata": {"filename": "Vicolo_dei_Mori_2026.wav"}}, "", payload)
    out = _sanitize_summary_for_agent(payload)
    try:
        testo = out.read_text(encoding="utf-8")
        assert "Vicolo_dei_Mori" not in testo and AGENT_PAYLOAD_MASK in testo
    finally:
        if out != payload:
            out.unlink(missing_ok=True)


# ===========================================================================
# Passata di Argon sulla 0.22.0 (lotto A0220): grafici, cache, collisioni,
# durata, annotazione, profili, tabulate (rilievi A05-A09, A11, A13, A15,
# A17 e A21)
# ===========================================================================

def test_heatmap_scrive_nd_per_una_quota_mancante(tmp_path, monkeypatch):
    """Rilievo A05. Una quota null diventava NaN e la cella scriveva «nan»
    bianco su bianco."""
    import matplotlib.axes
    from scripts import comparison_plots as cp
    testi = []
    orig = matplotlib.axes.Axes.text

    def cattura(self, x, y, s, *a, **k):
        testi.append((s, k.get("color")))
        return orig(self, x, y, s, *a, **k)

    monkeypatch.setattr(matplotlib.axes.Axes, "text", cattura)
    summaries = [{"metadata": {"filename": "a.wav"}, "spectral": {"bands_schafer": {
        "Mid": {"energy_pct": None}, "Bass": {"energy_pct": 40.0}}}}]
    cp.plot_schafer_heatmap(cp.extract_entries(summaries), tmp_path / "h.png")
    assert ("n.d.", cp.FG_ON_LIGHT) in testi
    assert not any(t == "nan" for t, _ in testi)


def test_barre_di_corpus_con_nd_per_lufs_e_dinamica_mancanti(tmp_path, monkeypatch):
    """Rilievo A06. Un LUFS o una gamma dinamica null diventavano 0, una barra
    inventata; ora la barra manca e l'etichetta è n.d."""
    import matplotlib.axes
    from scripts import comparison_plots as cp
    testi = []
    orig = matplotlib.axes.Axes.text

    def cattura(self, x, y, s, *a, **k):
        testi.append(s)
        return orig(self, x, y, s, *a, **k)

    monkeypatch.setattr(matplotlib.axes.Axes, "text", cattura)
    summaries = [{"metadata": {"filename": f"{n}.wav"},
                  "technical": {"lufs": {"integrated_lufs": v}, "levels": {"dynamic_range_db": v}}}
                 for n, v in (("a", None), ("b", -20.0))]
    voci = cp.extract_entries(summaries)
    cp.plot_lufs_bar(voci, tmp_path / "l.png")
    cp.plot_dynamic_range_bar(voci, tmp_path / "d.png")
    assert testi.count(" n.d.") == 2


def test_radar_di_corpus_con_ndsi_non_numerico(tmp_path):
    """Rilievo A06. Uno NDSI booleano passava come 1 e una stringa faceva
    cadere il radar prima della normalizzazione."""
    from scripts import comparison_plots as cp
    summaries = [{"metadata": {"filename": f"{n}.wav"},
                  "ecoacoustic": {"aci": 100.0, "bi": 10.0, "bi_unit": "dB·kHz",
                                  "ndsi": {"ndsi": v}, "h_entropy": {"h_total": 0.5}}}
                 for n, v in (("a", True), ("b", "n.d."), ("c", 0.2))]
    assert cp.plot_ecoacoustic_radar(cp.extract_entries(summaries), tmp_path / "r.png").exists()


def test_cache_con_vocabolari_di_tipo_errato_e_percorso_diverso(tmp_path):
    """Rilievi A07 e A08. Un intero in custom_vocabularies faceva cadere il
    comando, e con una cartella di uscita condivisa un omonimo di un'altra
    cartella passava la cache."""
    audio, summary = _summary_recente(tmp_path, _summary_completo(
        clap={"enabled": True, "custom_vocabularies": 3}))
    assert not rc._summary_cache_valid(audio, summary)
    altro = tmp_path / "altra" / "file.wav"
    altro.parent.mkdir()
    altro.write_bytes(b"x")
    audio, summary = _summary_recente(tmp_path, _summary_completo(
        metadata={"filename": "file.wav", "duration_s": 3.0, "path": str(altro)}))
    assert not rc._summary_cache_valid(audio, summary)


def test_collisione_ignorando_le_maiuscole(tmp_path, monkeypatch):
    """Rilievo A08. «Brano» e «brano» sono lo stesso file sul file system di
    serie di macOS e passavano il controllo; il controllo ora sta prima
    della stima e della conferma."""
    import click
    from scripts import cli
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    shutil.copy(FIXTURES_DIR / "pink_noise.wav", corpus / "Brano.wav")
    shutil.copy(FIXTURES_DIR / "pink_noise.wav", corpus / "brano.flac")
    monkeypatch.setattr(rc, "_estimate_duration_s",
                        lambda p: (_ for _ in ()).throw(AssertionError("stima eseguita")))
    with pytest.raises(click.ClickException, match="stesso nome di uscita"):
        rc.run_corpus_report(folder=corpus, output_dir=tmp_path / "out", corpus_title="Prova",
                             rerun=True, yes=True, model="opus", no_synth=True)


def test_durata_del_corpus_uguale_in_copertina_e_nel_prompt():
    """Rilievo A09. La copertina diceva 7 s e il prompt di sintesi 0 min;
    59,6 s usciva 60 s."""
    from scripts.utils import durata_totale
    assert durata_totale(7.0) == "7 s" and durata_totale(59.6) == "1 min"
    import inspect
    from scripts import report_pdf, report_synthesizer
    assert "durata_totale" in inspect.getsource(report_synthesizer.build_synth_prompt)
    assert report_pdf._fmt_total_duration(7.0) == "7 s"


def test_enrich_annotazione_con_audio_non_oggetto_e_provvisorio_tolto(tmp_path, monkeypatch):
    """Rilievo A11. Un blocco audio diverso da un oggetto alzava TypeError dal
    validatore, e un errore di scrittura lasciava il file provvisorio."""
    import os
    from scripts.interchange import enrich_annotation_file
    from scripts.load_annotation import AnnotationSchemaError
    base = {"schemaVersion": "1.0", "id": "x", "audio": 3,
            "metadata": {"language": "it", "startedAt": "2026-12-16T19:00:00Z"},
            "annotations": []}
    ann = tmp_path / "a.annotation.json"
    ann.write_text(json.dumps(base), encoding="utf-8")
    with pytest.raises(AnnotationSchemaError, match="audio"):
        enrich_annotation_file(ann, {"version": "0.22.0"})
    base["audio"] = {"filename": "x.wav", "durationSeconds": 1.0, "sampleRate": 22050,
                     "channels": 1}
    ann.write_text(json.dumps(base), encoding="utf-8")

    def rotto(*a, **k):
        raise OSError("disco pieno")
    monkeypatch.setattr(os, "replace", rotto)
    with pytest.raises(OSError):
        enrich_annotation_file(ann, {"version": "0.22.0"})
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.annotation.json"]


def test_enrich_tiene_gli_scalari_numpy_e_il_ripiego_del_punteggio():
    """Rilievo A11. Gli scalari numpy restavano fuori dai campi numerici, e un
    punteggio presente a None saltava il ripiego su similarity."""
    import numpy as np
    from scripts.interchange import build_analysis_block
    blocco = build_analysis_block({
        "technical": {"levels": {"peak_dbfs": np.float32(-3.5)}, "lufs": {}},
        "clap": {"top_global": [{"label": "mare", "score": None, "similarity": 0.4}]}})
    assert blocco["levels"]["peakDb"] == pytest.approx(-3.5)
    assert blocco["tags"] == [{"label": "mare", "score": 0.4, "source": "clap"}]


def test_profilo_con_valori_non_finiti_e_anni_non_validi(tmp_path, monkeypatch):
    """Rilievo A13. Un NaN contaminava media e bande, un anno None alzava
    TypeError e un booleano diventava l'anno 1."""
    from scripts import profiles
    monkeypatch.setattr(config, "PROFILES_DIR", tmp_path)
    import scripts.profiles as pr
    originale = pr.build_profile_from_audio

    with pytest.raises(ValueError, match="anno"):
        originale([str(FIXTURES_DIR / "pink_noise.wav")], "x", {"title": "X", "year": "duemila"})
    with pytest.raises(ValueError):
        originale([str(FIXTURES_DIR / "pink_noise.wav")], "x", {"title": "X", "year": True})
    assert profiles.validate_profile({"id": "x", "title": "X", "author": "A", "year": 2000,
                                      "source_type": "audio_derived", "spectral": 3,
                                      "dynamic": {}}) == ["spectral deve essere un oggetto"]


def _paragrafi(flowable):
    """Frammenti di testo di tutti i Paragraph dentro un flowable annidato."""
    from reportlab.platypus import Paragraph
    if isinstance(flowable, Paragraph):
        return list(flowable.frags)
    figli = getattr(flowable, "_content", None) or []
    righe = getattr(flowable, "_cellvalues", None) or []
    out = []
    for f in figli:
        out += _paragrafi(f)
    for riga in righe:
        for cella in riga:
            for c in (cella if isinstance(cella, (list, tuple)) else [cella]):
                out += _paragrafi(c)
    return out


def test_tabella_grm_con_fonte_mancante_e_testo_da_proteggere():
    """Rilievo A15. Una fonte None con la revisione superata alzava TypeError,
    e fonte e narrativa arrivavano a ReportLab senza escaping."""
    from scripts import report_pdf, report_styles
    styles = report_styles.build_styles(report_styles.register_fonts())
    rank = [{"profile_title": "A", "profile_author": "x", "cosine_distance": 0.1,
             "source_type": None, "profile_stale": "superata",
             "narrative_it": "Rispetto a <Studio> di A & B<b>: centroide comparabile."}]
    blocco = report_pdf._build_confronto_grm_block(rank, styles)
    assert "revisione superata" in str(blocco[0]._cellvalues)
    testo = "".join(getattr(f, "text", "") for f in _paragrafi(blocco[-1]))
    assert "<Studio>" in testo and "B<b>" in testo


def test_tabulate_con_un_blocco_interno_malformato(tmp_path, capsys):
    """Rilievo A21. Un blocco interno malformato fermava tabulate; ora il
    summary è illeggibile e dichiarato, e il punteggio CLAP nullo resta."""
    import csv
    from scripts.corpus_csv import run_tabulate
    cartella = tmp_path / "corpus" / "g"
    cartella.mkdir(parents=True)
    base = {"version": skill_version(), "calc_revision": config.REVISIONE_CALCOLO,
            "metadata": {"duration_s": 3.0}, "technical": {}, "spectral": {},
            "ecoacoustic": {"backend_used": "legacy"}, "semantic": {},
            "clap": {"top_global": [{"prompt": "pioggia", "score": 0.0}]}}
    (cartella / "a_summary.json").write_text(json.dumps(base), encoding="utf-8")
    (cartella / "b_summary.json").write_text(json.dumps(dict(base, technical=123)), encoding="utf-8")
    out = run_tabulate(tmp_path / "corpus", group_by_parent=True)
    campioni = list(csv.DictReader(open(out["campioni"], encoding="utf-8")))
    assert [r["clap_score"] for r in campioni] == ["0.0"]
    assert "illeggibili" in capsys.readouterr().out
