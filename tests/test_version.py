"""Guard-rail di versionamento.

pyproject.toml è l'unica fonte di verità della versione (scripts/version.py).
Questi test verificano che la voce in testa al CHANGELOG, il BibTeX dei due
README e CITATION.cff restino allineati e che nessun modulo reintroduca
versioni hardcoded.
Il bump dimenticato è già successo quattro volte (0.12.5 nel comando version,
0.14.0 in __init__ e report_cmd, 0.16.0 nel summary, v0.6.8 nel corpus PDF).
"""
import re
from pathlib import Path

import pytest

from scripts.version import skill_version

ROOT = Path(__file__).resolve().parent.parent


VERSIONE = r"\d+\.\d+\.\d+"


def _prima_release() -> tuple[str, str]:
    """Versione e data della prima voce di release del CHANGELOG. Si salta
    solo «Non rilasciato»; la voce dopo deve avere versione e data valide
    sulla stessa riga."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    for riga in changelog.splitlines():
        if not riga.startswith("## "):
            continue
        if riga.strip() == "## [Non rilasciato]":
            continue
        m = re.fullmatch(rf"## \[({VERSIONE})\] - (\d{{4}}-\d{{2}}-\d{{2}})\s*", riga)
        assert m, f"prima voce di release malformata: {riga!r}"
        return m.group(1), m.group(2)
    raise AssertionError("CHANGELOG.md senza voce di release")


def _bibtex_software(testo: str, nome: str) -> tuple[str, int]:
    """Il solo blocco @software del README e la posizione dove finisce."""
    inizio = testo.find("@software{")
    assert inizio >= 0, f"{nome} senza BibTeX @software"
    assert testo.count("@software{") == 1, f"{nome} ha più di un BibTeX @software"
    livello = 0
    for i in range(inizio, len(testo)):
        if testo[i] == "{":
            livello += 1
        elif testo[i] == "}":
            livello -= 1
            if livello == 0:
                return testo[inizio:i + 1], i + 1
    raise AssertionError(f"BibTeX @software di {nome} non chiuso")


def _campo(blocco: str, nome: str) -> str:
    """Valore di un campo BibTeX col nome esatto, presente una volta sola."""
    trovati = re.findall(rf"(?m)^\s*{nome}\s*=\s*\{{([^{{}}]*)\}}", blocco)
    assert len(trovati) == 1, f"il campo {nome} del BibTeX @software compare {len(trovati)} volte"
    return trovati[0].strip()


def _cff() -> dict:
    import yaml
    return yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))


def _doi_cff(cff: dict, versione: str) -> tuple[str, str]:
    """DOI di concetto e DOI della versione, dagli identificatori del CFF."""
    doi = [i for i in cff.get("identifiers") or [] if i.get("type") == "doi"]
    concetto = [str(i["value"]) for i in doi if str(i.get("description", "")).startswith("Concept DOI")]
    di_versione = [str(i["value"]) for i in doi
                   if re.fullmatch(rf"DOI of version {re.escape(versione)}", str(i.get("description", "")))]
    assert len(concetto) == 1, "CITATION.cff deve avere un solo DOI descritto come «Concept DOI»"
    assert len(di_versione) == 1, f"CITATION.cff deve avere un solo DOI descritto come «DOI of version {versione}»"
    return concetto[0], di_versione[0]


def test_changelog_top_entry_matches_pyproject():
    versione, _ = _prima_release()
    assert versione == skill_version(), (
        f"CHANGELOG in testa dichiara {versione} ma pyproject dice "
        f"{skill_version()}: allineare prima della release"
    )


@pytest.mark.parametrize("nome, frase", [
    ("README.md", "The DOI of the software above belongs to version {v}."),
    ("README.it.md", "Il DOI del software qui sopra è quello della versione {v}."),
])
def test_readme_bibtex_version_matches_pyproject(nome, frase):
    testo = (ROOT / nome).read_text(encoding="utf-8")
    blocco, fine = _bibtex_software(testo, nome)
    versione = _campo(blocco, "version")
    assert versione == f"v{skill_version()}", (
        f"BibTeX di {nome} dichiara {versione} ma pyproject dice "
        f"v{skill_version()}: la versione citabile va bumpata a ogni release"
    )
    concetto, di_versione = _doi_cff(_cff(), skill_version())
    assert _campo(blocco, "doi") == di_versione, (
        f"il DOI del BibTeX di {nome} è diverso da quello della versione in CITATION.cff"
    )
    # La frase sotto il BibTeX, nel paragrafo che lo segue, nomina la versione
    # intera e porta il DOI di concetto.
    dopo = testo[fine:].split("\n## ", 1)[0]
    attesa = frase.format(v=skill_version())
    assert attesa in dopo, f"{nome}, la frase sotto il BibTeX non dice «{attesa}»"
    assert f"doi.org/{concetto})" in dopo, f"{nome}, sotto il BibTeX manca il DOI di concetto"


def test_citation_cff_matches_release():
    """Versione, data e DOI di CITATION.cff, che GitHub mostra in «Cite this
    repository», uguali a pyproject e alla prima voce di release del
    CHANGELOG; il DOI principale è quello di concetto, diverso da quello
    della versione."""
    cff = _cff()
    versione, data = _prima_release()
    assert str(cff.get("version")) == skill_version() == versione, (
        f"CITATION.cff dichiara {cff.get('version')}, pyproject {skill_version()}, "
        f"il CHANGELOG {versione}: allineare prima della release"
    )
    assert str(cff.get("date-released")) == data, (
        f"CITATION.cff è datato {cff.get('date-released')}, il CHANGELOG {data}"
    )
    concetto, di_versione = _doi_cff(cff, versione)
    assert str(cff.get("doi")) == concetto, "il DOI principale del CFF deve essere quello di concetto"
    assert concetto != di_versione, "DOI di concetto e DOI della versione coincidono"
    for doi in (concetto, di_versione):
        assert re.fullmatch(r"10\.5281/zenodo\.\d+", doi), doi


def test_no_hardcoded_skill_version_in_scripts():
    """Nessun sorgente deve dichiarare la versione della skill come literal.

    Il pattern copre i tre modi in cui il bug si è presentato in passato,
    la chiave "version" nei dict, l'assegnazione version=..., e la stringa
    "soundscape-audio-analysis vX.Y.Z" nei testi renderizzati.
    """
    pattern = re.compile(
        r'"version"\s*:\s*"0\.\d+\.\d+"'
        r'|version\s*=\s*"0\.\d+\.\d+"'
        r"|soundscape-audio-analysis v?0\.\d+\.\d+"
    )
    offenders: list[str] = []
    for py in sorted((ROOT / "scripts").glob("*.py")):
        text = py.read_text(encoding="utf-8")
        for m in pattern.finditer(text):
            offenders.append(f"{py.name}: {m.group(0)!r}")
    assert not offenders, (
        "Versione della skill hardcoded nei sorgenti (usare "
        f"scripts.version.skill_version): {offenders}"
    )
