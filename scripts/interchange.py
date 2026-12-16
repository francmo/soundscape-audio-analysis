"""Writer del blocco interchange ``analysis`` (Soundscape Interchange v1.2).

Completa il bridge skill -> Atelier: a partire dal ``summary`` prodotto dalla
pipeline, costruisce il blocco ``analysis`` conforme allo schema v1.2 (engine,
analyzedAt, levels, spectral, tags, timeFields, dynamicForm, summaryRef) e lo
inietta in un file di annotazione dell'Atelier preservando ogni altro blocco
(round-trip senza perdita, come da contratto INTEROP).

Mapping verificato sulla shape reale del summary:
- levels   <- summary["technical"]["levels"] e ["lufs"]
- spectral <- summary["spectral"]["timbre"]
- tags     <- summary["clap"]/["semantic"] top_global (best-effort, score 0-1)
- timeFields / dynamicForm <- summary["time_fields"] / ["dynamic_form"]

- bandsSchafer <- summary["spectral"]["bands_schafer"], energy_pct da percento
  a frazione 0-1; dalla v0.21.0 le quote sono energie dalla potenza media.
"""
from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

ENGINE_NAME = "soundscape-audio-analysis"
SCHEMA_VERSION = "1.2"


def build_analysis_block(
    summary: dict,
    *,
    engine_version: Optional[str] = None,
    summary_ref: Optional[str] = None,
) -> dict:
    """Costruisce il blocco interchange ``analysis`` dal summary della skill."""
    tech = summary.get("technical") or {}
    levels_src = tech.get("levels") or {}
    lufs_src = tech.get("lufs") or {}
    spec_root = summary.get("spectral") or {}
    timbre = spec_root.get("timbre") or {}

    levels = _compact({
        "lufsIntegrated": lufs_src.get("integrated_lufs"),
        "truePeakDb": lufs_src.get("true_peak_db"),
        "peakDb": levels_src.get("peak_dbfs"),
        "rmsDb": levels_src.get("rms_dbfs"),
        "crestDb": levels_src.get("crest_db"),
    })
    spectral = _compact({
        "centroidHz": timbre.get("spectral_centroid_hz"),
        "rolloffHz": timbre.get("spectral_rolloff_hz"),
        "flatness": timbre.get("spectral_flatness"),
    })
    # bandsSchafer in 0-1 (energy_pct e' in percentuale 0-100).
    bands_raw = spec_root.get("bands_schafer") or {}
    bands_schafer = {
        name: round(float(b["energy_pct"]) / 100.0, 4)
        for name, b in bands_raw.items()
        if isinstance(b, dict) and _finito(b.get("energy_pct"))
    }
    if bands_schafer:
        spectral["bandsSchafer"] = bands_schafer

    block: dict[str, Any] = {
        "engine": {
            "name": ENGINE_NAME,
            "version": str(engine_version or summary.get("version") or "0"),
        },
        "analyzedAt": summary.get("generated_at") or datetime.now().isoformat(timespec="seconds"),
    }
    if levels:
        block["levels"] = levels
    if spectral:
        block["spectral"] = spectral

    tags = _build_tags(summary)
    if tags:
        block["tags"] = tags

    time_fields = summary.get("time_fields")
    if time_fields:
        block["timeFields"] = time_fields
    dynamic_form = summary.get("dynamic_form")
    if dynamic_form:
        block["dynamicForm"] = dynamic_form

    suggested = summary.get("suggested_layers")
    if suggested:
        block["suggestedLayers"] = suggested

    relations = summary.get("suggested_relations")
    if relations:
        block["suggestedRelations"] = relations

    if summary_ref:
        block["summaryRef"] = summary_ref
    return block


def enrich_annotation_file(
    in_path: str | Path,
    summary: dict,
    *,
    out_path: Optional[str | Path] = None,
    engine_version: Optional[str] = None,
    summary_ref: Optional[str] = None,
) -> Path:
    """Inietta il blocco ``analysis`` in un file di annotazione, round-trip safe.

    Carica il JSON grezzo, sostituisce solo ``analysis`` e porta ``schemaVersion``
    a 1.2: ogni altro blocco (annotations, structure, recording, metadata, blocchi
    sconosciuti) e' preservato per costruzione. Scrive in ``out_path`` o sovrascrive
    ``in_path``.

    v0.22.0 (rilievo R12 di Argon sulla 0.21.0; revisione di Astra sulla
    0.22.0, rilievi R12-a e R12-b). L'originale si controlla prima della
    trasformazione, versione 1.x, struttura del lettore della skill e nessun
    valore non finito (`json.loads` di Python accetta NaN e Infinity, la PWA
    no); il risultato si controlla col lettore della skill e il blocco
    `analysis` con lo schema v1.2, e si scrive su un file temporaneo che
    prende il posto della destinazione solo a controlli passati. Un errore
    alza `AnnotationSchemaError` e lascia l'originale com'era.
    """
    import os
    from .load_annotation import AnnotationSchemaError, _from_dict, validate_annotation_dict
    from .serialization import dumps

    in_path = Path(in_path)
    data = json.loads(in_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise AnnotationSchemaError(f"File annotazione non valido (root non oggetto): {in_path}")
    validate_annotation_dict(data)
    non_finiti = _percorsi_non_finiti(data)
    if non_finiti:
        raise AnnotationSchemaError(
            "annotazione con valori non finiti in " + ", ".join(non_finiti[:5]))

    prev_ref = (data.get("analysis") or {}).get("summaryRef") if isinstance(data.get("analysis"), dict) else None
    data["analysis"] = build_analysis_block(
        summary, engine_version=engine_version, summary_ref=summary_ref or prev_ref
    )
    data["schemaVersion"] = SCHEMA_VERSION

    testo = dumps(data)
    risultato = json.loads(testo)
    validate_annotation_dict(risultato)
    try:
        _from_dict(risultato)
    except (TypeError, ValueError, KeyError) as exc:
        raise AnnotationSchemaError(f"annotazione arricchita illeggibile: {exc}") from None
    _valida_blocco_analysis(risultato["analysis"])

    # v0.22.0 (passata di Argon sulla 0.22.0, rilievo A11). File provvisorio
    # col nome unico nella stessa cartella, tolto se la sostituzione non
    # riesce.
    import tempfile
    out = Path(out_path) if out_path else in_path
    fd, provvisorio = tempfile.mkstemp(prefix=f".{out.name}.", suffix=".provvisorio",
                                       dir=str(out.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(testo)
        os.replace(provvisorio, out)
    except BaseException:
        Path(provvisorio).unlink(missing_ok=True)
        raise
    return out


def _percorsi_non_finiti(o: Any, percorso: str = "") -> list[str]:
    """Percorsi dei numeri non finiti in un oggetto letto da JSON (v0.22.0)."""
    out: list[str] = []
    if isinstance(o, dict):
        for k, v in o.items():
            out += _percorsi_non_finiti(v, f"{percorso}.{k}" if percorso else str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            out += _percorsi_non_finiti(v, f"{percorso}[{i}]")
    elif isinstance(o, float) and not math.isfinite(o):
        out.append(percorso or "radice")
    return out


def _valida_blocco_analysis(blocco: dict) -> None:
    """Blocco `analysis` controllato con lo schema v1.2 del pacchetto, quando
    jsonschema c'è (v0.22.0, revisione di Astra sulla 0.22.0, rilievo R12-b)."""
    from .load_annotation import AnnotationSchemaError
    try:
        import jsonschema
    except ImportError:
        # v0.22.0 (passata di Argon sulla 0.22.0, rilievo A11). jsonschema sta
        # fra le dipendenze; senza, il controllo dello schema si salta e lo
        # dice un avviso.
        import warnings
        warnings.warn("jsonschema assente, blocco analysis senza il controllo dello schema v1.2")
        return
    schema_path = Path(__file__).resolve().parent.parent / "templates" / "interchange_schema_v1.2.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    try:
        jsonschema.validate(blocco, schema["properties"]["analysis"])
    except jsonschema.ValidationError as exc:
        percorso = "/".join(str(x) for x in exc.absolute_path)
        raise AnnotationSchemaError(
            f"blocco analysis fuori dallo schema v1.2 in {percorso or 'analysis'}: {exc.message}"
        ) from None


def _build_tags(summary: dict, limit: int = 10) -> list[dict]:
    """Tag globali best-effort da CLAP e PANNs, con score normalizzato a [0,1]."""
    tags: list[dict] = []
    for item in ((summary.get("clap") or {}).get("top_global") or [])[:limit]:
        label = item.get("label") or item.get("prompt") or item.get("name")
        # v0.22.0 (passata di Argon sulla 0.22.0, rilievo A11), il ripiego vale
        # anche quando la chiave del punteggio c'è con None.
        grezzo = item.get("score")
        score = _norm_score(grezzo if grezzo is not None else item.get("similarity"))
        if label and score is not None:
            tags.append({"label": str(label), "score": score, "source": "clap"})
    semantic = summary.get("semantic") or {}
    panns_top = (
        (semantic.get("classifier") or {}).get("top_global")
        or semantic.get("top_global")
        or []
    )
    for item in panns_top[:limit]:
        label = item.get("label") or item.get("name")
        grezzo = item.get("score")
        score = _norm_score(grezzo if grezzo is not None else item.get("pct"))
        if label and score is not None:
            tags.append({"label": str(label), "score": score, "source": "panns"})
    return tags


def _norm_score(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    # v0.22.0 (revisione di Astra sulla 0.22.0, rilievo R12-b). Un punteggio
    # non finito resta fuori; min(1, NaN) dava 1, e gli infiniti 1 e 0.
    if not math.isfinite(v):
        return None
    if v > 1.0:  # percentuale 0-100 -> 0-1
        v = v / 100.0
    return round(max(0.0, min(1.0, v)), 4)


def _finito(v) -> bool:
    """Vero per un numero finito, falso per None, NaN, infiniti e booleani.
    v0.22.0 (passata di Argon sulla 0.22.0, rilievo A11), anche gli scalari
    numpy, come numeri reali."""
    import numbers
    if isinstance(v, bool) or not isinstance(v, numbers.Real):
        return False
    return math.isfinite(v)


def _compact(d: dict) -> dict:
    """Tiene le chiavi con un valore. v0.22.0 (rilievo R12 di Argon sulla
    0.21.0). Restano fuori anche i numeri non finiti, perché i campi numerici
    dello schema v1.2 sono facoltativi e di tipo `number`: il picco vero del
    silenzio digitale (-inf) usciva come `"truePeakDb": -Infinity`, che
    `JSON.parse` dell'Atelier rifiuta."""
    # v0.22.0 (revisione di Astra sulla 0.22.0, rilievo R12-b). I campi
    # compattati sono tutti numerici, quindi restano solo i numeri finiti;
    # passavano anche stringhe e booleani.
    return {k: float(v) for k, v in d.items() if _finito(v)}
