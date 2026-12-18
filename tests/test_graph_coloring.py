"""Pengujian graph_coloring: Greedy Graph Coloring (Welsh-Powell, dll).
Jalankan dari root proyek:  python -m pytest tests -v
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from algorithms.graph_builder import Graph, build_conflict_graph
from algorithms.graph_coloring import (
    analyze_optimality,
    build_schedule,
    chromatic_number_exact,
    clique_lower_bound,
    find_conflicts,
    greedy_coloring,
    is_valid_coloring,
    order_vertices,
)

ENROLL = {
    "Andi": ["KAL", "FIS", "LOG"],
    "Budi": ["KAL", "KIM", "ING"],
    "Citra": ["FIS", "ING", "SD"],
    "Dewi": ["LOG", "SD", "DP"],
    "Eka": ["KIM", "DP"],
}


def kn(n):
    vs = [str(i) for i in range(n)]
    return Graph(vs, [(vs[i], vs[j]) for i in range(n) for j in range(i + 1, n)])


def cn(n):
    vs = [str(i) for i in range(n)]
    return Graph(vs, [(vs[i], vs[(i + 1) % n]) for i in range(n)])


def crown():
    """Graf mahkota: bipartit (chi = 2) tetapi urutan buruk membuat greedy memakai 3 warna."""
    g = Graph(["a1", "b1", "a2", "b2", "a3", "b3"])
    for i in (1, 2, 3):
        for j in (1, 2, 3):
            if i != j:
                g.add_edge(f"a{i}", f"b{j}")
    return g


# ---------------------- Urutan ---------------------- #
def test_urutan_welsh_powell_sesuai_slide_30():
    g = build_conflict_graph(ENROLL)
    assert order_vertices(g, "welsh_powell") == ["KAL", "FIS", "LOG", "ING", "SD", "KIM", "DP"]


def test_urutan_input_order():
    g = build_conflict_graph(ENROLL)
    assert order_vertices(g, "input_order") == g.vertices


def test_strategi_tidak_dikenal():
    with pytest.raises(ValueError):
        greedy_coloring(build_conflict_graph(ENROLL), strategy="acak")


def test_urutan_derajat_menurun():
    g = build_conflict_graph(ENROLL)
    degs = [g.degree(v) for v in order_vertices(g)]
    assert degs == sorted(degs, reverse=True)


# ---------------------- Kasus materi ---------------------- #
def test_hasil_welsh_powell_sesuai_slide_30():
    r = greedy_coloring(build_conflict_graph(ENROLL))
    assert r.coloring == {"KAL": 1, "FIS": 2, "LOG": 3, "ING": 3, "SD": 1, "KIM": 2, "DP": 4}
    assert r.num_colors == 4


def test_jadwal_sesuai_slide_31():
    r = greedy_coloring(build_conflict_graph(ENROLL))
    assert build_schedule(r) == {
        "Senin": ["KAL", "SD"],
        "Selasa": ["FIS", "KIM"],
        "Rabu": ["LOG", "ING"],
        "Kamis": ["DP"],
    }


def test_langkah_proses_slide_30():
    r = greedy_coloring(build_conflict_graph(ENROLL))
    s = {st.vertex: st for st in r.steps}
    assert s["KAL"].neighbor_colors == {}
    assert s["FIS"].neighbor_colors == {"KAL": 1}
    assert s["ING"].neighbor_colors == {"FIS": 2, "KAL": 1}
    assert s["SD"].neighbor_colors == {"ING": 3, "FIS": 2, "LOG": 3}
    assert s["DP"].used_slots == [1, 2, 3]
    assert [st.chosen_slot for st in r.steps] == [1, 2, 3, 3, 1, 2, 4]


def test_hasil_valid_tanpa_bentrok():
    g = build_conflict_graph(ENROLL)
    r = greedy_coloring(g)
    assert is_valid_coloring(g, r.coloring)
    assert find_conflicts(g, r.coloring) == []


def test_empat_slot_adalah_optimal_slide_32():
    g = build_conflict_graph(ENROLL)
    assert chromatic_number_exact(g) == 4      # tidak bisa 3 slot
    assert clique_lower_bound(g) == 3          # klik KAL-FIS-LOG
    info = analyze_optimality(g, greedy_coloring(g))
    assert info["is_optimal"] is True and info["exact"] == 4


def test_semua_strategi_valid_pada_kasus_materi():
    g = build_conflict_graph(ENROLL)
    for s in ("welsh_powell", "input_order", "dsatur"):
        r = greedy_coloring(g, strategy=s)
        assert is_valid_coloring(g, r.coloring)
        assert r.num_colors == 4


# ---------------------- Graf khusus ---------------------- #
@pytest.mark.parametrize("n", range(1, 9))
def test_graf_lengkap_butuh_n_warna(n):
    assert greedy_coloring(kn(n)).num_colors == n


@pytest.mark.parametrize("n,expected", [(3, 3), (4, 2), (5, 3), (6, 2), (7, 3), (8, 2)])
def test_graf_lingkaran(n, expected):
    g = cn(n)
    r = greedy_coloring(g, strategy="input_order")
    assert is_valid_coloring(g, r.coloring)
    assert r.num_colors == expected
    assert chromatic_number_exact(g) == expected


def test_graf_tanpa_sisi_satu_slot():
    g = Graph(["A", "B", "C"])
    r = greedy_coloring(g)
    assert r.num_colors == 1 and set(r.coloring.values()) == {1}


def test_graf_kosong():
    g = Graph()
    r = greedy_coloring(g)
    assert r.num_colors == 0 and r.coloring == {} and r.slots == {}
    assert chromatic_number_exact(g) == 0


def test_satu_simpul():
    r = greedy_coloring(Graph(["A"]))
    assert r.coloring == {"A": 1}


def test_batas_atas_delta_plus_satu():
    g = build_conflict_graph(ENROLL)
    for s in ("welsh_powell", "input_order", "dsatur"):
        assert greedy_coloring(g, strategy=s).num_colors <= g.max_degree() + 1


# ---------------------- Greedy tidak selalu optimal ---------------------- #
def test_greedy_bisa_tidak_optimal():
    g = crown()
    assert chromatic_number_exact(g) == 2
    r = greedy_coloring(g, strategy="input_order")
    assert is_valid_coloring(g, r.coloring)   # tetap valid
    assert r.num_colors == 3                  # tetapi tidak minimum
    info = analyze_optimality(g, r)
    assert info["is_optimal"] is False


def test_dsatur_menyelesaikan_graf_mahkota():
    g = crown()
    assert greedy_coloring(g, strategy="dsatur").num_colors == 2


# ---------------------- Urutan kustom & validasi ---------------------- #
def test_urutan_kustom():
    g = build_conflict_graph(ENROLL)
    order = list(reversed(g.vertices))
    r = greedy_coloring(g, order=order)
    assert r.order == order and is_valid_coloring(g, r.coloring)


def test_urutan_kustom_tidak_lengkap_ditolak():
    g = build_conflict_graph(ENROLL)
    with pytest.raises(ValueError):
        greedy_coloring(g, order=["KAL", "FIS"])


def test_deteksi_jadwal_bentrok():
    g = build_conflict_graph(ENROLL)
    bad = {v: 1 for v in g.vertices}
    assert not is_valid_coloring(g, bad)
    assert len(find_conflicts(g, bad)) == 13


def test_pewarnaan_tidak_lengkap_tidak_valid():
    g = build_conflict_graph(ENROLL)
    assert not is_valid_coloring(g, {"KAL": 1})


def test_deterministik():
    g = build_conflict_graph(ENROLL)
    assert greedy_coloring(g).coloring == greedy_coloring(g).coloring


# ---------------------- Jadwal ---------------------- #
def test_label_slot_kustom_dan_cadangan():
    r = greedy_coloring(build_conflict_graph(ENROLL))
    s = build_schedule(r, slot_labels=["Sesi A", "Sesi B"])
    assert list(s) == ["Sesi A", "Sesi B", "Slot 3", "Slot 4"]


def test_semua_mata_kuliah_terjadwal_tepat_sekali():
    g = build_conflict_graph(ENROLL)
    s = build_schedule(greedy_coloring(g))
    flat = [c for cs in s.values() for c in cs]
    assert sorted(flat) == sorted(g.vertices)


def test_tidak_ada_mahasiswa_bentrok_pada_jadwal():
    g = build_conflict_graph(ENROLL)
    s = build_schedule(greedy_coloring(g))
    for courses in s.values():
        for student, taken in ENROLL.items():
            assert len(set(taken) & set(courses)) <= 1, f"{student} bentrok"
