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


# --- A02, stato di uscita -----------------------------------------------------

def test_a02_un_file_fallito_si_vede_dallo_stato_di_uscita(tmp_path, monkeypatch):
    for n in ("buono.wav", "rotto.wav"):
        _suono(tmp_path / n)

    def finta(**k):
        if k["audio_path"].stem == "rotto":
            raise RuntimeError("decodifica")
        return {"audio": str(k["audio_path"]), "reading_error": "returncode 1"}
    monkeypatch.setattr(cli, "_analyze_single", finta)
    esito = CliRunner().invoke(cli.cli, ["analyze", str(tmp_path), *LEGGERA])
    assert esito.exit_code == 1
    assert "1 file riusciti, 1 falliti" in esito.output
    assert "FALLITO: rotto.wav (decodifica)" in esito.output
    assert "Senza lettura compositiva: buono.wav (returncode 1)" in esito.output


# --- A05, lettura del benchmark -----------------------------------------------

LETTURA = "## Lettura drammaturgica\n\nUn minuto costruito come un'attesa.\n\n## Scene sonore\n\nIl richiamo."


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


# --- C02, mascheramento ---------------------------------------------------------

def test_c02_senza_copia_mascherata_non_parte_nessuna_chiamata(tmp_path, monkeypatch):
    payload = tmp_path / "Vicolo_dei_Mori_agent_payload.json"
    payload.write_text(json.dumps({"file": {"name": "Vicolo_dei_Mori.wav"}}), encoding="utf-8")
    monkeypatch.setattr(ab.shutil, "which", lambda _: "/usr/bin/claude")
    monkeypatch.setattr(ab.subprocess, "run",
                        lambda *a, **k: pytest.fail("Claude chiamato senza maschera"))

    def disco_pieno(**k):
        raise OSError("No space left on device")
    monkeypatch.setattr(ab.tempfile, "mkdtemp", disco_pieno)
    esito = ab.invoke_composer_analyst(payload)
    assert esito["fallback_used"] is True and esito["attempts"] == 0
    assert "mascheramento non riuscito" in esito["error"]


def test_c02_le_righe_di_ffmpeg_restano_fuori_dalla_copia(tmp_path):
    motivo = "ffmpeg uscito con codice 183 (/Users/ada/Vicolo dei Mori.wav: Invalid data)"
    payload = tmp_path / "p.json"
    payload.write_text(json.dumps({
        "technical": {"clipping_fallback_reason": motivo,
                      "clipping": {"fallback_reason": motivo, "verdict": "assente (0)"}},
    }), encoding="utf-8")
    copia = ab._sanitize_summary_for_agent(payload)
    dati = json.loads(copia.read_text(encoding="utf-8"))["technical"]
    assert dati["clipping_fallback_reason"] == "ffmpeg uscito con codice 183"
    assert dati["clipping"] == {"fallback_reason": "ffmpeg uscito con codice 183",
                                "verdict": "assente (0)"}


# --- E04, percorsi relativi attraverso il wrapper ------------------------------

def _dal_wrapper(cartella: Path, *argomenti: str) -> subprocess.CompletedProcess:
    """Come `bin/soundscape`, processo nella cartella della skill e cartella
    del chiamante in SOUNDSCAPE_CALLER_CWD."""
    return subprocess.run(
        [sys.executable, "-m", "scripts.cli", *argomenti], cwd=RADICE,
        env={**os.environ, "SOUNDSCAPE_CALLER_CWD": str(cartella)},
        capture_output=True, text=True, timeout=120)


def test_e04_ingresso_e_uscita_relativi_valgono_da_chi_chiama(tmp_path):
    # `examples` esiste anche nella skill, e prima vinceva quella.
    _suono(tmp_path / "examples" / "mio.wav")
    esito = _dal_wrapper(tmp_path, "analyze", "examples", "--output", "uscite", *LEGGERA)
    assert esito.returncode == 0, esito.stderr
    summary = json.loads((tmp_path / "uscite" / "mio_summary.json").read_text(encoding="utf-8"))
    assert Path(summary["metadata"]["path"]) == tmp_path / "examples" / "mio.wav"
    assert not (RADICE / "uscite").exists()


def test_e04_vale_anche_per_i_comandi_con_il_controllo_di_click(tmp_path):
    (tmp_path / "mio_summary.json").write_text("[]", encoding="utf-8")
    esito = _dal_wrapper(tmp_path, "agent", "mio_summary.json")
    assert "does not exist" not in esito.stderr and "malformato" in esito.stderr


def test_e04_claude_lavora_nella_cartella_della_skill(tmp_path, monkeypatch):
    """La cartella dell'utente può avere un CLAUDE.md suo, che entrerebbe
    nella lettura."""
    visto = {}

    def finto(comando, **k):
        visto.update(k)
        return subprocess.CompletedProcess(comando, 0, LETTURA, "")
    monkeypatch.setattr(ab.shutil, "which", lambda _: "/usr/bin/claude")
    monkeypatch.setattr(ab.subprocess, "run", finto)
    payload = tmp_path / "p.json"
    payload.write_text("{}", encoding="utf-8")
    assert ab.invoke_composer_analyst(payload)["text"] == LETTURA
    assert visto["cwd"] == config.SKILL_ROOT
