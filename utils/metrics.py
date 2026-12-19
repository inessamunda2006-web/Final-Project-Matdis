"""
metrics.py
==========
Perhitungan metrik hasil penjadwalan dan statistik graf konflik.

Semua fungsi menerima objek dari paket `algorithms` (Anggota 1) dan
mengembalikan dict / DataFrame sederhana yang siap ditampilkan di dashboard.
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Mapping, Optional

import pandas as pd

from algorithms import (
    STRATEGIES,
    ColoringResult,
    Graph,
    analyze_optimality,
    build_schedule,
    greedy_coloring,
    is_valid_coloring,
)

from .validation import find_student_clashes


# ---------------------------------------------------------------------- #
# Statistik graf
# ---------------------------------------------------------------------- #
def graph_density(graph: Graph) -> float:
    """Kepadatan graf = 2|E| / (|V|(|V|-1)); 0 jika |V| < 2. Nilai 0..1."""
    n = graph.num_vertices
    return 0.0 if n < 2 else 2 * graph.num_edges / (n * (n - 1))


def graph_summary(graph: Graph) -> Dict[str, object]:
    """Ringkasan graf konflik."""
    degs = graph.degrees()
    n = graph.num_vertices
    return {
        "num_courses": n,
        "num_conflicts": graph.num_edges,
        "density": round(graph_density(graph), 4),
        "avg_degree": round(sum(degs.values()) / n, 2) if n else 0.0,
        "max_degree": max(degs.values(), default=0),
        "min_degree": min(degs.values(), default=0),
        "isolated_courses": [v for v, d in degs.items() if d == 0],
        "handshaking_ok": graph.handshaking_holds(),  # sum d(v) = 2|E|
    }


def degree_table(graph: Graph, catalog: Optional[Mapping[str, str]] = None) -> pd.DataFrame:
    """Tabel derajat tiap mata kuliah (urut derajat terbesar), plus daftar konfliknya."""
    rows = []
    for v in graph.vertices:
        rows.append({
            "Kode": v,
            "Mata Kuliah": (catalog or {}).get(v, v),
            "Derajat": graph.degree(v),
            "Konflik dengan": ", ".join(graph.neighbors(v)) or "-",
        })
    df = pd.DataFrame(rows, columns=["Kode", "Mata Kuliah", "Derajat", "Konflik dengan"])
    return df.sort_values("Derajat", ascending=False, kind="stable").reset_index(drop=True)


# ---------------------------------------------------------------------- #
# Metrik jadwal
# ---------------------------------------------------------------------- #
def slot_distribution(schedule: Mapping[str, List[str]]) -> Dict[str, int]:
    """{label slot: jumlah mata kuliah}."""
    return {label: len(courses) for label, courses in schedule.items()}


def student_load(
    enrollments: Mapping[str, Iterable[str]],
    coloring: Mapping[str, int],
) -> pd.DataFrame:
    """Beban tiap mahasiswa: jumlah matkul, jumlah hari berbeda, maksimum matkul per slot."""
    rows = []
    for student, taken in enrollments.items():
        slots = [coloring[c] for c in dict.fromkeys(taken) if c in coloring]
        per_slot = pd.Series(slots).value_counts() if slots else pd.Series(dtype=int)
        rows.append({
            "Mahasiswa": student,
            "Jumlah Matkul": len(slots),
            "Jumlah Slot Terpakai": len(set(slots)),
            "Maks Matkul per Slot": int(per_slot.max()) if slots else 0,
        })
    return pd.DataFrame(
        rows, columns=["Mahasiswa", "Jumlah Matkul", "Jumlah Slot Terpakai", "Maks Matkul per Slot"]
    )


def schedule_metrics(
    graph: Graph,
    result: ColoringResult,
    enrollments: Optional[Mapping[str, Iterable[str]]] = None,
    slot_labels: Optional[List[str]] = None,
) -> Dict[str, object]:
    """Metrik lengkap satu hasil penjadwalan.

    Kunci utama: strategy, num_slots, lower_bound, upper_bound, chromatic_exact,
    is_optimal, optimality_message, is_valid, num_edge_clashes, num_student_clashes,
    max/min/avg_slot_size, balance_ratio, serta isi `graph_summary`.
    """
    schedule = build_schedule(result, slot_labels)
    sizes = list(slot_distribution(schedule).values())
    opt = analyze_optimality(graph, result)
    clashes = find_student_clashes(enrollments, result.coloring) if enrollments is not None else {}
    edge_clashes = sum(1 for u, v in graph.edges if result.coloring.get(u) == result.coloring.get(v))

    metrics: Dict[str, object] = {
        "strategy": result.strategy,
        "num_slots": result.num_colors,
        "lower_bound": opt["lower_bound"],
        "upper_bound": opt["upper_bound"],
        "chromatic_exact": opt["exact"],
        "is_optimal": opt["is_optimal"],
        "optimality_message": opt["message"],
        "is_valid": is_valid_coloring(graph, result.coloring),
        "num_edge_clashes": edge_clashes,
        "num_student_clashes": len(clashes),
        "max_slot_size": max(sizes, default=0),
        "min_slot_size": min(sizes, default=0),
        "avg_slot_size": round(sum(sizes) / len(sizes), 2) if sizes else 0.0,
        # 1.0 = sebaran sempurna; makin kecil makin timpang
        "balance_ratio": round(min(sizes) / max(sizes), 2) if sizes and max(sizes) else 0.0,
    }
    metrics.update(graph_summary(graph))
    return metrics


def compare_strategies(
    graph: Graph,
    enrollments: Optional[Mapping[str, Iterable[str]]] = None,
    strategies: Iterable[str] = STRATEGIES,
) -> pd.DataFrame:
    """Jalankan tiap strategi greedy dan bandingkan hasilnya dalam satu tabel."""
    rows = []
    for s in strategies:
        res = greedy_coloring(graph, strategy=s)
        m = schedule_metrics(graph, res, enrollments)
        rows.append({
            "Strategi": s,
            "Jumlah Slot": m["num_slots"],
            "Valid": m["is_valid"],
            "Bentrok Mahasiswa": m["num_student_clashes"],
            "Optimal": m["is_optimal"],
            "Urutan Proses": " > ".join(res.order),
        })
    return pd.DataFrame(rows)
