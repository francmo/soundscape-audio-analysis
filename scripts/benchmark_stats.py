"""Statistica del benchmark (v0.13).

Aggrega N run per versione e confronta versioni con rigore - media, intervallo
di confidenza al 95% (t-Student) e paired t-test fra versioni accoppiato per
traccia, con dimensione dell'effetto (Cohen's d_z per dati appaiati).

Lo scopo è dichiarare che un miglioramento di score fra due versioni della skill
non è rumore - l'agente è stocastico, quindi un solo run non basta. `scipy.stats`
è già una dipendenza, niente librerie nuove.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from statistics import mean, stdev


@dataclass
class MeanCI:
    n: int
    mean: float
    sd: float
    lo: float
    hi: float
    conf: float


def mean_ci(values, conf: float = 0.95) -> MeanCI:
    """Media e intervallo di confidenza t-Student al livello `conf`."""
    vals = [float(v) for v in values]
    n = len(vals)
    if n == 0:
        return MeanCI(0, 0.0, 0.0, 0.0, 0.0, conf)
    m = mean(vals)
    if n == 1:
        return MeanCI(1, round(m, 4), 0.0, round(m, 4), round(m, 4), conf)
    sd = stdev(vals)
    from scipy import stats
    se = sd / math.sqrt(n)
    half = se * float(stats.t.ppf((1 + conf) / 2.0, n - 1))
    return MeanCI(n, round(m, 4), round(sd, 4), round(m - half, 4), round(m + half, 4), conf)


@dataclass
class PairedTest:
    n: int
    mean_diff: float       # media (new - old)
    t: float
    p: float
    dof: int
    cohen_dz: float
    significant: bool


def paired_ttest(old, new, alpha: float = 0.05) -> PairedTest:
    """Paired t-test fra due versioni, accoppiato per traccia (new vs old).

    `old` e `new` sono liste di score per-traccia nello STESSO ordine. Restituisce
    t, p bilaterale, gradi di libertà, Cohen's d_z e se il miglioramento è
    significativo.

    v0.21.0 (rilievi A23, R23 e R24 della prova pilota). `significant` vale
    solo per un miglioramento, media delle differenze positiva con p sotto
    alpha; la 0.20.0 dava True anche a un peggioramento netto. Una deviazione
    delle differenze trascurabile rispetto alla loro media (differenze
    costanti a meno dell'arrotondamento) conta come nulla, dove la 0.20.0
    dava t dell'ordine di 1e15. La tolleranza è 1e-12 in assoluto per medie
    sotto 1 e relativa sopra; nel ramo degenere t e d_z valgono 0 e p vale 1
    per convenzione (revisione di Astra, rilievo R13).

    v0.22.0 (revisione di Astra sulla 0.21.0, rilievo R10). Liste di
    lunghezze diverse e punteggi non finiti alzano ValueError, perché il
    confronto non si esegue. Fino alla 0.21.1 le liste di lunghezze diverse
    davano p 1, come un confronto valido non significativo, e un punteggio
    NaN o infinito faceva cadere il calcolo dentro `statistics` con
    AttributeError (passata di Argon sulla 0.22.0, rilievo A18). Con meno
    di due coppie resta la convenzione di prima, p 1.
    """
    # v0.22.0 (revisione di Astra sulla 0.22.0, rilievo V021-R10). alpha sta
    # fra 0 e 1 esclusi; con alpha infinito un miglioramento minimo usciva
    # significativo.
    try:
        alpha = float(alpha)
    except (TypeError, ValueError):
        raise ValueError(f"alpha non numerico: {alpha!r}") from None
    if not (0.0 < alpha < 1.0):
        raise ValueError(f"alpha fuori da (0, 1): {alpha!r}")
    a = [float(x) for x in old]
    b = [float(x) for x in new]
    if len(a) != len(b):
        raise ValueError(
            f"liste di lunghezze diverse ({len(a)} e {len(b)}), "
            f"l'appaiamento per traccia non è definito")
    if not all(math.isfinite(v) for v in a + b):
        raise ValueError("punteggi non finiti, il confronto appaiato non si esegue")
    if len(a) < 2:
        return PairedTest(len(a), 0.0, 0.0, 1.0, max(0, len(a) - 1), 0.0, False)
    diffs = [bi - ai for ai, bi in zip(a, b)]
    md = mean(diffs)
    sdd = stdev(diffs) if len(diffs) > 1 else 0.0
    if sdd <= 1e-12 * max(1.0, abs(md)):
        # nessuna varianza nelle differenze: t non definito, nessuna significativita
        return PairedTest(len(a), round(md, 4), 0.0, 1.0, len(a) - 1, 0.0, False)
    from scipy import stats
    res = stats.ttest_rel(b, a)
    t = float(res.statistic)
    p = float(res.pvalue)
    # v0.22.0 (revisione di Astra sulla 0.22.0, rilievo V021-R10). Un esito
    # non finito di SciPy è un errore di calcolo, distinto dalle convenzioni
    # dichiarate per una coppia sola e per le differenze costanti; prima
    # usciva come confronto valido con p 1, e gli infiniti sfuggivano.
    if not (math.isfinite(t) and math.isfinite(p)):
        raise ValueError(f"test appaiato non calcolabile (t {t}, p {p})")
    dz = md / sdd
    return PairedTest(len(a), round(md, 4), round(t, 4), round(p, 5),
                      len(a) - 1, round(dz, 4), bool(md > 0 and p < alpha))


def to_dict(obj) -> dict:
    return asdict(obj)
