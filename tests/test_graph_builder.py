"""Pengujian graph_builder: representasi graf dan graf konflik.
Jalankan dari root proyek:  python -m pytest tests -v
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from algorithms.graph_builder import (
    Graph,
    build_conflict_graph,
    conflict_reasons,
    enrollments_from_records,
)

# Data mahasiswa dari materi (slide 26)
ENROLL = {
    "Andi": ["KAL", "FIS", "LOG"],
    "Budi": ["KAL", "KIM", "ING"],
    "Citra": ["FIS", "ING", "SD"],
    "Dewi": ["LOG", "SD", "DP"],
    "Eka": ["KIM", "DP"],
}


# ---------------------- Graph dasar ---------------------- #
def test_graph_g1_dari_materi():
    g = Graph(["1", "2", "3", "4"],
              [("1", "2"), ("1", "3"), ("2", "3"), ("2", "4"), ("3", "4")])
    assert g.num_vertices == 4 and g.num_edges == 5
    assert g.degrees() == {"1": 2, "2": 3, "3": 3, "4": 2}
    assert g.has_edge("1", "2") and g.has_edge("2", "1")
    assert not g.has_edge("1", "4")  # simpul 1 tidak bertetangga dengan 4


def test_sisi_ganda_diabaikan():
    g = Graph()
    assert g.add_edge("A", "B") is True
    assert g.add_edge("B", "A") is False
    assert g.num_edges == 1


def test_gelang_ditolak():
    with pytest.raises(ValueError):
        Graph().add_edge("A", "A")


def test_simpul_terpencil():
    g = Graph(["A", "B", "C"], [("A", "B")])
    assert g.degree("C") == 0
    assert g.neighbors("C") == []


def test_simpul_tidak_ada():
    with pytest.raises(KeyError):
        Graph(["A"]).degree("Z")


def test_edges_tiap_sisi_sekali():
    g = Graph(edges=[("A", "B"), ("B", "C"), ("C", "A")])
    assert len(g.edges) == 3
    assert len({frozenset(e) for e in g.edges}) == 3


def test_from_adjacency():
    g = Graph.from_adjacency({"A": ["B", "C"], "B": ["A"], "C": ["A"]})
    assert g.num_edges == 2


def test_graf_lengkap_jumlah_sisi():
    for n in range(1, 8):
        vs = [str(i) for i in range(n)]
        g = Graph(vs, [(vs[i], vs[j]) for i in range(n) for j in range(i + 1, n)])
        assert g.num_edges == n * (n - 1) // 2


# ---------------------- Graf konflik ---------------------- #
def test_graf_konflik_materi():
    g = build_conflict_graph(ENROLL)
    assert g.num_vertices == 7
    assert g.num_edges == 13  # slide 27: 7 simpul, 13 sisi


def test_derajat_sesuai_slide_28():
    d = build_conflict_graph(ENROLL).degrees()
    assert d == {"KAL": 4, "FIS": 4, "LOG": 4, "KIM": 3, "ING": 4, "SD": 4, "DP": 3}


def test_lemma_jabat_tangan_26():
    g = build_conflict_graph(ENROLL)
    assert sum(g.degrees().values()) == 26 == 2 * 13
    assert g.handshaking_holds()


def test_konflik_andi_membentuk_segitiga():
    g = build_conflict_graph({"Andi": ["KAL", "FIS", "LOG"]})
    assert g.num_edges == 3
    assert all(g.has_edge(a, b) for a, b in [("KAL", "FIS"), ("KAL", "LOG"), ("FIS", "LOG")])


def test_urutan_simpul_mengikuti_kemunculan():
    assert build_conflict_graph(ENROLL).vertices == ["KAL", "FIS", "LOG", "KIM", "ING", "SD", "DP"]


def test_sisi_dari_banyak_mahasiswa_dicatat_sekali():
    g = build_conflict_graph({"A": ["X", "Y"], "B": ["X", "Y"], "C": ["Y", "X"]})
    assert g.num_edges == 1


def test_satu_mata_kuliah_tanpa_konflik():
    g = build_conflict_graph({"A": ["X"], "B": ["Y"]})
    assert g.num_vertices == 2 and g.num_edges == 0


def test_duplikat_dan_spasi_dirapikan():
    g = build_conflict_graph({"A": [" X ", "X", "Y", ""]})
    assert g.vertices == ["X", "Y"] and g.num_edges == 1


def test_courses_opsional_menjaga_simpul_terpencil():
    g = build_conflict_graph({"A": ["X", "Y"]}, courses=["X", "Y", "Z"])
    assert g.degree("Z") == 0 and g.num_vertices == 3


def test_course_tidak_dikenal_ditolak():
    with pytest.raises(ValueError):
        build_conflict_graph({"A": ["X", "Q"]}, courses=["X", "Y"])


def test_data_kosong():
    g = build_conflict_graph({})
    assert g.num_vertices == 0 and g.num_edges == 0


def test_enrollments_from_records():
    rec = [("Andi", "KAL"), ("Andi", "FIS"), ("Budi", "KAL"), ("Andi", "KAL")]
    assert enrollments_from_records(rec) == {"Andi": ["KAL", "FIS"], "Budi": ["KAL"]}


def test_conflict_reasons():
    r = conflict_reasons(ENROLL)
    assert r[frozenset(("KAL", "FIS"))] == ["Andi"]
    assert r[frozenset(("KIM", "DP"))] == ["Eka"]
    assert len(r) == 13
