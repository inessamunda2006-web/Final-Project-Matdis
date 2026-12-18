"""
graph_builder.py
================
Representasi graf dan pembentukan graf konflik mata kuliah.

Materi acuan (Matematika Diskrit, ITS):
- Teori Graf   : G = (V, E), graf sederhana, derajat, lemma jabat tangan
- Aplikasi Graf: graf konflik (simpul = mata kuliah, sisi = ada mahasiswa
                 yang mengambil kedua mata kuliah tersebut)

Graf yang dipakai adalah GRAF SEDERHANA TAK-BERARAH:
tanpa gelang (loop) dan tanpa sisi ganda. Sisi yang muncul dari beberapa
mahasiswa cukup dicatat sekali.

Modul ini tidak bergantung pada library eksternal (pure Python).
"""

from __future__ import annotations

from itertools import combinations
from typing import Dict, FrozenSet, Iterable, List, Mapping, Optional, Sequence, Tuple

Vertex = str
Edge = Tuple[Vertex, Vertex]


class Graph:
    """Graf sederhana tak-berarah G = (V, E) dengan daftar ketetanggaan.

    Urutan simpul dan urutan tetangga mengikuti urutan penambahan
    (insertion order), sehingga hasil algoritma selalu deterministik.
    """

    def __init__(
        self,
        vertices: Optional[Iterable[Vertex]] = None,
        edges: Optional[Iterable[Edge]] = None,
    ) -> None:
        # dict dipakai sebagai "ordered set": kunci = tetangga, nilai diabaikan
        self._adj: Dict[Vertex, Dict[Vertex, None]] = {}
        for v in vertices or []:
            self.add_vertex(v)
        for u, v in edges or []:
            self.add_edge(u, v)

    # ------------------------------------------------------------------ #
    # Pembentukan graf
    # ------------------------------------------------------------------ #
    def add_vertex(self, v: Vertex) -> None:
        """Tambah simpul. Jika sudah ada, tidak terjadi apa-apa."""
        if v not in self._adj:
            self._adj[v] = {}

    def add_edge(self, u: Vertex, v: Vertex) -> bool:
        """Tambah sisi (u, v). Simpul yang belum ada otomatis ditambahkan.

        Returns
        -------
        bool
            True jika sisi baru ditambahkan, False jika sisi sudah ada.

        Raises
        ------
        ValueError
            Jika u == v (gelang tidak diperbolehkan pada graf sederhana).
        """
        if u == v:
            raise ValueError(
                f"Gelang (loop) tidak diperbolehkan pada graf konflik: ({u}, {v})"
            )
        self.add_vertex(u)
        self.add_vertex(v)
        if v in self._adj[u]:
            return False
        self._adj[u][v] = None
        self._adj[v][u] = None
        return True

    @classmethod
    def from_adjacency(cls, adjacency: Mapping[Vertex, Iterable[Vertex]]) -> "Graph":
        """Bangun graf dari dictionary ketetanggaan {simpul: [tetangga, ...]}."""
        g = cls(vertices=adjacency.keys())
        for u, nbrs in adjacency.items():
            for v in nbrs:
                g.add_edge(u, v)
        return g

    # ------------------------------------------------------------------ #
    # Query
    # ------------------------------------------------------------------ #
    @property
    def vertices(self) -> List[Vertex]:
        """Daftar simpul V (urut sesuai penambahan)."""
        return list(self._adj)

    @property
    def edges(self) -> List[Edge]:
        """Daftar sisi E; tiap sisi muncul sekali, dalam urutan simpul graf."""
        index = {v: i for i, v in enumerate(self._adj)}
        result: List[Edge] = []
        for u in self._adj:
            for v in self._adj[u]:
                if index[v] > index[u]:
                    result.append((u, v))
        return result

    @property
    def num_vertices(self) -> int:
        return len(self._adj)

    @property
    def num_edges(self) -> int:
        return sum(len(n) for n in self._adj.values()) // 2

    def has_vertex(self, v: Vertex) -> bool:
        return v in self._adj

    def has_edge(self, u: Vertex, v: Vertex) -> bool:
        return u in self._adj and v in self._adj[u]

    def neighbors(self, v: Vertex) -> List[Vertex]:
        """Tetangga simpul v (simpul yang terhubung langsung)."""
        self._require(v)
        return list(self._adj[v])

    def degree(self, v: Vertex) -> int:
        """Derajat d(v) = banyak sisi yang bersisian dengan v."""
        self._require(v)
        return len(self._adj[v])

    def degrees(self) -> Dict[Vertex, int]:
        return {v: len(n) for v, n in self._adj.items()}

    def max_degree(self) -> int:
        return max((len(n) for n in self._adj.values()), default=0)

    def adjacency_list(self) -> Dict[Vertex, List[Vertex]]:
        """Salinan daftar ketetanggaan: {simpul: [tetangga, ...]}."""
        return {v: list(n) for v, n in self._adj.items()}

    def handshaking_holds(self) -> bool:
        """Cek lemma jabat tangan: jumlah derajat = 2|E|."""
        return sum(self.degrees().values()) == 2 * self.num_edges

    # ------------------------------------------------------------------ #
    # Dunder
    # ------------------------------------------------------------------ #
    def __len__(self) -> int:
        return self.num_vertices

    def __contains__(self, v: object) -> bool:
        return v in self._adj

    def __repr__(self) -> str:
        return f"Graph(|V|={self.num_vertices}, |E|={self.num_edges})"

    def _require(self, v: Vertex) -> None:
        if v not in self._adj:
            raise KeyError(f"Simpul tidak ditemukan: {v!r}")


# ---------------------------------------------------------------------- #
# Graf konflik mata kuliah
# ---------------------------------------------------------------------- #
def _clean_courses(courses: Iterable[str]) -> List[str]:
    """Rapikan daftar mata kuliah satu mahasiswa: strip spasi, buang kosong
    dan duplikat (urutan kemunculan dipertahankan)."""
    cleaned = (str(c).strip() for c in courses)
    return list(dict.fromkeys(c for c in cleaned if c))


def enrollments_from_records(
    records: Iterable[Tuple[str, str]],
) -> Dict[str, List[str]]:
    """Ubah data format panjang [(mahasiswa, mata_kuliah), ...] menjadi
    {mahasiswa: [mata_kuliah, ...]}.

    Berguna jika dataset CSV berbentuk dua kolom: student, course.
    """
    result: Dict[str, List[str]] = {}
    for student, course in records:
        result.setdefault(str(student).strip(), []).append(course)
    return {s: _clean_courses(c) for s, c in result.items()}


def build_conflict_graph(
    enrollments: Mapping[str, Iterable[str]],
    courses: Optional[Sequence[str]] = None,
) -> Graph:
    """Bangun graf konflik dari data pengambilan mata kuliah.

    Aturan (Langkah 1 pada materi): untuk setiap mahasiswa, ambil semua
    pasangan mata kuliah yang ia ambil. Jika seseorang mengambil A dan B,
    maka A dan B konflik, sehingga ditambahkan sisi (A, B).

    Parameters
    ----------
    enrollments
        {nama_mahasiswa: [mata_kuliah, ...]}.
    courses
        (Opsional) daftar lengkap mata kuliah. Berguna agar mata kuliah yang
        tidak konflik dengan siapa pun tetap menjadi simpul terpencil
        (isolated vertex). Jika diberikan, mata kuliah di enrollments yang
        tidak ada di daftar ini akan memunculkan ValueError.
        Jika tidak diberikan, simpul dibuat sesuai urutan kemunculan pertama.

    Returns
    -------
    Graph
        Graf sederhana tak-berarah: simpul = mata kuliah, sisi = konflik.
    """
    graph = Graph()
    known = None
    if courses is not None:
        ordered = _clean_courses(courses)
        known = set(ordered)
        for c in ordered:
            graph.add_vertex(c)

    for student, taken in enrollments.items():
        taken_clean = _clean_courses(taken)
        if known is not None:
            unknown = [c for c in taken_clean if c not in known]
            if unknown:
                raise ValueError(
                    f"Mahasiswa {student!r} mengambil mata kuliah yang tidak "
                    f"ada di daftar courses: {unknown}"
                )
        for c in taken_clean:
            graph.add_vertex(c)
        for a, b in combinations(taken_clean, 2):
            graph.add_edge(a, b)
    return graph


def conflict_reasons(
    enrollments: Mapping[str, Iterable[str]],
) -> Dict[FrozenSet[str], List[str]]:
    """Mahasiswa mana yang menyebabkan tiap konflik.

    Returns
    -------
    dict
        {frozenset({A, B}): [mahasiswa yang mengambil A dan B]}.
        Dipakai dashboard untuk menjelaskan mengapa dua mata kuliah
        tidak boleh dijadwalkan bersamaan.
    """
    reasons: Dict[FrozenSet[str], List[str]] = {}
    for student, taken in enrollments.items():
        for a, b in combinations(_clean_courses(taken), 2):
            reasons.setdefault(frozenset((a, b)), []).append(student)
    return reasons
