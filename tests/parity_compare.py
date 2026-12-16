"""Confronto di parità fra due summary JSON della skill (non è un test pytest).

Uso:
    venv/bin/python -m tests.parity_compare <baseline.json> <nuovo.json> [tolleranza]

Confronta ricorsivamente i due summary ignorando i campi volatili
(version, generated_at, path assoluti) e riporta ogni differenza numerica
sopra la tolleranza (default 1e-4) o strutturale. Exit code 0 = parità,
1 = differenze, 2 = uso sbagliato o tolleranza non valida.

v0.22.0 (passata di Argon sulla 0.21.0, rilievo R12; revisione di Astra sulla
0.21.1, rilievo R12). La tolleranza è un numero finito e non negativo; con NaN
o +inf nessuna differenza finita la superava. Esiti per coppia di valori. Due
numeri finiti si confrontano con la tolleranza. Un valore non finito da un lato
solo è una differenza (dalla 0.21.0). Due valori non finiti, anche uguali
(due NaN, due infiniti dello stesso segno), si segnalano come differenza,
perché nascondono un difetto comune ai due summary; dalla 0.22.0 la skill
scrive null al posto dei non finiti, quindi li portano solo i summary
precedenti. Due null valgono uguali, dato indisponibile da tutti e due i lati;
null contro un numero è una differenza.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

IGNORE_KEYS = {"version", "generated_at", "path", "timings"}
# campi testuali che contengono path assoluti o timestamp
IGNORE_SUBSTR_KEYS = {"_path", "_paths"}


def _ignored(key: str) -> bool:
    if key in IGNORE_KEYS:
        return True
    return any(s in key for s in IGNORE_SUBSTR_KEYS)


def tolleranza_valida(tol) -> float:
    """Tolleranza come numero finito e non negativo, altrimenti ValueError."""
    try:
        t = float(tol)
    except (TypeError, ValueError):
        raise ValueError(f"tolleranza non numerica: {tol!r}") from None
    if not math.isfinite(t) or t < 0:
        raise ValueError(f"tolleranza non valida: {tol!r}, serve un numero finito e non negativo")
    return t


def compare(a, b, tol: float, path: str = "") -> list[str]:
    """Differenze fra due summary. v0.22.0 (revisione di Astra sulla 0.22.0,
    rilievo W0211-R12). La tolleranza si controlla sempre all'ingresso
    pubblico, anche con un percorso iniziale; la ricorsione passa da
    `_confronta`."""
    return _confronta(a, b, tolleranza_valida(tol), path)


def _confronta(a, b, tol: float, path: str = "") -> list[str]:
    diffs: list[str] = []
    if isinstance(a, dict) and isinstance(b, dict):
        keys = set(a) | set(b)
        for k in sorted(keys):
            if _ignored(str(k)):
                continue
            p = f"{path}.{k}" if path else str(k)
            if k not in a:
                diffs.append(f"{p}: solo nel nuovo")
            elif k not in b:
                diffs.append(f"{p}: solo nel baseline")
            else:
                diffs.extend(_confronta(a[k], b[k], tol, p))
        return diffs
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            diffs.append(f"{path}: lunghezza {len(a)} vs {len(b)}")
            return diffs
        for i, (xa, xb) in enumerate(zip(a, b)):
            diffs.extend(_confronta(xa, xb, tol, f"{path}[{i}]"))
        return diffs
    if a is None or b is None:
        # v0.22.0, null è il dato indisponibile: due null coincidono, null
        # contro un valore è una differenza.
        if not (a is None and b is None):
            diffs.append(f"{path}: {a!r} vs {b!r} (null da un lato)")
        return diffs
    if isinstance(a, bool) or isinstance(b, bool):
        # v0.22.0 (rilievo W0211-R12 di Astra sulla 0.22.0), un booleano è
        # uguale solo a un booleano: True e 1 restano diversi.
        if type(a) is not type(b) or a != b:
            diffs.append(f"{path}: {a!r} vs {b!r}")
        return diffs
    if isinstance(a, int) and isinstance(b, int):
        # Interi confrontati senza passare dai float, che perdono le cifre
        # oltre 2^53 (9007199254740992 e 9007199254740993 coincidevano).
        if abs(a - b) > tol:
            diffs.append(f"{path}: {a} vs {b} (delta {abs(a - b)})")
        return diffs
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        fa, fb = float(a), float(b)
        # v0.21.0 (revisione di Astra, rilievo N10). Un valore non finito da
        # un lato solo è una differenza; prima il confronto con NaN dava
        # falso e il programma dichiarava parità. v0.22.0 (rilievo R12 di
        # Argon sulla 0.21.0), anche due non finiti uguali si segnalano.
        if not (math.isfinite(fa) and math.isfinite(fb)):
            if math.isfinite(fa) or math.isfinite(fb):
                diffs.append(f"{path}: {a} vs {b} (valore non finito)")
            else:
                diffs.append(f"{path}: {a} vs {b} (valore non finito da tutti e due i lati)")
            return diffs
        if abs(fa - fb) > tol:
            diffs.append(f"{path}: {a} vs {b} (delta {abs(fa - fb):.6g})")
        return diffs
    if a != b:
        sa, sb = str(a), str(b)
        if len(sa) > 60:
            sa = sa[:57] + "..."
        if len(sb) > 60:
            sb = sb[:57] + "..."
        diffs.append(f"{path}: {sa!r} vs {sb!r}")
    return diffs


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    baseline = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    nuovo = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    try:
        tol = tolleranza_valida(sys.argv[3] if len(sys.argv) > 3 else 1e-4)
    except ValueError as exc:
        print(exc)
        return 2
    diffs = compare(baseline, nuovo, tol)
    if not diffs:
        print(f"PARITA' OK (tolleranza {tol})")
        return 0
    print(f"{len(diffs)} differenze (tolleranza {tol}):")
    for d in diffs[:80]:
        print(f"  {d}")
    if len(diffs) > 80:
        print(f"  ... e altre {len(diffs) - 80}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
