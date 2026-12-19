"""
graph_visualization.py
======================
Visualisasi graf konflik (simpul = mata kuliah, sisi = konflik, warna = slot).

Semua fungsi mengembalikan `matplotlib.figure.Figure` (bukan memakai pyplot
global) sehingga aman dipakai di Streamlit:  st.pyplot(fig)
"""

from __future__ import annotations

from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import networkx as nx
from matplotlib.figure import Figure
from matplotlib.patches import Patch

from algorithms import Graph
from algorithms.graph_coloring import DEFAULT_SLOT_LABELS

# Palet 12 warna (cukup untuk 12 slot; selebihnya berulang)
SLOT_COLORS: Tuple[str, ...] = (
    "#E4572E", "#2E86AB", "#59A14F", "#F2B134", "#8E6BBF", "#17BECF",
    "#E377C2", "#8C6D31", "#7F7F7F", "#BCBD22", "#1F4E79", "#D95F02",
)
UNCOLORED = "#D9D9D9"
EDGE_COLOR = "#8A8F98"
CLASH_COLOR = "#C0392B"


def slot_color(slot: int) -> str:
    """Warna untuk slot ke-`slot` (mulai 1)."""
    return SLOT_COLORS[(slot - 1) % len(SLOT_COLORS)]


def slot_label(slot: int, labels: Optional[Sequence[str]] = None) -> str:
    """Label slot, mis. 1 -> 'Senin'; jika label habis -> 'Slot n'."""
    labels = list(labels) if labels else list(DEFAULT_SLOT_LABELS)
    return labels[slot - 1] if 1 <= slot <= len(labels) else f"Slot {slot}"


def _text_color(hex_color: str) -> str:
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "black" if (0.299 * r + 0.587 * g + 0.114 * b) > 160 else "white"


def _layout(g: nx.Graph, name: str, seed: int) -> Dict[str, Tuple[float, float]]:
    if name == "circular":
        return nx.circular_layout(g)
    if name == "shell":
        return nx.shell_layout(g)
    return nx.spring_layout(g, seed=seed, k=1.6 / max(len(g), 1) ** 0.5, iterations=200)


def plot_conflict_graph(
    graph: Graph,
    coloring: Optional[Mapping[str, int]] = None,
    slot_labels: Optional[Sequence[str]] = None,
    layout: str = "spring",
    title: Optional[str] = None,
    figsize: Tuple[float, float] = (8, 6),
    seed: int = 42,
    show_legend: bool = True,
) -> Figure:
    """Gambar graf konflik.

    Parameters
    ----------
    graph      : graf dari `build_conflict_graph`.
    coloring   : `result.coloring`. Jika None, simpul abu-abu (graf belum diwarnai).
    layout     : "spring" (default), "circular", atau "shell".
    seed       : mengunci posisi spring agar gambar konsisten antar render.
    """
    fig = Figure(figsize=figsize, dpi=120)
    ax = fig.subplots()
    ax.set_axis_off()

    if graph.num_vertices == 0:
        ax.text(0.5, 0.5, "Graf kosong", ha="center", va="center", fontsize=14, color="gray")
        return fig

    g = nx.Graph()
    g.add_nodes_from(graph.vertices)
    g.add_edges_from(graph.edges)
    pos = _layout(g, layout, seed)

    # Sisi yang kedua ujungnya berwarna sama = bentrok (merah, putus-putus)
    clash = [(u, v) for u, v in g.edges if coloring and coloring.get(u) == coloring.get(v)]
    normal = [e for e in g.edges if e not in clash and (e[1], e[0]) not in clash]
    nx.draw_networkx_edges(g, pos, edgelist=normal, ax=ax, edge_color=EDGE_COLOR, width=1.4, alpha=0.8)
    if clash:
        nx.draw_networkx_edges(g, pos, edgelist=clash, ax=ax, edge_color=CLASH_COLOR,
                               width=2.4, style="dashed")

    colors = [slot_color(coloring[v]) if coloring and v in coloring else UNCOLORED for v in g.nodes]
    nx.draw_networkx_nodes(g, pos, ax=ax, node_color=colors, node_size=1100,
                           edgecolors="white", linewidths=2)
    for v, c in zip(g.nodes, colors):
        x, y = pos[v]
        ax.text(x, y, v, ha="center", va="center", fontsize=9, fontweight="bold",
                color=_text_color(c))

    if show_legend and coloring:
        used = sorted({coloring[v] for v in g.nodes if v in coloring})
        handles = [Patch(facecolor=slot_color(s), label=f"{slot_label(s, slot_labels)} (slot {s})")
                   for s in used]
        if clash:
            handles.append(Patch(facecolor="none", edgecolor=CLASH_COLOR, label="Sisi bentrok"))
        ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.0, 1.0), frameon=False,
                  title="Slot waktu")

    ax.set_title(title or f"Graf Konflik  (|V| = {graph.num_vertices}, |E| = {graph.num_edges})",
                 fontsize=12, fontweight="bold")
    ax.margins(0.12)
    fig.tight_layout()
    return fig


def plot_degree_distribution(
    graph: Graph,
    coloring: Optional[Mapping[str, int]] = None,
    figsize: Tuple[float, float] = (7, 3.5),
) -> Figure:
    """Diagram batang derajat tiap mata kuliah (urut menurun = urutan Welsh-Powell)."""
    fig = Figure(figsize=figsize, dpi=120)
    ax = fig.subplots()
    if graph.num_vertices == 0:
        ax.text(0.5, 0.5, "Graf kosong", ha="center", va="center", color="gray")
        ax.set_axis_off()
        return fig

    items: List[Tuple[str, int]] = sorted(graph.degrees().items(), key=lambda kv: -kv[1])
    names = [k for k, _ in items]
    vals = [d for _, d in items]
    colors = [slot_color(coloring[k]) if coloring and k in coloring else "#2E86AB" for k in names]
    bars = ax.bar(names, vals, color=colors)
    ax.bar_label(bars, padding=2, fontsize=8)
    ax.set_ylabel("Derajat d(v)")
    ax.set_title("Derajat Mata Kuliah (jumlah konflik)", fontsize=11, fontweight="bold")
    ax.set_ylim(0, max(vals) + 1)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(axis="x", labelrotation=45 if len(names) > 8 else 0)
    fig.tight_layout()
    return fig
