"""
data_loader.py
==============
Membaca dataset CSV pengambilan mata kuliah dan mengubahnya menjadi input
untuk algoritma Anggota 1 (`enrollments_from_records` / `build_conflict_graph`).

Format dataset (long format):

    student,course,course_name      <- course_name opsional
    Andi,KAL,Kalkulus

Nama kolom bersifat toleran (mis. `mahasiswa`, `matkul`, `nama_matkul`) dan
pemisah (koma / titik koma) dideteksi otomatis.

Alur umum:
    loaded = load_enrollments("data/raw/sample_courses.csv")
    loaded.report            # hasil validasi
    graph = build_conflict_graph(loaded.enrollments, courses=loaded.courses)
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple, Union

import pandas as pd

from algorithms import enrollments_from_records

from .validation import REQUIRED_COLUMNS, ValidationReport, validate_enrollment_df

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
SAMPLE_PATH = RAW_DIR / "sample_courses.csv"

# nama kolom baku -> variasi nama yang diterima (huruf kecil, spasi -> "_")
COLUMN_ALIASES: Dict[str, Tuple[str, ...]] = {
    "student": ("student", "mahasiswa", "nama", "nama_mahasiswa", "name", "nrp"),
    "course": ("course", "matkul", "mata_kuliah", "kode", "kode_matkul", "kode_mk", "course_code"),
    "course_name": ("course_name", "nama_matkul", "nama_mata_kuliah", "nama_mk", "course_title"),
}


class DataFormatError(ValueError):
    """File tidak bisa dibaca atau kolom wajib tidak ada."""


@dataclass
class LoadedData:
    """Paket hasil pemuatan data, siap dipakai halaman dashboard."""

    raw: pd.DataFrame                     # sesudah kolom dibakukan, sebelum dibersihkan
    clean: pd.DataFrame                   # sesudah dibersihkan (tanpa kosong/duplikat)
    enrollments: Dict[str, List[str]]     # {mahasiswa: [matkul]} -> build_conflict_graph
    courses: List[str]                    # daftar matkul (urutan kemunculan) -> param courses=
    catalog: Dict[str, str]               # {kode: nama matkul}
    report: ValidationReport = field(default_factory=ValidationReport)


# ---------------------------------------------------------------------- #
# Membaca & membakukan
# ---------------------------------------------------------------------- #
def read_csv(source) -> pd.DataFrame:
    """Baca CSV dari path atau file-like (mis. st.file_uploader). Semua kolom string."""
    try:
        if hasattr(source, "seek"):
            source.seek(0)
        return pd.read_csv(
            source, dtype=str, keep_default_na=False, sep=None,
            engine="python", encoding="utf-8-sig",
        )
    except pd.errors.EmptyDataError as exc:
        raise DataFormatError("File CSV kosong.") from exc
    except (UnicodeDecodeError, pd.errors.ParserError, csv.Error) as exc:
        raise DataFormatError(f"File CSV tidak dapat dibaca: {exc}") from exc


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Samakan nama kolom ke `student`, `course`, (`course_name`).

    Raises DataFormatError jika kolom wajib tidak ditemukan.
    """
    norm = {c: str(c).strip().lower().replace(" ", "_") for c in df.columns}
    rename: Dict[str, str] = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        for original, n in norm.items():
            if n in aliases and original not in rename and canonical not in rename.values():
                rename[original] = canonical
                break
    out = df.rename(columns=rename)
    missing = [c for c in REQUIRED_COLUMNS if c not in out.columns]
    if missing:
        raise DataFormatError(
            f"Kolom wajib tidak ditemukan: {', '.join(missing)}. "
            f"Kolom yang terbaca: {', '.join(map(str, df.columns))}. "
            "Format yang diharapkan: student,course[,course_name]."
        )
    keep = [c for c in ("student", "course", "course_name") if c in out.columns]
    return out[keep].reset_index(drop=True)


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Strip spasi, buang baris kosong dan duplikat (mahasiswa, matkul)."""
    out = df.copy()
    for c in out.columns:
        out[c] = out[c].astype(str).str.strip()
    out = out[(out["student"] != "") & (out["course"] != "")]
    return out.drop_duplicates(subset=["student", "course"]).reset_index(drop=True)


# ---------------------------------------------------------------------- #
# Konversi ke format algoritma
# ---------------------------------------------------------------------- #
def to_records(df: pd.DataFrame) -> List[Tuple[str, str]]:
    """DataFrame -> [(mahasiswa, matkul), ...] (input `enrollments_from_records`)."""
    return list(zip(df["student"], df["course"]))


def to_enrollments(df: pd.DataFrame) -> Dict[str, List[str]]:
    """DataFrame -> {mahasiswa: [matkul]} (input `build_conflict_graph`)."""
    return enrollments_from_records(to_records(df))


def course_catalog(df: pd.DataFrame) -> Dict[str, str]:
    """{kode: nama}. Jika kolom nama tidak ada/kosong, nama = kode."""
    catalog = {c: c for c in dict.fromkeys(df["course"])}
    if "course_name" in df.columns:
        for code, name in zip(df["course"], df["course_name"]):
            if name and catalog.get(code) == code:
                catalog[code] = name
    return catalog


# ---------------------------------------------------------------------- #
# Fungsi utama
# ---------------------------------------------------------------------- #
def load_enrollments(source: Union[str, Path, object]) -> LoadedData:
    """Baca -> bakukan kolom -> validasi -> bersihkan -> konversi.

    Validasi dijalankan pada data sebelum dibersihkan agar baris bermasalah
    terlapor. Validasi tidak melempar exception; periksa `loaded.report.is_valid`.
    Hanya masalah format file yang memunculkan DataFormatError.
    """
    return from_dataframe(standardize_columns(read_csv(source)))


def from_dataframe(df: pd.DataFrame) -> LoadedData:
    """Sama seperti load_enrollments, tetapi dari DataFrame (mis. hasil st.data_editor).
    Kolom harus sudah baku (`student`, `course`, opsional `course_name`)."""
    report = validate_enrollment_df(df)
    if not all(c in df.columns for c in REQUIRED_COLUMNS):
        return LoadedData(df, df, {}, [], {}, report)
    clean = clean_dataframe(df)
    enrollments = to_enrollments(clean)
    courses = list(dict.fromkeys(clean["course"]))
    catalog = course_catalog(clean)
    return LoadedData(df, clean, enrollments, courses, catalog, report)


def load_sample() -> LoadedData:
    """Muat dataset contoh `data/raw/sample_courses.csv`."""
    return load_enrollments(SAMPLE_PATH)


def save_processed(df: pd.DataFrame, filename: str, folder: Path = PROCESSED_DIR) -> Path:
    """Simpan DataFrame ke `data/processed/<filename>` (CSV, UTF-8)."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / filename
    df.to_csv(path, index=False, encoding="utf-8")
    return path
