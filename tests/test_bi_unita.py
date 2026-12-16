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
    dalla v0.21.0; i summary fino alla 0.20.0 tengono 20000, il BI di maad
    della 0.21.x non ha soglie e quello di maad sull'ampiezza ha le sue
    (v0.22.0). La prima stesura della 0.21.0 applicava 215 a ogni valore."""
    eco = dict(eco, ndsi={"ndsi": 0.5}, h_entropy={"h_total": 0.6}, aci=100.0)
    assert ("BI elevato" in _eco_radar_commentary(eco)) is elevato


@pytest.mark.parametrize("eco, atteso", [
    ({"bi": 22.98, "bi_unit": "dB·kHz"}, 22.98 / (50000 * 22050 / 2048 / 1000)),
    ({"bi": 2134.55}, 2134.55 / 50000),
    # v0.22.0 (revisione di Astra sulla 0.21.1, rilievo R04-b). Il BI di maad
    # della 0.21.x, con la PSD letta come ampiezza, non ha soglie e sta a metà
    # raggio; fino alla 0.21.1 riceveva la scala della somma dei bin.
    ({"bi": 680.0, "bi_unit": "scikit-maad, soundecology"}, 0.5),
    ({"bi": 1000.0, "bi_unit": "scikit-maad, soundecology, ampiezza"},
     1000.0 / (50000 / (22050 / 2048))),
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
    assert "una riga per serie" in capsys.readouterr().out
    righe = list(csv.DictReader(open(out["gruppi"], encoding="utf-8")))
    per_versione = {r["versione"]: float(r["bi"]) for r in righe}
    assert per_versione == {"0.20": 2134.55, "0.21": 22.98}


# =====================================================================
# v0.21.1, passata di Argon sulla 0.21.0 (lotto R0210). Ogni prova di
# questa sezione cade sulla 0.21.0 e passa sulla 0.21.1.
# =====================================================================

def test_summary_dichiara_il_motore_anche_fuori_dalla_cli():
    """Rilievo R02 di Argon. Il motore entrava nel summary solo dalla CLI,
    quindi un summary prodotto da ecoacoustic_summary non lo dichiarava."""
    y = (np.random.default_rng(5).standard_normal(3 * SR) * 0.1).astype(np.float32)
    assert ecoacoustic_summary(y, SR, backend="legacy")["backend_used"] == "legacy"
    assert ecoacoustic_summary(y, SR, backend="maad")["backend_used"] == "maad"


def test_payload_dell_agente_porta_scala_e_motore_del_bi():
    """Rilievo R01 di Argon. L'agente riceveva il BI senza scala, cioè un
    numero circa 93 volte più piccolo della 0.20.0 senza alcuna indicazione."""
    from scripts.agent_payload import build_agent_payload
    summary = {"ecoacoustic": {"bi": 22.98, "bi_unit": "dB·kHz", "backend_used": "legacy"}}
    eco = build_agent_payload(summary, "")["ecoacoustic"]
    assert eco["bi"] == 22.98
    assert eco["bi_unit"] == "dB·kHz"
    assert eco["backend_used"] == "legacy"


def test_tabulate_separa_le_scale_del_bi_e_scarta_i_non_finiti(tmp_path):
    """Rilievo R02 di Argon. Due summary 0.21 senza motore dichiarato, uno
    per motore, finivano nella stessa serie e mescolavano le due scale del
    BI; un NaN nel gruppo rendeva NaN la mediana."""
    base = {"metadata": {"duration_s": 3.0}, "technical": {}, "spectral": {},
            "semantic": {}, "clap": {}, "version": "0.21.0"}
    cartella = tmp_path / "corpus" / "sessione"
    cartella.mkdir(parents=True)
    voci = {
        "a": {"bi": 22.98, "bi_unit": "dB·kHz"},
        "b": {"bi": float("nan"), "bi_unit": "dB·kHz"},
        "c": {"bi": 111.62, "bi_unit": "scikit-maad, soundecology"},
    }
    for nome, eco in voci.items():
        (cartella / f"{nome}_summary.json").write_text(
            json.dumps(dict(base, ecoacoustic=eco)), encoding="utf-8")
    out = run_tabulate(tmp_path / "corpus", group_by_parent=True)
    righe = list(csv.DictReader(open(out["gruppi"], encoding="utf-8")))
    per_scala = {r["bi_unita"]: float(r["bi"]) for r in righe}
    assert per_scala == {"dB·kHz": 22.98, "scikit-maad, soundecology": 111.62}


def test_tabulate_separa_le_revisioni_del_calcolo_della_stessa_minor(tmp_path):
    """Rilievi R02 e R02-b di Astra sulla 0.21.1. 0.21.0 e 0.21.1 hanno la
    stessa minor e valori diversi nei casi limite (BI maad 0 e 111,62 a
    guadagno 1e-7); stavano nella stessa serie, con una mediana di 55,81.
    Le colonne nuove stanno in coda a quelle della 0.21.0."""
    base = {"metadata": {"duration_s": 3.0}, "technical": {}, "spectral": {},
            "semantic": {}, "clap": {}}
    cartella = tmp_path / "corpus" / "sessione"
    cartella.mkdir(parents=True)
    eco = {"bi_unit": "scikit-maad, soundecology", "backend_used": "maad"}
    vecchio = dict(base, version="0.21.0", ecoacoustic=dict(eco, bi=0.0))
    nuovo = dict(base, version="0.21.1", calc_revision="0.21.1", ecoacoustic=dict(eco, bi=111.62))
    (cartella / "a_summary.json").write_text(json.dumps(vecchio), encoding="utf-8")
    (cartella / "b_summary.json").write_text(json.dumps(nuovo), encoding="utf-8")
    out = run_tabulate(tmp_path / "corpus", group_by_parent=True)
    with open(out["gruppi"], encoding="utf-8") as fh:
        testa = next(csv.reader(fh))
    assert testa[:4] == ["gruppo", "versione", "motore", "campioni"]
    assert testa[-2:] == ["bi_unita", "revisione_calcolo"]
    righe = list(csv.DictReader(open(out["gruppi"], encoding="utf-8")))
    assert len(righe) == 2
    per_revisione = {r["revisione_calcolo"]: (float(r["bi"]), int(r["campioni"])) for r in righe}
    assert per_revisione == {"0.21.0": (0.0, 1), "0.21.1": (111.62, 1)}


def test_radar_dichiara_la_scala_del_bi_e_legge_adi_dal_summary(tmp_path, monkeypatch):
    """Rilievo R04 di Argon e rilievo N03 di Astra. Il radar mostrava il BI
    senza scala e leggeva ADI da una chiave assente, quindi l'asse ADI usciva
    sempre «n.d.» a metà raggio; ADI 0 è un valore, distinto dal mancante."""
    from matplotlib.projections.polar import PolarAxes
    from scripts.plotting import plot_ecoacoustic_radar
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
    eco = {"aci": 641.0, "ndsi": {"ndsi": 0.7}, "h_entropy": {"h_total": 0.98},
           "bi": 110.94, "bi_unit": "dB·kHz", "adi_aei": {"adi": 0.0, "aei": 0.5}}
    plot_ecoacoustic_radar(eco, tmp_path / "radar.png")
    per_asse = dict(e.split("\n", 1) for e in etichette)
    assert per_asse["BI"] == "110.9 dB·kHz"
    assert per_asse["ADI"] == "0.00"
    assert tracciati[0][4] == 0.0


def test_commento_del_radar_dichiara_la_scala_del_bi():
    """Rilievo R04 di Argon. Col radar il PDF toglie la tabella degli
    indici, e il commento arrotondava il BI all'intero, senza scala."""
    eco = {"aci": 0.0, "ndsi": {"ndsi": 0.0}, "h_entropy": {"h_total": 0.6},
           "bi": 215.44, "bi_unit": "dB·kHz"}
    assert "BI elevato (215.4 dB·kHz)" in _eco_radar_commentary(eco)


@pytest.mark.parametrize("eco_adi, etichetta, raggio", [
    ({"adi_aei": {"adi": 1.2}}, "1.20", 0.4),
    ({"adi_aei": {"adi": 0.0}}, "0.00", 0.0),
    ({}, "n.d.", 0.5),
    ({"adi_aei": {"adi": "n.d."}}, "n.d.", 0.5),
    ({"adi": 0.9}, "0.90", 0.3),
])
def test_radar_legge_adi_in_ogni_forma(tmp_path, monkeypatch, eco_adi, etichetta, raggio):
    """Revisione di Astra sulla 0.21.1, rilievo R04. ADI positivo, zero,
    assente, non numerico e nella vecchia chiave piatta, con etichetta e
    raggio. I casi positivo e zero cadono sulla 0.21.0, che leggeva ADI da
    una chiave assente; i casi assente, non numerico e chiave piatta passano
    anche lì e sono di guardia. Il valore non numerico sollevava ValueError
    nella prima stesura della 0.21.1, e il PDF perdeva il radar."""
    from matplotlib.projections.polar import PolarAxes
    from scripts.plotting import plot_ecoacoustic_radar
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
    eco = dict({"aci": 641.0, "ndsi": {"ndsi": 0.7}, "h_entropy": {"h_total": 0.98},
                "bi": 110.94, "bi_unit": "dB·kHz"}, **eco_adi)
    plot_ecoacoustic_radar(eco, tmp_path / "radar.png")
    assert dict(e.split("\n", 1) for e in etichette)["ADI"] == etichetta
    assert tracciati[0][4] == pytest.approx(raggio)

