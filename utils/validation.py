"""
validation.py
=============
Validasi data pengambilan mata kuliah dan validasi hasil jadwal.

Format dataset (long format), satu baris = satu mahasiswa mengambil satu mata kuliah:

    student,course,course_name
    Andi,KAL,Kalkulus

Kolom `student` dan `course` wajib; `course_name` opsional.
Validasi TIDAK melempar exception: semua masalah dikumpulkan di ValidationReport
supaya dashboard bisa menampilkannya sekaligus (error = merah, warning = kuning).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Mapping, Optional

import pandas as pd

from algorithms import Graph, find_conflicts

REQUIRED_COLUMNS = ("student", "course")


@dataclass
class ValidationReport:
    """Hasil validasi: error (harus diperbaiki), warning (boleh lanjut), info."""

    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    info: Dict[str, object] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return not self.errors

    def summary(self) -> str:
        if self.errors:
            return f"Tidak valid: {len(self.errors)} error, {len(self.warnings)} peringatan."
        if self.warnings:
            return f"Valid dengan {len(self.warnings)} peringatan."
        return "Data valid."


# ---------------------------------------------------------------------- #
# Validasi dataset
# ---------------------------------------------------------------------- #
def validate_enrollment_df(df: pd.DataFrame) -> ValidationReport:
    """Validasi DataFrame pengambilan mata kuliah (kolom sudah dibakukan).

    Dicek: kolom wajib, sel kosong, baris duplikat, mahasiswa dengan satu mata
    kuliah, jumlah mata kuliah/mahasiswa, serta nama mata kuliah yang tidak konsisten.
    """
    rep = ValidationReport()

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        rep.errors.append(f"Kolom wajib tidak ditemukan: {', '.join(missing)}.")
        return rep
    if df.empty:
        rep.errors.append("Dataset kosong (tidak ada baris data).")
        return rep

    student = df["student"].astype(str).str.strip()
    course = df["course"].astype(str).str.strip()

    # Nomor baris mengikuti nomor baris di file CSV (header = baris 1)
    empty_student = [i + 2 for i in df.index[student == ""]]
    empty_course = [i + 2 for i in df.index[course == ""]]
    if empty_student:
        rep.errors.append(f"Nama mahasiswa kosong pada baris: {_fmt_rows(empty_student)}.")
    if empty_course:
        rep.errors.append(f"Kode mata kuliah kosong pada baris: {_fmt_rows(empty_course)}.")

    ok = (student != "") & (course != "")
    pairs = pd.DataFrame({"student": student[ok], "course": course[ok]})

    dup = pairs.duplicated(keep="first")
    if dup.any():
        rep.warnings.append(
            f"{int(dup.sum())} baris duplikat (mahasiswa & mata kuliah sama); "
            "akan diabaikan saat membentuk graf."
        )
    pairs = pairs.drop_duplicates()

    n_students = pairs["student"].nunique()
    n_courses = pairs["course"].nunique()
    rep.info.update(num_rows=len(df), num_students=n_students, num_courses=n_courses)

    if n_courses < 2 and not empty_course:
        rep.errors.append("Minimal harus ada 2 mata kuliah berbeda agar graf konflik bermakna.")

    per_student = pairs.groupby("student")["course"].nunique()
    singles = per_student[per_student == 1].index.tolist()
    if singles:
        rep.warnings.append(
            f"{len(singles)} mahasiswa hanya mengambil 1 mata kuliah (tidak membentuk konflik): "
            f"{_fmt_names(singles)}."
        )
    if n_students and per_student.max() < 2 and n_courses >= 2:
        rep.warnings.append("Tidak ada mahasiswa yang mengambil lebih dari 1 mata kuliah; graf tanpa sisi.")

    if "course_name" in df.columns:
        names = df.loc[ok, ["course", "course_name"]].copy()
        names["course"] = names["course"].astype(str).str.strip()
        names["course_name"] = names["course_name"].astype(str).str.strip()
        names = names[names["course_name"] != ""].drop_duplicates()
        multi = names.groupby("course")["course_name"].nunique()
        bad = multi[multi > 1].index.tolist()
        if bad:
            rep.warnings.append(
                f"Kode mata kuliah dengan lebih dari satu nama: {_fmt_names(bad)} (nama pertama dipakai)."
            )
    return rep


# ---------------------------------------------------------------------- #
# Validasi jadwal
# ---------------------------------------------------------------------- #
def find_student_clashes(
    enrollments: Mapping[str, Iterable[str]],
    coloring: Mapping[str, int],
) -> Dict[str, Dict[int, List[str]]]:
    """Mahasiswa yang punya >= 2 mata kuliah pada slot yang sama.

    Returns {mahasiswa: {slot: [mata kuliah yang bentrok]}}; kosong jika jadwal aman.
    """
    clashes: Dict[str, Dict[int, List[str]]] = {}
    for student, taken in enrollments.items():
        by_slot: Dict[int, List[str]] = {}
        for c in dict.fromkeys(taken):
            if c in coloring:
                by_slot.setdefault(coloring[c], []).append(c)
        bad = {s: cs for s, cs in by_slot.items() if len(cs) > 1}
        if bad:
            clashes[student] = bad
    return clashes


def validate_schedule(
    graph: Graph,
    coloring: Mapping[str, int],
    enrollments: Optional[Mapping[str, Iterable[str]]] = None,
    slot_labels: Optional[List[str]] = None,
) -> ValidationReport:
    """Validasi hasil penjadwalan dari sisi graf dan (opsional) sisi mahasiswa."""
    rep = ValidationReport()

    missing = [v for v in graph.vertices if v not in coloring]
    if missing:
        rep.errors.append(f"Mata kuliah belum mendapat slot: {_fmt_names(missing)}.")
    extra = [v for v in coloring if not graph.has_vertex(v)]
    if extra:
        rep.errors.append(f"Slot diberikan ke mata kuliah yang tidak ada di graf: {_fmt_names(extra)}.")
    invalid = [v for v, s in coloring.items() if s < 1]
    if invalid:
        rep.errors.append(f"Nomor slot harus >= 1: {_fmt_names(invalid)}.")

    for u, v in find_conflicts(graph, dict(coloring)):
        if u not in coloring or v not in coloring:
            continue  # simpul belum berwarna sudah dilaporkan di atas
        rep.errors.append(f"Bentrok: {u} dan {v} berada pada slot {coloring[u]} yang sama.")

    if enrollments is not None:
        for student, bad in find_student_clashes(enrollments, coloring).items():
            for slot, courses in bad.items():
                rep.errors.append(f"{student} bentrok pada slot {slot}: {', '.join(courses)}.")

    if slot_labels is not None and coloring:
        used = max(coloring.values())
        if used > len(slot_labels):
            rep.warnings.append(
                f"Slot terpakai ({used}) melebihi label tersedia ({len(slot_labels)}); "
                "label cadangan 'Slot n' dipakai."
            )
    rep.info.update(num_slots=max(coloring.values(), default=0))
    return rep


# ---------------------------------------------------------------------- #
def _fmt_rows(rows: List[int], limit: int = 8) -> str:
    shown = ", ".join(map(str, rows[:limit]))
    return shown + (f", ... (+{len(rows) - limit})" if len(rows) > limit else "")


def _fmt_names(names: List[str], limit: int = 6) -> str:
    shown = ", ".join(map(str, names[:limit]))
    return shown + (f", ... (+{len(names) - limit})" if len(names) > limit else "")
