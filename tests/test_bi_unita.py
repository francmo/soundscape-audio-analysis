"""v0.21.0, scala del BI e suoi lettori (rilievo R22 della prova pilota,
rilievi N02, N05 e R12 della revisione di Astra sulla 0.21.0).

Il BI del motore legacy è un'area in dB·kHz dalla v0.21.0 e il summary lo
dichiara in ecoacoustic.bi_unit. Radar, commento e tabella del PDF e
l'aggregato di tabulate devono leggere ogni valore sulla sua scala.
"""
from __future__ import annotations

import csv
import json

import numpy as np
import pytest

from scripts.corpus_csv import run_tabulate
from scripts.ecoacoustic import bi_in_db_khz, ecoacoustic_summary
from scripts.plotting import _bi_radar
from scripts.report_pdf import _build_eco_table, _eco_radar_commentary
from scripts import report_styles

SR = 22050


def test_bi_unita_dichiarata_nei_due_motori():
    y = (np.random.default_rng(5).standard_normal(3 * SR) * 0.1).astype(np.float32)
    leg = ecoacoustic_summary(y, SR, backend="legacy")
    mad = ecoacoustic_summary(y, SR, backend="maad")
    assert leg["bi_unit"] == "dB·kHz" and bi_in_db_khz(leg)
    assert mad["bi_unit"] and not bi_in_db_khz(mad)


@pytest.mark.parametrize("eco, elevato", [
    ({"bi": 250.0, "bi_unit": "dB·kHz"}, True),
    ({"bi": 215.2, "bi_unit": "dB·kHz"}, False),
    ({"bi": 250.0}, False),
    ({"bi": 25000.0}, True),
    ({"bi": 680.0, "bi_unit": "scikit-maad, soundecology"}, False),
])
def test_commento_bi_sulla_scala_del_summary(eco, elevato):
    """La soglia di BI elevato in dB·kHz (20000 sulla somma dei bin per la
    larghezza del bin in kHz, circa 215,3) vale solo per il motore legacy
    dalla v0.21.0; summary precedenti e motore maad tengono 20000. La prima
    stesura della 0.21.0 applicava 215 a ogni valore."""
    eco = dict(eco, ndsi={"ndsi": 0.5}, h_entropy={"h_total": 0.6}, aci=100.0)
    assert ("BI elevato" in _eco_radar_commentary(eco)) is elevato


@pytest.mark.parametrize("eco, atteso", [
    ({"bi": 22.98, "bi_unit": "dB·kHz"}, 22.98 / (50000 * 22050 / 2048 / 1000)),
    ({"bi": 2134.55}, 2134.55 / 50000),
    ({"bi": 680.0, "bi_unit": "scikit-maad, soundecology"}, 680.0 / 50000),
])
def test_radar_bi_sulla_scala_del_summary(eco, atteso):
    assert _bi_radar(eco) == pytest.approx(atteso, rel=1e-9)


def test_tabella_dichiara_l_unita_solo_in_db_khz():
    styles = report_styles.build_styles(report_styles.register_fonts())

    def descrizione_bi(eco):
        righe = _build_eco_table(eco, styles)._cellvalues
        return next(str(r[2]) for r in righe if "BI" in str(r[0]))

    assert "dB·kHz" in descrizione_bi({"bi": 22.98, "bi_unit": "dB·kHz"})
    assert "dB·kHz" not in descrizione_bi({"bi": 2134.55})


def test_tabulate_non_mescola_le_versioni(tmp_path, capsys):
    """Revisione di Astra, rilievo N05. Due summary dello stesso gruppo in due
    versioni davano una mediana fra 2134,55 (somma sui bin) e 22,98 (dB·kHz).
    Ora il gruppo esce in una riga per versione e per motore."""
    base = {"metadata": {"duration_s": 3.0}, "technical": {}, "spectral": {},
            "semantic": {}, "clap": {}}
    vecchio = dict(base, version="0.20.0", ecoacoustic={"bi": 2134.55, "backend_used": "legacy"})
    nuovo = dict(base, version="0.21.0", ecoacoustic={"bi": 22.98, "bi_unit": "dB·kHz",
                                                       "backend_used": "legacy"})
    cartella = tmp_path / "corpus" / "sessione"
    cartella.mkdir(parents=True)
    (cartella / "a_summary.json").write_text(json.dumps(vecchio), encoding="utf-8")
    (cartella / "b_summary.json").write_text(json.dumps(nuovo), encoding="utf-8")
    out = run_tabulate(tmp_path / "corpus", group_by_parent=True)
    assert "versioni o motori diversi" in capsys.readouterr().out
    righe = list(csv.DictReader(open(out["gruppi"], encoding="utf-8")))
    per_versione = {r["versione"]: float(r["bi"]) for r in righe}
    assert per_versione == {"0.20": 2134.55, "0.21": 22.98}
