"""Prove di `tests/parity_compare.py` (v0.22.0).

Passata di Argon sulla 0.21.0, rilievo R12, e revisione di Astra sulla 0.21.1,
rilievo R12. Fino alla 0.21.1 il confronto non aveva prove automatiche,
dichiarava parità con due NaN o due infiniti dello stesso segno e accettava
una tolleranza NaN o infinita, con cui nessuna differenza finita la superava.
"""
from __future__ import annotations

import json
import math
import sys

import pytest

from tests import parity_compare as pc

NAN = float("nan")
INF = float("inf")


# --- Prove nuove, cadono sulla 0.21.1 e passano sulla 0.22.0 ---------------

def test_due_nan_si_segnalano():
    diffs = pc.compare({"a": NAN}, {"a": NAN}, 1e-4)
    assert len(diffs) == 1 and "tutti e due i lati" in diffs[0]


def test_due_infiniti_dello_stesso_segno_si_segnalano():
    assert len(pc.compare({"a": INF}, {"a": INF}, 1e-4)) == 1
    assert len(pc.compare({"a": -INF}, {"a": -INF}, 1e-4)) == 1


@pytest.mark.parametrize("tol", [NAN, INF, -INF, -1e-4, "abc"])
def test_tolleranza_non_valida_rifiutata(tol):
    with pytest.raises(ValueError):
        pc.compare({"a": 1.0}, {"a": 2.0}, tol)


@pytest.mark.parametrize("tol", ["nan", "inf", "-0.1"])
def test_main_esce_con_2_su_tolleranza_non_valida(tmp_path, monkeypatch, tol):
    a = tmp_path / "a.json"
    b = tmp_path / "b.json"
    a.write_text(json.dumps({"x": 1.0}), encoding="utf-8")
    b.write_text(json.dumps({"x": 5.0}), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["parity_compare", str(a), str(b), tol])
    assert pc.main() == 2


# --- Prove di guardia, passano anche sulla 0.21.1 -------------------------

def test_guardia_finiti_entro_e_oltre_tolleranza():
    assert pc.compare({"a": 1.0}, {"a": 1.00005}, 1e-4) == []
    assert len(pc.compare({"a": 1.0}, {"a": 1.001}, 1e-4)) == 1


def test_guardia_non_finito_da_un_lato_solo():
    assert len(pc.compare({"a": NAN}, {"a": 1.0}, 1e-4)) == 1
    assert len(pc.compare({"a": 1.0}, {"a": INF}, 1e-4)) == 1
    assert len(pc.compare({"a": INF}, {"a": -INF}, 1e-4)) == 1
    assert len(pc.compare({"a": NAN}, {"a": INF}, 1e-4)) == 1


def test_guardia_null():
    assert pc.compare({"a": None}, {"a": None}, 1e-4) == []
    assert len(pc.compare({"a": None}, {"a": 0.0}, 1e-4)) == 1
    assert len(pc.compare({"a": 0.0}, {"a": None}, 1e-4)) == 1


def test_guardia_tolleranza_zero_valida():
    assert pc.compare({"a": 1.0}, {"a": 1.0}, 0) == []
    assert len(pc.compare({"a": 1.0}, {"a": math.nextafter(1.0, 2.0)}, 0)) == 1


def test_guardia_main_parita(tmp_path, monkeypatch):
    a = tmp_path / "a.json"
    a.write_text(json.dumps({"x": [1.0, {"y": None}], "version": "0.1"}), encoding="utf-8")
    b = tmp_path / "b.json"
    b.write_text(json.dumps({"x": [1.0, {"y": None}], "version": "0.2"}), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["parity_compare", str(a), str(b)])
    assert pc.main() == 0


# --- Revisione di Astra sulla 0.22.0 (lotto X0220), prove nuove ------------

def test_tolleranza_controllata_anche_con_un_percorso_iniziale():
    """Rilievo W0211-R12. compare(1, 2, NaN, path=...) saltava il controllo
    e restituiva parità."""
    with pytest.raises(ValueError):
        pc.compare(1.0, 2.0, NAN, path="eco.aci")


def test_booleani_e_interi_grandi():
    """Rilievo W0211-R12. True valeva 1, e due interi oltre 2^53 diversi di
    uno coincidevano anche con tolleranza zero."""
    assert len(pc.compare({"a": True}, {"a": 1}, 0)) == 1
    assert len(pc.compare({"a": 9007199254740992}, {"a": 9007199254740993}, 0)) == 1
