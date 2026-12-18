"""
graph_coloring.py
=================
Algoritma Greedy Graph Coloring untuk penjadwalan.

Konsep (sesuai materi Aplikasi Teori Graf):
    simpul = mata kuliah, sisi = konflik, warna = slot waktu.
    Dua simpul bertetangga tidak boleh berwarna sama, dengan jumlah warna
    sesedikit mungkin.

Algoritma utama : Welsh-Powell (greedy, urut derajat terbesar)
    1. Urutkan simpul berdasarkan derajat terbesar.
    2. Untuk tiap simpul, kumpulkan slot yang sudah dipakai tetangganya.
    3. Beri slot terkecil (mulai 1) yang tidak dipakai tetangga.
    4. Keputusan tidak pernah diubah lagi (ciri algoritma greedy).

Strategi tambahan (tetap greedy):
    - "input_order": urutan simpul apa adanya
    - "dsatur"     : pilih simpul dengan jumlah warna tetangga berbeda terbanyak

Catatan: hasil greedy SELALU valid, tetapi jumlah slot belum tentu minimum.
Karena itu tersedia fungsi pemeriksa optimalitas untuk graf kecil.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set, Tuple

from .graph_builder import Graph, Vertex

STRATEGIES: Tuple[str, ...] = ("welsh_powell", "input_order", "dsatur")

DEFAULT_SLOT_LABELS: Tuple[str, ...] = (
    "Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu",
)


# ---------------------------------------------------------------------- #
# Struktur hasil
# ---------------------------------------------------------------------- #
@dataclass
class ColoringStep:
    """Satu langkah pewarnaan (satu baris pada tabel proses langkah demi langkah)."""

    vertex: Vertex
    degree: int
    neighbor_colors: Dict[Vertex, int]  # hanya tetangga yang SUDAH berwarna
    chosen_slot: int

    @property
    def used_slots(self) -> List[int]:
        return sorted(set(self.neighbor_colors.values()))


@dataclass
class ColoringResult:
    """Hasil pewarnaan graf."""

    strategy: str
    order: List[Vertex]               # urutan simpul diproses
    coloring: Dict[Vertex, int]       # simpul -> slot (mulai 1)
    steps: List[ColoringStep] = field(default_factory=list)

    @property
    def num_colors(self) -> int:
        """Jumlah slot yang dipakai."""
        return max(self.coloring.values(), default=0)

    @property
    def slots(self) -> Dict[int, List[Vertex]]:
        """{slot: [mata kuliah, ...]} berurutan dari slot 1; isi mengikuti urutan proses."""
        result: Dict[int, List[Vertex]] = {s: [] for s in range(1, self.num_colors + 1)}
        for v in self.order:
            result[self.coloring[v]].append(v)
        return result


# ---------------------------------------------------------------------- #
# Urutan pewarnaan
# ---------------------------------------------------------------------- #
def order_vertices(graph: Graph, strategy: str = "welsh_powell") -> List[Vertex]:
    """Tentukan urutan pewarnaan simpul (statis).

    - "welsh_powell": derajat terbesar lebih dulu. Derajat sama dipertahankan
      sesuai urutan kemunculan data (sort Python bersifat stabil).
    - "input_order" : urutan simpul pada graf.

    "dsatur" bersifat dinamis (urutan ditentukan saat pewarnaan berjalan),
    sehingga tidak tersedia di sini; gunakan greedy_coloring(strategy="dsatur").
    """
    vertices = graph.vertices
    if strategy == "welsh_powell":
        return sorted(vertices, key=lambda v: -graph.degree(v))
    if strategy == "input_order":
        return vertices
    if strategy == "dsatur":
        raise ValueError("Urutan DSATUR dinamis; panggil greedy_coloring(strategy='dsatur').")
    raise ValueError(f"Strategi tidak dikenal: {strategy!r}. Pilihan: {STRATEGIES}")


def _smallest_free_slot(used: Set[int]) -> int:
    slot = 1
    while slot in used:
        slot += 1
    return slot


# ---------------------------------------------------------------------- #
# Greedy graph coloring
# ---------------------------------------------------------------------- #
def greedy_coloring(
    graph: Graph,
    strategy: str = "welsh_powell",
    order: Optional[Sequence[Vertex]] = None,
) -> ColoringResult:
    """Pewarnaan graf dengan algoritma greedy.

    Parameters
    ----------
    graph
        Graf konflik.
    strategy
        "welsh_powell" (default), "input_order", atau "dsatur".
    order
        (Opsional) urutan simpul kustom. Jika diberikan, strategi diabaikan
        dan urutan ini dipakai (harus memuat semua simpul tepat sekali).

    Returns
    -------
    ColoringResult
        Berisi pewarnaan, urutan proses, dan langkah-langkahnya.

    Kompleksitas
    ------------
    Pengurutan O(V log V); pewarnaan O(V + E) (tiap sisi diperiksa dua kali).
    DSATUR: O(V^2 + E).
    """
    if order is not None:
        _check_order(graph, order)
        return _color_in_order(graph, list(order), strategy="custom")

    if strategy == "dsatur":
        return _dsatur(graph)
    return _color_in_order(graph, order_vertices(graph, strategy), strategy)


def _check_order(graph: Graph, order: Sequence[Vertex]) -> None:
    if len(order) != graph.num_vertices or set(order) != set(graph.vertices):
        raise ValueError("order harus memuat setiap simpul graf tepat satu kali.")


def _color_in_order(graph: Graph, order: List[Vertex], strategy: str) -> ColoringResult:
    coloring: Dict[Vertex, int] = {}
    steps: List[ColoringStep] = []
    for v in order:
        nbr_colors = {u: coloring[u] for u in graph.neighbors(v) if u in coloring}
        slot = _smallest_free_slot(set(nbr_colors.values()))
        coloring[v] = slot
        steps.append(ColoringStep(v, graph.degree(v), nbr_colors, slot))
    return ColoringResult(strategy=strategy, order=order, coloring=coloring, steps=steps)


def _dsatur(graph: Graph) -> ColoringResult:
    coloring: Dict[Vertex, int] = {}
    steps: List[ColoringStep] = []
    order: List[Vertex] = []
    index = {v: i for i, v in enumerate(graph.vertices)}
    remaining = set(graph.vertices)

    def saturation(v: Vertex) -> int:
        return len({coloring[u] for u in graph.neighbors(v) if u in coloring})

    while remaining:
        # saturasi terbesar -> derajat terbesar -> urutan kemunculan
        v = min(remaining, key=lambda x: (-saturation(x), -graph.degree(x), index[x]))
        nbr_colors = {u: coloring[u] for u in graph.neighbors(v) if u in coloring}
        slot = _smallest_free_slot(set(nbr_colors.values()))
        coloring[v] = slot
        order.append(v)
        steps.append(ColoringStep(v, graph.degree(v), nbr_colors, slot))
        remaining.discard(v)
    return ColoringResult(strategy="dsatur", order=order, coloring=coloring, steps=steps)


# ---------------------------------------------------------------------- #
# Validasi
# ---------------------------------------------------------------------- #
def find_conflicts(graph: Graph, coloring: Dict[Vertex, int]) -> List[Tuple[Vertex, Vertex]]:
    """Sisi yang kedua ujungnya berwarna sama (jadwal bentrok)."""
    return [(u, v) for u, v in graph.edges if coloring.get(u) == coloring.get(v)]


def is_valid_coloring(graph: Graph, coloring: Dict[Vertex, int]) -> bool:
    """Valid jika semua simpul berwarna (>= 1) dan tidak ada sisi
    yang menghubungkan dua simpul berwarna sama."""
    if set(coloring) != set(graph.vertices):
        return False
    if any(c < 1 for c in coloring.values()):
        return False
    return not find_conflicts(graph, coloring)


# ---------------------------------------------------------------------- #
# Optimalitas (untuk graf kecil)
# ---------------------------------------------------------------------- #
def clique_lower_bound(graph: Graph, max_vertices: int = 40) -> Optional[int]:
    """Batas bawah bilangan kromatik: ukuran klik terbesar (Bron-Kerbosch).

    Klik berukuran k membutuhkan k warna berbeda, sehingga chi(G) >= k.
    Mengembalikan None jika graf terlalu besar (> max_vertices).
    """
    n = graph.num_vertices
    if n == 0:
        return 0
    if n > max_vertices:
        return None
    adj = {v: set(graph.neighbors(v)) for v in graph.vertices}
    best = 0

    def expand(r: int, p: Set[Vertex], x: Set[Vertex]) -> None:
        nonlocal best
        if not p and not x:
            best = max(best, r)
            return
        if r + len(p) <= best:
            return
        pivot = max(p | x, key=lambda u: len(adj[u] & p))
        for v in list(p - adj[pivot]):
            expand(r + 1, p & adj[v], x & adj[v])
            p.discard(v)
            x.add(v)

    expand(0, set(graph.vertices), set())
    return best


def chromatic_number_exact(graph: Graph, max_vertices: int = 15) -> Optional[int]:
    """Bilangan kromatik chi(G) eksak dengan backtracking (graf kecil).

    Mencoba k = 1, 2, ... sampai ada pewarnaan-k yang valid. Mengembalikan
    None jika graf terlalu besar (> max_vertices) karena masalah ini NP-hard.
    """
    n = graph.num_vertices
    if n == 0:
        return 0
    if n > max_vertices:
        return None
    verts = sorted(graph.vertices, key=lambda v: -graph.degree(v))
    nbrs = {v: set(graph.neighbors(v)) for v in verts}

    def can_color(k: int) -> bool:
        color: Dict[Vertex, int] = {}

        def bt(i: int, used: int) -> bool:
            if i == len(verts):
                return True
            v = verts[i]
            banned = {color[u] for u in nbrs[v] if u in color}
            # simetri: warna baru hanya boleh used + 1
            for c in range(1, min(used + 1, k) + 1):
                if c in banned:
                    continue
                color[v] = c
                if bt(i + 1, max(used, c)):
                    return True
                del color[v]
            return False

        return bt(0, 0)

    for k in range(1, n + 1):
        if can_color(k):
            return k
    return n  # tidak tercapai, pengaman


def analyze_optimality(graph: Graph, result: ColoringResult, exact_limit: int = 15) -> Dict[str, object]:
    """Ringkasan: apakah jumlah slot hasil greedy sudah minimum?

    Returns dict dengan kunci:
        num_colors, lower_bound (klik terbesar), upper_bound (Delta + 1),
        exact (chi(G) atau None), is_optimal (True/False/None), message.
    """
    lower = clique_lower_bound(graph)
    upper = graph.max_degree() + 1 if graph.num_vertices else 0
    exact = chromatic_number_exact(graph, max_vertices=exact_limit)
    used = result.num_colors

    if exact is not None:
        is_opt: Optional[bool] = used == exact
    elif lower is not None and used == lower:
        is_opt = True
    else:
        is_opt = None

    if is_opt is True:
        msg = f"Optimal: {used} slot sama dengan bilangan kromatik minimum."
    elif is_opt is False:
        msg = f"Belum optimal: greedy memakai {used} slot, minimum yang mungkin {exact} slot."
    else:
        msg = f"Tidak dapat dipastikan optimal (graf besar). Batas bawah {lower}, batas atas {upper}."
    return {
        "num_colors": used,
        "lower_bound": lower,
        "upper_bound": upper,
        "exact": exact,
        "is_optimal": is_opt,
        "message": msg,
    }


# ---------------------------------------------------------------------- #
# Jadwal
# ---------------------------------------------------------------------- #
def build_schedule(
    result: ColoringResult,
    slot_labels: Optional[Sequence[str]] = None,
) -> Dict[str, List[Vertex]]:
    """Ubah slot numerik menjadi jadwal berlabel, mis. {"Senin": ["KAL", "SD"], ...}.

    Jika slot lebih banyak daripada label, label cadangan "Slot n" dipakai.
    """
    labels = list(slot_labels) if slot_labels else list(DEFAULT_SLOT_LABELS)
    schedule: Dict[str, List[Vertex]] = {}
    for slot, courses in result.slots.items():
        label = labels[slot - 1] if slot <= len(labels) else f"Slot {slot}"
        schedule[label] = courses
    return schedule
