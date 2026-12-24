"""Rilievi di Astra sulla vetrina chiusi nella v0.22.1 (A01, A02, A05, C02, E04)."""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from click.testing import CliRunner

from scripts import agent_bridge as ab
from scripts import benchmark, cli, config, report_pdf
from scripts import report_synthesizer as rs

RADICE = Path(__file__).resolve().parent.parent
LEGGERA = ["--no-semantic", "--no-clap", "--no-agent", "--no-speech",
           "--narrative", "none", "--report", "json", "--no-graphics"]


def _suono(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    t = np.arange(22050) / 22050
    sf.write(path, 0.2 * np.sin(2 * np.pi * 440 * t), 22050)
    return path


# --- A01, collisioni e sottocartelle -----------------------------------------

@pytest.mark.parametrize("nomi", [("walk.wav", "walk.flac"), ("a b.wav", "a_b.wav")])
def test_a01_due_file_con_le_stesse_uscite_fermano_l_analisi(tmp_path, monkeypatch, nomi):
    for n in nomi:
        _suono(tmp_path / n)
    chiamate = []
    monkeypatch.setattr(cli, "_analyze_single", lambda **k: chiamate.append(k))
    esito = CliRunner().invoke(cli.cli, ["analyze", str(tmp_path), *LEGGERA])
    assert esito.exit_code == 1 and not chiamate
    assert all(n in esito.output for n in nomi)


def test_a01_le_sottocartelle_lasciate_fuori_si_dicono(tmp_path, monkeypatch):
    _suono(tmp_path / "uno.wav")
    _suono(tmp_path / "secondo giorno" / "due.wav")
    (tmp_path / "vuota").mkdir()
    monkeypatch.setattr(cli, "_analyze_single", lambda **k: {"audio": str(k["audio_path"])})
    esito = CliRunner().invoke(cli.cli, ["analyze", str(tmp_path), *LEGGERA])
    assert esito.exit_code == 0
    assert "secondo giorno" in esito.output and "vuota" not in esito.output
    (tmp_path / "uno.wav").unlink()
    esito = CliRunner().invoke(cli.cli, ["analyze", str(tmp_path), *LEGGERA])
    assert esito.exit_code == 1 and "secondo giorno" in esito.output


# --- A02, stato di uscita -----------------------------------------------------

@pytest.mark.parametrize("errore,testo", [
    (RuntimeError("decodifica"), "decodifica"), (EOFError(), "EOFError")])
def test_a02_un_file_fallito_si_vede_dallo_stato_di_uscita(tmp_path, monkeypatch, errore, testo):
    for n in ("a_rotto.wav", "buono.wav"):
        _suono(tmp_path / n)

    def finta(**k):
        if k["audio_path"].stem == "a_rotto":
            raise errore
        return {"audio": str(k["audio_path"]), "reading_error": "returncode 1"}
    monkeypatch.setattr(cli, "_analyze_single", finta)
    esito = CliRunner().invoke(cli.cli, ["analyze", str(tmp_path), *LEGGERA])
    assert esito.exit_code == 1
    assert "1 file riusciti, 1 falliti" in esito.output
    assert f"FALLITO: a_rotto.wav ({testo})" in esito.output
    assert "Senza lettura compositiva: buono.wav (returncode 1)" in esito.output


# --- A05, lettura del benchmark -----------------------------------------------

LETTURA = ("## Lettura drammaturgica\n\nUn minuto costruito come un'attesa.\n\n"
           "## Scene sonore\n\nIl richiamo.")


def _report(path: Path, lettura: str) -> Path:
    report_pdf.build_report(summary={"metadata": {"filename": "a.wav"}}, output_path=path,
                            rank_grm=[], agent_text=lettura, plot_paths={})
    return path


def test_a05_dal_pdf_esce_la_sola_lettura(tmp_path):
    testo = benchmark.extract_agent_reading(_report(tmp_path / "a_report.pdf", LETTURA))
    assert " ".join(testo.split()) == (
        "Lettura drammaturgica Un minuto costruito come un'attesa. Scene sonore Il richiamo.")


@pytest.mark.parametrize("lettura", ["", "fallita"])
def test_a05_un_segnaposto_non_si_confronta(tmp_path, monkeypatch, lettura):
    if lettura:
        monkeypatch.setattr(ab.shutil, "which", lambda _: None)
        lettura = ab.invoke_composer_analyst(tmp_path / "x.json")["text"]
    with pytest.raises(benchmark.LetturaAssente):
        benchmark.extract_agent_reading(_report(tmp_path / "a_report.pdf", lettura))


def test_a05_un_report_senza_la_sezione_si_rifiuta(tmp_path):
    """Il report di corpus ha tabelle e sintesi, e si leggeva intero."""
    pdf = tmp_path / "Bosco_corpus_report.pdf"
    report_pdf.build_corpus_report(
        corpus_title="Bosco", corpus_metadata={"n_files": 0, "duration_total_s": 0.0},
        summaries=[], comparison_plots={}, synth_markdown="# Sintesi", output_path=pdf,
        synth_available=True)
    with pytest.raises(benchmark.LetturaAssente):
        benchmark.extract_agent_reading(pdf)


def test_a05_si_trova_il_file_scritto_da_agent(tmp_path):
    audio = tmp_path / "la mia presa.wav"
    assert benchmark.trova_lettura(audio) is None
    pdf = tmp_path / "la_mia_presa_report.pdf"
    md = tmp_path / "la_mia_presa_agent.md"
    pdf.touch()
    md.touch()
    os.utime(pdf, (1, 1))
    assert benchmark.trova_lettura(audio) == md
    os.utime(md, (0, 0))
    assert benchmark.trova_lettura(audio) == pdf
    (tmp_path / "altra_report.pdf").mkdir()
    assert benchmark.trova_lettura(tmp_path / "altra.wav") is None


# --- C02, mascheramento ---------------------------------------------------------

@pytest.mark.parametrize("fase", ["cartella", "scrittura", "lettura"])
def test_c02_senza_copia_mascherata_non_parte_nessuna_chiamata(tmp_path, monkeypatch, fase):
    payload = tmp_path / "Vicolo_dei_Mori_agent_payload.json"
    payload.write_text(json.dumps({"file": {"name": "Vicolo_dei_Mori.wav"}}), encoding="utf-8")
    monkeypatch.setattr(ab.shutil, "which", lambda _: "/usr/bin/claude")
    monkeypatch.setattr(ab.subprocess, "run",
                        lambda *a, **k: pytest.fail("Claude chiamato senza maschera"))

    originale = payload.read_text(encoding="utf-8")
    temporanei = tmp_path / "tmp"
    temporanei.mkdir()
    monkeypatch.setattr(ab.tempfile, "tempdir", str(temporanei))

    def disco_pieno(*a, **k):
        raise OSError("No space left on device")
    if fase == "cartella":
        monkeypatch.setattr(ab.tempfile, "mkdtemp", disco_pieno)
    elif fase == "scrittura":
        monkeypatch.setattr(Path, "write_text", disco_pieno)
    else:
        originale = "{"
        payload.write_text(originale, encoding="utf-8")
    esito = ab.invoke_composer_analyst(payload)
    assert esito["fallback_used"] is True and esito["attempts"] == 0
    assert "mascheramento non riuscito" in esito["error"]
    assert payload.read_text(encoding="utf-8") == originale
    assert not list(temporanei.iterdir())


@pytest.mark.parametrize("motivo,atteso", [
    ("ffmpeg uscito con codice 183 (/Users/ada/Vicolo dei Mori.wav: Invalid data)",
     "ffmpeg uscito con codice 183"),
    ("ffmpeg: /Users/ada/Vicolo dei Mori.wav", "motivo tecnico nel summary"),
])
def test_c02_le_righe_di_ffmpeg_restano_fuori_dalla_copia(tmp_path, motivo, atteso):
    payload = tmp_path / "p.json"
    payload.write_text(json.dumps({
        "technical": {"clipping_fallback_reason": motivo,
                      "clipping": {"fallback_reason": motivo, "verdict": "assente (0)"}},
        "clap": {"academic_hints": {"reason": "hints error: /Users/ada/mappa.json"}},
    }), encoding="utf-8")
    copia = ab._sanitize_summary_for_agent(payload)
    testo = copia.read_text(encoding="utf-8")
    ab.shutil.rmtree(copia.parent)
    assert "/Users/ada" not in testo
    dati = json.loads(testo)["technical"]
    assert dati["clipping_fallback_reason"] == atteso
    assert dati["clipping"] == {"fallback_reason": atteso, "verdict": "assente (0)"}


def test_c02_vale_anche_per_i_payload_della_sintesi_di_corpus(tmp_path):
    from scripts.agent_payload import write_agent_payload
    out = tmp_path / "p.json"
    write_agent_payload({"metadata": {"filename": "a.wav"}, "technical": {"clipping": {
        "fallback_reason": "ffmpeg uscito con codice 1 (/Users/ada/a.wav: errore)"}}}, "", out)
    assert "/Users/ada" not in out.read_text(encoding="utf-8")


# --- E04, percorsi relativi attraverso il wrapper ------------------------------

@pytest.fixture
def dal_wrapper(tmp_path_factory):
    """Lancia il vero `bin/soundscape` da una cartella dell'utente, in una skill
    di prova con lo stesso codice e un ambiente finto che usa questo Python."""
    skill = tmp_path_factory.mktemp("skill")
    (skill / "bin").mkdir()
    (skill / "bin" / "soundscape").write_text(
        (RADICE / "bin" / "soundscape").read_text(encoding="utf-8"), encoding="utf-8")
    attiva = skill / "venv" / "bin" / "activate"
    attiva.parent.mkdir(parents=True)
    (attiva.parent / "python").symlink_to(sys.executable)
    attiva.write_text(f'python() {{ "{sys.executable}" "$@"; }}\n'
                      f'export PATH="{Path(sys.executable).parent}:$PATH"\n', encoding="utf-8")
    (skill / "scripts").symlink_to(RADICE / "scripts")
    # Omonimo dentro la skill, che prima vinceva.
    _suono(skill / "examples" / "della_skill.wav")

    def lancia(cartella: Path, *argomenti: str) -> subprocess.CompletedProcess:
        esito = subprocess.run(["bash", str(skill / "bin" / "soundscape"), *argomenti],
                               cwd=cartella, capture_output=True, text=True, timeout=120)
        assert sorted(p.name for p in skill.iterdir()) == ["bin", "examples", "scripts", "venv"]
        return esito
    return lancia


def test_e04_ingresso_e_uscita_relativi_valgono_da_chi_chiama(tmp_path, dal_wrapper):
    _suono(tmp_path / "examples" / "mio.wav")
    esito = dal_wrapper(tmp_path, "analyze", "examples", "--output", "uscite", *LEGGERA)
    assert esito.returncode == 0, esito.stderr
    summary = json.loads((tmp_path / "uscite" / "mio_summary.json").read_text(encoding="utf-8"))
    assert Path(summary["metadata"]["path"]) == tmp_path / "examples" / "mio.wav"


def test_e04_i_percorsi_assoluti_restano_validi(tmp_path, dal_wrapper):
    """La forma usata da soundscape-montage."""
    audio = _suono(tmp_path / "prese" / "mio.wav")
    altrove = tmp_path / "altrove"
    altrove.mkdir()
    esito = dal_wrapper(altrove, "analyze", str(audio), f"--output={tmp_path / 'uscite'}", *LEGGERA)
    assert esito.returncode == 0, esito.stderr
    assert (tmp_path / "uscite" / "mio_summary.json").exists()


def test_e04_una_cartella_di_partenza_sparita_ferma_il_comando(tmp_path):
    esito = subprocess.run(
        [sys.executable, "-m", "scripts.cli", "version"], cwd=RADICE,
        env={**os.environ, "SOUNDSCAPE_CALLER_CWD": str(tmp_path / "sparita")},
        capture_output=True, text=True, timeout=120)
    assert esito.returncode == 1 and "non si apre" in esito.stderr


def test_e04_vale_anche_per_i_comandi_con_il_controllo_di_click(tmp_path, dal_wrapper):
    (tmp_path / "mio_summary.json").write_text("[]", encoding="utf-8")
    esito = dal_wrapper(tmp_path, "agent", "mio_summary.json")
    assert "does not exist" not in esito.stderr and "malformato" in esito.stderr


# --- Sintesi di corpus (rilievi R15, R16 e R19 del lotto B0221) ----------------

def _sintesi(monkeypatch, risposta: str, **opzioni) -> tuple[dict, list]:
    comandi = []

    def finto(comando, **k):
        comandi.append((comando, k))
        return subprocess.CompletedProcess(comando, 0, risposta, "")
    monkeypatch.setattr(rs.shutil, "which", lambda _: "/usr/bin/claude")
    monkeypatch.setattr(rs.subprocess, "run", finto)
    return rs.invoke_corpus_synthesizer("prompt", retries=0, **opzioni), comandi


def test_la_sintesi_legge_la_cartella_del_report_e_niente_altro(tmp_path, monkeypatch):
    esito, ((comando, opzioni),) = _sintesi(monkeypatch, "# Titolo\n\nTesto.", cartella=tmp_path)
    assert esito["fallback_used"] is False
    assert comando[comando.index("--add-dir") + 1] == str(tmp_path)
    assert comando[comando.index("--tools") + 1] == "Read,Grep,Glob"
    assert opzioni["cwd"] == config.SKILL_ROOT


def test_un_rifiuto_con_stato_0_non_e_una_sintesi(monkeypatch):
    esito, _ = _sintesi(monkeypatch, "Non riesco a leggere il file.")
    assert esito["fallback_used"] is True and "senza titoli" in esito["error"]


def test_il_riferimento_dell_utente_si_copia_accanto_ai_payload(tmp_path, monkeypatch):
    from scripts import report_cmd as rc
    monkeypatch.chdir(tmp_path)
    Path("stile.md").write_text("# Il mio stile", encoding="utf-8")
    summary = tmp_path / "a_summary.json"
    summary.write_text(json.dumps({"metadata": {"filename": "a.wav", "duration_s": 1.0}}),
                       encoding="utf-8")
    _suono(tmp_path / "prese" / "a.wav")
    monkeypatch.setattr(rc, "_run_or_reuse_analyze",
                        lambda audio, *a, **k: ([(audio[0], summary)], []))
    monkeypatch.setattr(rc.cp, "generate_all_comparison_plots", lambda *a, **k: {})
    rc.run_corpus_report(folder=tmp_path / "prese", output_dir=tmp_path / "out", yes=True,
                         no_synth=True, golden_path=Path("stile.md"))
    copia = tmp_path / "out" / "agent_payloads" / "riferimento_di_stile.md"
    assert copia.read_text(encoding="utf-8") == "# Il mio stile"
    prompt = (tmp_path / "out" / "corpus_synth_prompt.md").read_text(encoding="utf-8")
    assert str(copia.resolve()) in prompt
