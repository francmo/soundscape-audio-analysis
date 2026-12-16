"""Serializzazione JSON dei risultati con supporto numpy.

Porting del pattern `_conv` usato in analyze.py del toolkit originale.

v0.22.0 (passata di Argon sulla 0.21.0, rilievo R12; revisione di Astra sulla
0.21.0, rilievo N10, e sulla 0.21.1, rilievo R12). Il JSON scritto è standard,
RFC 8259: i valori non finiti escono come null, e `json.dumps` lavora con
`allow_nan=False`, così un NaN o un infinito rimasto altrove ferma la scrittura
con un errore al posto di un file che `JSON.parse` della PWA rifiuta.
"""
import json
import math
from pathlib import Path
from typing import Any
import numpy as np


def _default(o: Any):
    if isinstance(o, (np.floating, np.integer)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, Path):
        return str(o)
    if isinstance(o, bytes):
        return o.decode("utf-8", errors="replace")
    raise TypeError(f"Oggetto di tipo {type(o).__name__} non serializzabile in JSON")


def valori_finiti(o: Any) -> Any:
    """Copia di `o` con i valori non finiti (NaN, +inf, -inf) al posto di None.

    Dizionari, liste e tuple si percorrono, gli array numpy passano da
    `tolist()`; gli scalari finiti, numpy compresi, restano come sono e li
    converte `_default`. Il picco vero del silenzio digitale, per esempio,
    vale -inf (ffmpeg scrive «-inf dBFS»), e fino alla 0.21.1 il summary lo
    scriveva come `-Infinity`.
    """
    if isinstance(o, dict):
        return {k: valori_finiti(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [valori_finiti(v) for v in o]
    if isinstance(o, np.ndarray):
        return valori_finiti(o.tolist())
    if isinstance(o, (float, np.floating)):
        return o if math.isfinite(o) else None
    return o


def dumps(obj: Any, indent: int = 2) -> str:
    return json.dumps(valori_finiti(obj), indent=indent, default=_default,
                      ensure_ascii=False, allow_nan=False)


def dump(obj: Any, path: Path, indent: int = 2) -> None:
    Path(path).write_text(dumps(obj, indent=indent), encoding="utf-8")


def load(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))
