from __future__ import annotations

import math

from scripts import benchmark_stats as bs


def test_mean_ci_basic():
    ci = bs.mean_ci([50, 52, 48, 51, 49])
    assert ci.n == 5
    assert abs(ci.mean - 50.0) < 1e-6
    # CI simmetrico attorno alla media e strettamente piu largo della media puntuale
    assert ci.lo < ci.mean < ci.hi
    assert abs((ci.mean - ci.lo) - (ci.hi - ci.mean)) < 1e-6
    # v0.21.0 (rilievo R31 della prova pilota): la semiampiezza, oltre alla
    # simmetria. sd = radice di 2,5, errore standard 0,7071, t(0,975; 4) =
    # 2,7764, semiampiezza 1,9632; con z = 1,96 sarebbe 1,386.
    assert abs((ci.hi - ci.mean) - 1.9632) < 1e-3


def test_mean_ci_degenerate():
    assert bs.mean_ci([]).n == 0
    one = bs.mean_ci([42.0])
    assert one.n == 1 and one.lo == one.hi == 42.0 and one.sd == 0.0


def test_paired_ttest_improvement_significant():
    old = [40, 42, 38, 45, 41, 39]
    new = [55, 57, 52, 60, 54, 56]
    pt = bs.paired_ttest(old, new)
    assert pt.n == 6
    assert pt.mean_diff > 10
    assert pt.t > 0
    assert pt.p < 0.05
    assert pt.significant is True
    assert pt.cohen_dz > 0


def test_paired_ttest_no_difference():
    pt = bs.paired_ttest([50, 50, 50], [50, 50, 50])
    assert pt.significant is False
    assert pt.p == 1.0
    assert pt.cohen_dz == 0.0


def test_paired_ttest_too_few():
    pt = bs.paired_ttest([50], [60])
    assert pt.significant is False
    assert pt.n == 1


def test_paired_ttest_peggioramento_non_significativo():
    """Rilievi A23 e R23 della prova pilota: «significant» vale solo per un
    miglioramento. Un peggioramento di circa 20 punti su sei tracce, netto
    per il t-test bilaterale, resta False; la 0.20.0 dava True."""
    pt = bs.paired_ttest([60, 62, 58, 65, 61, 59], [40, 45, 38, 47, 41, 36])
    assert pt.mean_diff < 0
    assert pt.p < 0.05
    assert pt.significant is False


def test_paired_ttest_differenze_costanti_con_arrotondamento():
    """Rilievo R24: differenze costanti a meno dell'arrotondamento in virgola
    mobile hanno deviazione trascurabile, quindi t nullo e nessuna
    significatività. La 0.20.0 confrontava la deviazione con lo zero esatto
    e dava t dell'ordine di 1e15."""
    pt = bs.paired_ttest([0.1, 0.2, 0.3], [0.4, 0.5, 0.6])
    assert pt.t == 0.0
    assert pt.significant is False
