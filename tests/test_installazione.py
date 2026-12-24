"""Installazione da zero (v0.22.1), requisiti e scaricamento dei modelli."""
import ast
import csv
import sys
from importlib.metadata import packages_distributions
from pathlib import Path

import pytest
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

from scripts import config, semantic, utils

RADICE = Path(__file__).resolve().parent.parent


def _requisiti(nome: str) -> dict[str, Requirement]:
    righe = (RADICE / nome).read_text(encoding="utf-8").splitlines()
    voci = [Requirement(r) for r in righe if r.strip() and not r.lstrip().startswith(("#", "-"))]
    return {canonicalize_name(v.name): v for v in voci}


def test_ogni_import_degli_script_ha_il_suo_requisito():
    """`mistune` mancava, e senza vincoli cadevano il report di corpus e la
    raccolta delle prove."""
    dichiarati = set(_requisiti("requirements.txt"))
    facoltativi = {"sentence_transformers"}
    assert "sentence-transformers" in _requisiti("requirements-embedding.txt")
    file_script = list((RADICE / "scripts").glob("*.py"))
    moduli = set()
    for f in file_script:
        for nodo in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.Import):
                moduli |= {a.name.split(".")[0] for a in nodo.names}
            elif isinstance(nodo, ast.ImportFrom) and nodo.level == 0:
                moduli.add(nodo.module.split(".")[0])
    distribuzioni = packages_distributions()
    scoperti = {
        m for m in moduli - set(sys.stdlib_module_names) - {f.stem for f in file_script} - facoltativi
        if not {canonicalize_name(d) for d in distribuzioni.get(m, [m])} & dichiarati
    }
    assert not scoperti


def test_torch_si_ferma_prima_della_versione_che_rifiuta_panns():
    requisiti = _requisiti("requirements.txt")
    assert "torchvision" in requisiti, "laion_clap la importa senza dichiararla"
    assert "2.15.0" in requisiti["torch"].specifier
    assert not {"2.16.0", "2.16.1", "2.17.0"} & set(
        requisiti["torch"].specifier.filter(["2.16.0", "2.16.1", "2.17.0"]))


@pytest.fixture
def cartella_panns(tmp_path, monkeypatch):
    """Cartella di PANNs vuota, con lo scaricamento sostituito da una copia."""
    monkeypatch.setattr(semantic, "PANNS_LABELS_FILE", tmp_path / "class_labels_indices.csv")
    monkeypatch.setattr(semantic, "PANNS_CHECKPOINT_FILE", tmp_path / "Cnn14.pth")
    monkeypatch.setattr(config, "PANNS_CHECKPOINT_BYTE", 4)
    scaricati = []

    def finto(url, dest, byte_attesi=None):
        scaricati.append(url)
        if url == semantic.PANNS_LABELS_URL:
            with open(dest, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerows([["index", "mid", "display_name"]]
                                        + [[i, f"/m/{i}", f"classe {i}"] for i in range(527)])
        else:
            Path(dest).write_bytes(b"pesi")
    monkeypatch.setattr(semantic, "scarica_file", finto)
    return tmp_path, scaricati


def test_le_etichette_arrivano_prima_dell_import_di_panns(cartella_panns, monkeypatch):
    """`panns_inference` legge il CSV all'importazione e, se manca, chiama wget.
    Il pacchetto finto fa lo stesso, e senza il CSV l'importazione cade."""
    cartella, _ = cartella_panns
    pacchetto = cartella / "pacchetti" / "panns_inference"
    pacchetto.mkdir(parents=True)
    (pacchetto / "__init__.py").write_text(
        f"labels = open({str(semantic.PANNS_LABELS_FILE)!r}).read().splitlines()[1:]\n"
        "AudioTagging = lambda **k: None\n", encoding="utf-8")
    monkeypatch.syspath_prepend(str(pacchetto.parent))
    for nome in [m for m in sys.modules if m.split(".")[0] == "panns_inference"]:
        monkeypatch.delitem(sys.modules, nome)
    classificatore = semantic.PANNsClassifier(device="cpu")
    classificatore._ensure_loaded()
    sys.modules.pop("panns_inference")
    assert len(classificatore._labels) == 527


def test_i_file_incompleti_si_riscaricano_e_quelli_buoni_restano(cartella_panns):
    cartella, scaricati = cartella_panns
    semantic.PANNS_LABELS_FILE.write_text(                        # tagliato
        "index,mid,display_name\n" + "".join(f"{i},/m/{i},x\n" for i in range(526)) + "526\n",
        encoding="utf-8")
    semantic.PANNS_CHECKPOINT_FILE.write_bytes(b"pe")             # interrotto
    semantic._ensure_panns_checkpoint()
    assert scaricati == [semantic.PANNS_LABELS_URL, config.PANNS_CHECKPOINT_URL]
    semantic._ensure_panns_checkpoint()
    assert len(scaricati) == 2


@pytest.mark.parametrize("caduta", [True, False])
def test_uno_scaricamento_interrotto_non_lascia_un_modello_troncato(tmp_path, monkeypatch, caduta):
    def interrotto(url, dest):
        Path(dest).write_bytes(b"parte")
        if caduta:
            raise OSError("rete caduta")
    monkeypatch.setattr("urllib.request.urlretrieve", interrotto)
    with pytest.raises(OSError):
        utils.scarica_file("https://esempio.invalid/m.pt", tmp_path / "sotto" / "m.pt", 100)
    assert list((tmp_path / "sotto").iterdir()) == []
