"""
schedule_visualization.py
=========================
Visualisasi jadwal: tabel jadwal per slot, sebaran matkul per slot, dan
jadwal per mahasiswa.

Input utama adalah `schedule` hasil `algorithms.build_schedule(result, labels)`,
yaitu {label_slot: [kode matkul]} berurutan dari slot 1.
"""

from __future__ import annotations

from typing import Iterable, List, Mapping, Optional, Sequence, Tuple

import pandas as pd
from matplotlib.figure import Figure

from .graph_visualization import _text_color, slot_color, slot_label


def _name(code: str, catalog: Optional[Mapping[str, str]]) -> str:
    """'KAL - Kalkulus' jika ada nama yang berbeda dari kode, selain itu 'KAL'."""
    full = (catalog or {}).get(code, code)
    return code if full == code else f"{code} - {full}"


def schedule_to_dataframe(
    schedule: Mapping[str, List[str]],
    catalog: Optional[Mapping[str, str]] = None,
) -> pd.DataFrame:
    """Jadwal -> DataFrame: Slot | Hari | Mata Kuliah | Jumlah."""
    rows = []
    for i, (label, courses) in enumerate(schedule.items(), start=1):
        rows.append({
            "Slot": i,
            "Hari": label,
            "Mata Kuliah": ", ".join(_name(c, catalog) for c in courses),
            "Jumlah": len(courses),
        })
    return pd.DataFrame(rows, columns=["Slot", "Hari", "Mata Kuliah", "Jumlah"])


def student_schedule_dataframe(
    enrollments: Mapping[str, Iterable[str]],
    coloring: Mapping[str, int],
    slot_labels: Optional[Sequence[str]] = None,
    catalog: Optional[Mapping[str, str]] = None,
) -> pd.DataFrame:
    """Jadwal per mahasiswa: Mahasiswa | Slot | Hari | Mata Kuliah (urut slot)."""
    rows = []
    for student, taken in enrollments.items():
        for c in sorted(dict.fromkeys(taken), key=lambda x: coloring.get(x, 10**6)):
            if c in coloring:
                rows.append({
                    "Mahasiswa": student,
                    "Slot": coloring[c],
                    "Hari": slot_label(coloring[c], slot_labels),
                    "Mata Kuliah": _name(c, catalog),
                })
    return pd.DataFrame(rows, columns=["Mahasiswa", "Slot", "Hari", "Mata Kuliah"])


def plot_schedule_table(
    schedule: Mapping[str, List[str]],
    catalog: Optional[Mapping[str, str]] = None,
    title: str = "Jadwal Hasil Pewarnaan Graf",
    figsize: Optional[Tuple[float, float]] = None,
) -> Figure:
    """Tabel jadwal berwarna (warna sel Hari sama dengan warna simpul pada graf)."""
    df = schedule_to_dataframe(schedule, catalog)
    n = max(len(df), 1)
    fig = Figure(figsize=figsize or (9, 0.9 + 0.5 * n), dpi=120)
    ax = fig.subplots()
    ax.set_axis_off()
    if df.empty:
        ax.text(0.5, 0.5, "Belum ada jadwal", ha="center", va="center", color="gray")
        return fig

    cells = [[r["Hari"], r["Mata Kuliah"], str(r["Jumlah"])] for _, r in df.iterrows()]
    table = ax.table(cellText=cells, colLabels=["Hari (Slot)", "Mata Kuliah", "Jumlah"],
                     colWidths=[0.2, 0.68, 0.12], cellLoc="left", loc="upper center")
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 1.9)

    for (row, col), cell in table.get_celld().items():
        cell.set_edgecolor("white")
        if row == 0:
            cell.set_facecolor("#2F3640")
            cell.set_text_props(color="white", fontweight="bold")
        elif col == 0:
            color = slot_color(row)
            cell.set_facecolor(color)
            cell.set_text_props(color=_text_color(color), fontweight="bold")
        else:
            cell.set_facecolor("#F5F6F8" if row % 2 else "#FFFFFF")
            if col == 2:
                cell.set_text_props(ha="center")
    ax.set_title(title, fontsize=12, fontweight="bold")
    fig.tight_layout()
    return fig


def plot_slot_distribution(
    schedule: Mapping[str, List[str]],
    figsize: Tuple[float, float] = (6, 3.2),
) -> Figure:
    """Diagram batang jumlah mata kuliah per slot (melihat keseimbangan jadwal)."""
    fig = Figure(figsize=figsize, dpi=120)
    ax = fig.subplots()
    if not schedule:
        ax.text(0.5, 0.5, "Belum ada jadwal", ha="center", va="center", color="gray")
        ax.set_axis_off()
        return fig
    labels = list(schedule)
    vals = [len(c) for c in schedule.values()]
    bars = ax.bar(labels, vals, color=[slot_color(i) for i in range(1, len(labels) + 1)])
    ax.bar_label(bars, padding=2, fontsize=9)
    ax.set_ylabel("Jumlah mata kuliah")
    ax.set_ylim(0, max(vals) + 1)
    ax.set_title("Sebaran Mata Kuliah per Slot", fontsize=11, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig
