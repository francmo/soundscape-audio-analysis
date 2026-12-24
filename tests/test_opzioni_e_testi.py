"""Opzioni di `analyze` e testi che escono dal toolkit (v0.22.1)."""
import re
from pathlib import Path

import pytest
from click.testing import CliRunner
from pypdf import PdfReader

from scripts import annotation_compare, config, narrative, report_pdf
from scripts.cli import analyze_cmd, cli

RADICE = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("opzione", [["--birdnet"], ["--lang", "en"], ["--report", "md"]])
def test_le_opzioni_senza_effetto_sono_un_errore(opzione, tmp_path):
    esito = CliRunner().invoke(cli, ["analyze", str(tmp_path), *opzione])
    assert esito.exit_code == 2 and opzione[0] in esito.output


def test_lang_it_resta_accettato(tmp_path):
    esito = CliRunner().invoke(cli, ["analyze", str(tmp_path), "--lang", "it"])
    assert "Nessun file audio valido trovato." in esito.output


def test_skill_md_dice_le_opzioni_e_i_default_della_cli():
    testo = (RADICE / "SKILL.md").read_text(encoding="utf-8")
    blocco = testo.split("Flag principali:")[1].split("\n### ")[0]
    opzioni = {o: p for p in analyze_cmd.params for o in p.opts + p.secondary_opts}
    citate = set(re.findall(r"--[a-z][a-z-]+", blocco))
    visibili = {o for o, p in opzioni.items() if not getattr(p, "hidden", False)}
    assert citate <= visibili, citate - visibili
    for nome in ("--compare", "--report", "--ecoacoustic", "--multichannel"):
        riga = next(r for r in blocco.splitlines() if r.startswith(f"- `{nome}"))
        assert re.search(r"default ([\w-]+)(?=[);,:])", riga).group(1) == opzioni[nome].default, riga
    formati = re.search(r"`--report=([\w|]+)`", blocco).group(1).split("|")
    assert set(formati) == set(opzioni["--report"].type.choices)
    assert "0.10.0" not in opzioni["--ecoacoustic-backend"].help


@pytest.fixture
def firma(tmp_path, monkeypatch):
    f = tmp_path / "author.txt"
    monkeypatch.setattr(config, "AUTHOR_FILE", f)
    return f


def _pdf(tmp_path):
    singolo, confronto = tmp_path / "s.pdf", tmp_path / "c.pdf"
    report_pdf.build_report(summary={"metadata": {"filename": "a.wav"}}, output_path=singolo,
                            rank_grm=[], agent_text="", plot_paths={})
    annotation_compare.build_compare_pdf({}, confronto)
    return [PdfReader(p) for p in (singolo, confronto)]


def test_i_report_escono_senza_il_nome_dell_autore_del_toolkit(firma, tmp_path):
    for pdf in _pdf(tmp_path):
        testo = "\n".join(p.extract_text() for p in pdf.pages) + str(dict(pdf.metadata))
        assert "Mariano" not in testo and "Macerata" not in testo


def test_author_txt_firma_i_report(firma, tmp_path):
    firma.write_text("Ada Rossi & figlie, Conservatorio di Prova\naltro\n", encoding="utf-8")
    singolo, confronto = _pdf(tmp_path)
    assert "Ada Rossi & figlie, Conservatorio di Prova" in singolo.pages[0].extract_text()
    assert singolo.metadata.author == confronto.metadata.author == (
        "Ada Rossi & figlie, Conservatorio di Prova")


def test_ogni_apertura_della_descrizione_regge_la_sua_frase():
    """«La distribuzione in frequenza il centroide si colloca» e «Il contenuto
    su livelli molto bassi» restavano senza verbo o senza reggenza."""
    verbi = ("si colloca", "si presenta", "si mantiene", "resta")
    assert all(a.endswith(verbi) for a in narrative._OPENINGS_LEVELS)
    assert "La distribuzione in frequenza" not in narrative._OPENINGS_SPECTRUM
    assert not any(a.endswith(",") for a in narrative._OPENINGS_EVENTS)
