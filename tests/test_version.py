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


def _prima_release() -> tuple[str, str]:
    """Versione e data della prima voce di release del CHANGELOG, dopo
    l'eventuale «Non rilasciato». La data sta sulla stessa riga."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    for riga in changelog.splitlines():
        if not riga.startswith("## ["):
            continue
        m = re.match(r"^## \[(\d+\.\d+\.\d+)\](.*)$", riga)
        if not m:
            continue
        d = re.match(r"^ - (\d{4}-\d{2}-\d{2})\s*$", m.group(2))
        assert d, f"voce di release senza data valida sulla stessa riga: {riga!r}"
        return m.group(1), d.group(1)
    raise AssertionError("CHANGELOG.md senza voce di release")


def _bibtex_software(nome: str) -> str:
    """Il solo blocco @software del README, fino alla graffa che lo chiude."""
    testo = (ROOT / nome).read_text(encoding="utf-8")
    inizio = testo.find("@software{")
    assert inizio >= 0, f"{nome} senza BibTeX @software"
    livello = 0
    for i in range(inizio, len(testo)):
        if testo[i] == "{":
            livello += 1
        elif testo[i] == "}":
            livello -= 1
            if livello == 0:
                return testo[inizio:i + 1]
    raise AssertionError(f"BibTeX @software di {nome} non chiuso")


def _cff() -> dict:
    import yaml
    return yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))


def _doi_di_versione(cff: dict, versione: str) -> str:
    voci = [i for i in cff.get("identifiers") or []
            if i.get("type") == "doi" and f"version {versione}" in str(i.get("description", ""))]
    assert len(voci) == 1, f"CITATION.cff deve avere un solo DOI descritto come «version {versione}»"
    return str(voci[0]["value"])


def test_changelog_top_entry_matches_pyproject():
    versione, _ = _prima_release()
    assert versione == skill_version(), (
        f"CHANGELOG in testa dichiara {versione} ma pyproject dice "
        f"{skill_version()}: allineare prima della release"
    )


@pytest.mark.parametrize("nome, frase", [
    ("README.md", "belongs to version {v}"),
    ("README.it.md", "è quello della versione {v}"),
])
def test_readme_bibtex_version_matches_pyproject(nome, frase):
    blocco = _bibtex_software(nome)
    m = re.search(r"version\s*=\s*\{v(\d+\.\d+\.\d+)\}", blocco)
    assert m, f"{nome} senza campo version nel BibTeX @software"
    assert m.group(1) == skill_version(), (
        f"BibTeX di {nome} dichiara v{m.group(1)} ma pyproject dice "
        f"v{skill_version()}: la versione citabile va bumpata a ogni release"
    )
    doi = re.search(r"doi\s*=\s*\{([^}]+)\}", blocco)
    assert doi, f"{nome} senza DOI nel BibTeX @software"
    assert doi.group(1) == _doi_di_versione(_cff(), skill_version()), (
        f"il DOI del BibTeX di {nome} è diverso da quello della versione in CITATION.cff"
    )
    testo = (ROOT / nome).read_text(encoding="utf-8")
    assert frase.format(v=skill_version()) in testo, (
        f"{nome}, la frase sotto il BibTeX non nomina la versione {skill_version()}"
    )


def test_citation_cff_matches_release():
    """Versione, data e DOI di versione di CITATION.cff, che GitHub mostra in
    «Cite this repository», uguali a pyproject e alla prima voce di release
    del CHANGELOG."""
    cff = _cff()
    versione, data = _prima_release()
    assert str(cff.get("version")) == skill_version() == versione, (
        f"CITATION.cff dichiara {cff.get('version')}, pyproject {skill_version()}, "
        f"il CHANGELOG {versione}: allineare prima della release"
    )
    assert str(cff.get("date-released")) == data, (
        f"CITATION.cff è datato {cff.get('date-released')}, il CHANGELOG {data}"
    )
    assert re.fullmatch(r"10\.5281/zenodo\.\d+", _doi_di_versione(cff, versione))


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
