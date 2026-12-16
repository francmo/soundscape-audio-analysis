"""JSON standard negli scritti della skill (v0.22.0).

Passata di Argon sulla 0.21.0, rilievo R12; revisione di Astra sulla 0.21.0,
rilievo N10, e sulla 0.21.1, rilievo R12. Fino alla 0.21.1 summary, payload
dell'agente e annotazione arricchita uscivano con `NaN` e `Infinity` quando un
valore non era finito, fuori dallo standard JSON e illeggibili per
`JSON.parse` della PWA. Caso concreto, il picco vero del silenzio digitale,
che ffmpeg dà come -inf.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from scripts import serialization

FIXTURES = Path(__file__).parent / "fixtures"
SCHEMA_V12 = Path(__file__).parent.parent / "templates" / "interchange_schema_v1.2.json"


def _carica_rigoroso(testo: str):
    """json.loads che rifiuta NaN, Infinity e -Infinity, come JSON.parse."""
    def _rifiuta(costante):
        raise ValueError(f"costante non standard nel JSON: {costante}")
    return json.loads(testo, parse_constant=_rifiuta)


def _annotazione_base() -> dict:
    return {
        "schemaVersion": "1.0",
        "id": "prj-test",
        "audio": {"filename": "silenzio.wav", "durationSeconds": 5.0,
                  "sampleRate": 22050, "channels": 1},
        "metadata": {"language": "it", "startedAt": "2026-12-16T19:00:00Z"},
        "annotations": [],
    }


# --- Prove nuove, cadono sulla 0.21.1 e passano sulla 0.22.0 ---------------

def test_dumps_scrive_null_per_i_non_finiti():
    dati = {
        "nan": float("nan"),
        "piu_inf": float("inf"),
        "meno_inf": float("-inf"),
        "np32": np.float32("nan"),
        "np64_inf": np.float64("-inf"),
        "array": np.array([1.5, np.nan, np.inf]),
        "tupla": (1.0, float("nan")),
        "annidato": {"lista": [{"x": float("nan")}, 2.0]},
        "finito": np.float32(0.25),
        "intero": np.int64(3),
        "testo": "ok",
        "vero": True,
    }
    letto = _carica_rigoroso(serialization.dumps(dati))
    assert letto["nan"] is None and letto["piu_inf"] is None
    assert letto["meno_inf"] is None and letto["np32"] is None
    assert letto["np64_inf"] is None
    assert letto["array"] == [1.5, None, None]
    assert letto["tupla"] == [1.0, None]
    assert letto["annidato"] == {"lista": [{"x": None}, 2.0]}
    assert letto["finito"] == 0.25 and letto["intero"] == 3.0
    assert letto["testo"] == "ok" and letto["vero"] is True


def test_dump_su_file_rigoroso(tmp_path):
    dest = tmp_path / "s.json"
    serialization.dump({"technical": {"lufs": {"true_peak_db": float("-inf")}}}, dest)
    letto = _carica_rigoroso(dest.read_text(encoding="utf-8"))
    assert letto["technical"]["lufs"]["true_peak_db"] is None


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg assente")
def test_picco_vero_del_silenzio_nel_summary():
    from scripts.technical import compute_lufs
    lufs = compute_lufs(FIXTURES / "silence_digital.wav")
    # Il dato di partenza, ffmpeg dà -inf sul silenzio digitale.
    assert lufs["true_peak_db"] == float("-inf")
    letto = _carica_rigoroso(serialization.dumps({"technical": {"lufs": lufs}}))
    assert letto["technical"]["lufs"]["true_peak_db"] is None


def test_enrich_scrive_json_standard_e_valido_per_lo_schema(tmp_path):
    jsonschema = pytest.importorskip("jsonschema")
    from scripts.interchange import enrich_annotation_file
    ann = tmp_path / "silenzio.annotation.json"
    ann.write_text(json.dumps(_annotazione_base()), encoding="utf-8")
    summary = {
        "version": "0.22.0",
        "technical": {
            "levels": {"peak_dbfs": -240.0, "rms_dbfs": -240.0, "crest_db": 0.0},
            "lufs": {"integrated_lufs": -70.0, "true_peak_db": float("-inf")},
        },
        "spectral": {"bands_schafer": {"Mid": {"energy_pct": float("nan")},
                                       "Bass": {"energy_pct": 40.0}}},
    }
    out = enrich_annotation_file(ann, summary, out_path=tmp_path / "out.json")
    dati = _carica_rigoroso(out.read_text(encoding="utf-8"))
    livelli = dati["analysis"]["levels"]
    assert "truePeakDb" not in livelli
    assert livelli["lufsIntegrated"] == -70.0
    assert dati["analysis"]["spectral"]["bandsSchafer"] == {"Bass": 0.4}
    schema = json.loads(SCHEMA_V12.read_text(encoding="utf-8"))
    jsonschema.validate(dati, schema)


def test_enrich_rifiuta_un_annotazione_con_valori_non_finiti(tmp_path):
    """Revisione di Astra sulla 0.22.0, rilievo R12-a. Un NaN nell'annotazione,
    che json di Python accetta, diventava null e rendeva il file illeggibile
    al lettore della skill; ora l'arricchimento si ferma e l'originale resta
    com'era."""
    from scripts.interchange import enrich_annotation_file
    from scripts.load_annotation import AnnotationSchemaError
    base = _annotazione_base()
    base["audio"]["durationSeconds"] = float("nan")
    ann = tmp_path / "nan.annotation.json"
    testo = json.dumps(base)
    ann.write_text(testo, encoding="utf-8")
    with pytest.raises(AnnotationSchemaError, match="durationSeconds"):
        enrich_annotation_file(ann, {"version": "0.22.0"})
    assert ann.read_text(encoding="utf-8") == testo


def test_enrich_rifiuta_una_major_diversa_senza_toccare_l_originale(tmp_path):
    """Revisione di Astra sulla 0.22.0, rilievo R12-a. Una versione 2.0 veniva
    rietichettata 1.2 prima di ogni controllo."""
    from scripts.interchange import enrich_annotation_file
    from scripts.load_annotation import AnnotationSchemaError
    base = _annotazione_base()
    base["schemaVersion"] = "2.0"
    ann = tmp_path / "v2.annotation.json"
    testo = json.dumps(base)
    ann.write_text(testo, encoding="utf-8")
    with pytest.raises(AnnotationSchemaError):
        enrich_annotation_file(ann, {"version": "0.22.0"})
    assert ann.read_text(encoding="utf-8") == testo


def test_enrich_scarta_punteggi_non_finiti_e_campi_non_numerici():
    """Revisione di Astra sulla 0.22.0, rilievo R12-b. Un punteggio NaN
    diventava 1, gli infiniti 1 e 0, e stringhe e booleani passavano nei
    campi numerici."""
    from scripts.interchange import build_analysis_block
    summary = {
        "technical": {"levels": {"peak_dbfs": "-3", "rms_dbfs": True, "crest_db": 6.0},
                      "lufs": {}},
        "clap": {"top_global": [{"label": "pioggia", "score": float("nan")},
                                {"label": "vento", "score": float("inf")},
                                {"label": "mare", "score": 0.4}]},
    }
    blocco = build_analysis_block(summary)
    assert blocco["levels"] == {"crestDb": 6.0}
    assert blocco["tags"] == [{"label": "mare", "score": 0.4, "source": "clap"}]


def test_payload_agente_json_standard(tmp_path):
    from scripts.agent_bridge import _sanitize_summary_for_agent
    src = tmp_path / "x_summary.json"
    # Un summary della 0.21.x, scritto con NaN e Infinity.
    src.write_text(json.dumps({"metadata": {"filename": "x.wav"},
                               "technical": {"lufs": {"true_peak_db": float("-inf")}},
                               "ecoacoustic": {"aci": float("nan")}}), encoding="utf-8")
    out = _sanitize_summary_for_agent(src)
    try:
        assert out != src
        letto = _carica_rigoroso(out.read_text(encoding="utf-8"))
        assert letto["technical"]["lufs"]["true_peak_db"] is None
        assert letto["ecoacoustic"]["aci"] is None
    finally:
        if out != src:
            out.unlink(missing_ok=True)


# --- Prove di guardia, passano anche sulla 0.21.1 -------------------------

def test_guardia_dumps_valori_finiti_invariati():
    dati = {"a": 1.25, "b": [0.0, -3.5], "c": {"d": "testo"}, "e": None}
    assert json.loads(serialization.dumps(dati)) == dati
