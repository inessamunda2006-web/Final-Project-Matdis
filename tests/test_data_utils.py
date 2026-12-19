"""Pengujian Anggota 2: data_loader, validation, metrics, dan visualisasi.
Jalankan dari root proyek:  python -m pytest tests -v
"""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import pytest

from algorithms import build_conflict_graph, build_schedule, greedy_coloring
from utils import (
    DataFormatError, compare_strategies, degree_table, find_student_clashes,
    graph_density, graph_summary, load_enrollments, load_sample,
    schedule_metrics, standardize_columns, student_load, validate_enrollment_df,
    validate_schedule,
)
from utils.data_loader import read_csv, save_processed
from visualization import (
    plot_conflict_graph, plot_degree_distribution, plot_schedule_table,
    plot_slot_distribution, schedule_to_dataframe, student_schedule_dataframe,
)


def csv(text):
    return io.StringIO(text)


# ---------------------- data_loader ---------------------- #
def test_sample_sama_dengan_kasus_materi():
    d = load_sample()
    assert d.report.is_valid and not d.report.warnings
    g = build_conflict_graph(d.enrollments, courses=d.courses)
    assert g.num_vertices == 7 and g.num_edges == 13
    assert g.vertices == ["KAL", "FIS", "LOG", "KIM", "ING", "SD", "DP"]


def test_sample_menghasilkan_jadwal_slide_31():
    d = load_sample()
    g = build_conflict_graph(d.enrollments, courses=d.courses)
    assert build_schedule(greedy_coloring(g)) == {
        "Senin": ["KAL", "SD"], "Selasa": ["FIS", "KIM"],
        "Rabu": ["LOG", "ING"], "Kamis": ["DP"],
    }


def test_catalog_nama_matkul():
    assert load_sample().catalog["KAL"] == "Kalkulus"


def test_alias_kolom_dan_pemisah_titik_koma():
    d = load_enrollments(csv("Mahasiswa;Matkul\nAndi;A\nAndi;B\n"))
    assert d.enrollments == {"Andi": ["A", "B"]}
    assert d.catalog == {"A": "A", "B": "B"}  # tanpa kolom nama -> nama = kode


def test_kolom_wajib_hilang():
    with pytest.raises(DataFormatError):
        standardize_columns(pd.DataFrame({"foo": [1], "bar": [2]}))


def test_file_kosong():
    with pytest.raises(DataFormatError):
        read_csv(csv(""))


def test_spasi_dan_duplikat_dibersihkan():
    d = load_enrollments(csv("student,course\n Andi , A \nAndi,A\nAndi,B\n"))
    assert d.enrollments == {"Andi": ["A", "B"]}
    assert any("duplikat" in w for w in d.report.warnings)


def test_save_processed(tmp_path):
    p = save_processed(load_sample().clean, "x.csv", folder=tmp_path)
    assert p.exists() and pd.read_csv(p).shape[0] == 14


# ---------------------- validation ---------------------- #
def test_validasi_sel_kosong_menyebut_nomor_baris():
    d = load_enrollments(csv("student,course\nAndi,A\n,B\nBudi,\n"))
    assert not d.report.is_valid
    assert any("baris: 3" in e for e in d.report.errors)
    assert any("baris: 4" in e for e in d.report.errors)


def test_validasi_dataset_kosong_dan_satu_matkul():
    assert not validate_enrollment_df(pd.DataFrame(columns=["student", "course"])).is_valid
    assert not load_enrollments(csv("student,course\nA,X\nB,X\n")).report.is_valid


def test_peringatan_mahasiswa_satu_matkul():
    d = load_enrollments(csv("student,course\nA,X\nA,Y\nB,X\n"))
    assert d.report.is_valid and any("1 mata kuliah" in w for w in d.report.warnings)


def test_peringatan_nama_matkul_ganda():
    d = load_enrollments(csv("student,course,course_name\nA,X,Satu\nA,Y,Dua\nB,X,Lain\nB,Y,Dua\n"))
    assert any("lebih dari satu nama" in w for w in d.report.warnings)


def test_validate_schedule_valid_dan_bentrok():
    d = load_sample()
    g = build_conflict_graph(d.enrollments)
    ok = greedy_coloring(g)
    assert validate_schedule(g, ok.coloring, d.enrollments).is_valid
    bad = validate_schedule(g, {v: 1 for v in g.vertices}, d.enrollments)
    assert not bad.is_valid and any("Bentrok" in e for e in bad.errors)
    assert find_student_clashes(d.enrollments, {v: 1 for v in g.vertices})
    assert not validate_schedule(g, {"KAL": 1}).is_valid  # tidak lengkap


# ---------------------- metrics ---------------------- #
def test_ringkasan_graf_sample():
    s = graph_summary(build_conflict_graph(load_sample().enrollments))
    assert s["num_courses"] == 7 and s["num_conflicts"] == 13
    assert s["density"] == round(26 / 42, 4) and s["max_degree"] == 4 and s["min_degree"] == 3
    assert s["handshaking_ok"] is True


def test_kepadatan_kasus_tepi():
    from algorithms import Graph
    assert graph_density(Graph()) == 0 and graph_density(Graph(["A"])) == 0
    assert graph_density(Graph(edges=[("A", "B")])) == 1


def test_metrik_jadwal_sample():
    d = load_sample()
    g = build_conflict_graph(d.enrollments)
    m = schedule_metrics(g, greedy_coloring(g), d.enrollments)
    assert m["num_slots"] == 4 and m["is_valid"] and m["is_optimal"] is True
    assert m["num_edge_clashes"] == 0 and m["num_student_clashes"] == 0
    assert (m["max_slot_size"], m["min_slot_size"], m["balance_ratio"]) == (2, 1, 0.5)
    assert m["lower_bound"] == 3 and m["upper_bound"] == 5 and m["chromatic_exact"] == 4


def test_metrik_mendeteksi_jadwal_buruk():
    from algorithms import ColoringResult
    d = load_sample()
    g = build_conflict_graph(d.enrollments)
    bad = ColoringResult("custom", g.vertices, {v: 1 for v in g.vertices})
    m = schedule_metrics(g, bad, d.enrollments)
    assert not m["is_valid"] and m["num_edge_clashes"] == 13 and m["num_student_clashes"] == 5


def test_tabel_derajat_urut_menurun():
    t = degree_table(build_conflict_graph(load_sample().enrollments), load_sample().catalog)
    assert t["Derajat"].tolist() == sorted(t["Derajat"], reverse=True)
    assert t.loc[t["Kode"] == "KAL", "Mata Kuliah"].iloc[0] == "Kalkulus"


def test_beban_mahasiswa():
    d = load_sample()
    g = build_conflict_graph(d.enrollments)
    t = student_load(d.enrollments, greedy_coloring(g).coloring)
    assert t["Maks Matkul per Slot"].max() == 1  # tidak ada yang bentrok
    assert t.set_index("Mahasiswa").loc["Andi", "Jumlah Matkul"] == 3


def test_bandingkan_strategi():
    d = load_sample()
    t = compare_strategies(build_conflict_graph(d.enrollments), d.enrollments)
    assert set(t["Strategi"]) == {"welsh_powell", "input_order", "dsatur"}
    assert t["Valid"].all() and (t["Jumlah Slot"] == 4).all()


# ---------------------- visualisasi ---------------------- #
def _png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    return buf.getvalue()


@pytest.mark.parametrize("layout", ["spring", "circular", "shell"])
def test_gambar_graf_semua_layout(layout):
    d = load_sample()
    g = build_conflict_graph(d.enrollments)
    r = greedy_coloring(g)
    assert _png(plot_conflict_graph(g, r.coloring, layout=layout))[:4] == b"\x89PNG"


def test_gambar_graf_tanpa_warna_dan_kosong_dan_bentrok():
    from algorithms import Graph
    g = build_conflict_graph(load_sample().enrollments)
    _png(plot_conflict_graph(g))
    _png(plot_conflict_graph(Graph()))
    _png(plot_conflict_graph(g, {v: 1 for v in g.vertices}))  # sisi bentrok merah


def test_gambar_tabel_dan_distribusi():
    d = load_sample()
    g = build_conflict_graph(d.enrollments)
    r = greedy_coloring(g)
    sched = build_schedule(r)
    _png(plot_schedule_table(sched, d.catalog))
    _png(plot_schedule_table({}))
    _png(plot_slot_distribution(sched))
    _png(plot_degree_distribution(g, r.coloring))


def test_dataframe_jadwal():
    d = load_sample()
    g = build_conflict_graph(d.enrollments)
    r = greedy_coloring(g)
    df = schedule_to_dataframe(build_schedule(r), d.catalog)
    assert df["Hari"].tolist() == ["Senin", "Selasa", "Rabu", "Kamis"]
    assert df.loc[0, "Mata Kuliah"] == "KAL - Kalkulus, SD - Struktur Data"
    sdf = student_schedule_dataframe(d.enrollments, r.coloring, catalog=d.catalog)
    assert len(sdf) == 14 and sdf[sdf.Mahasiswa == "Andi"]["Slot"].is_monotonic_increasing
