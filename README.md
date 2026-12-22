# Penjadwalan Mata Kuliah dengan Graph Coloring

Proyek akhir Matematika Diskrit: dashboard Streamlit untuk menyusun jadwal mata kuliah tanpa bentrok.

## Fitur

- Input data lewat CSV, data contoh, atau edit tabel
- Visualisasi graf konflik, derajat, dan penyebab konflik
- Jadwal dengan 3 strategi greedy, lengkap dengan langkah prosesnya
- Analisis optimalitas, perbandingan strategi, dan unduh CSV

## Menjalankan

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Cara pakai

1. **Input Data**: klik "Pakai data contoh" atau unggah CSV `student,course,course_name`.
2. **Graph Visualization**: periksa konflik antar mata kuliah.
3. **Generate Schedule**: pilih strategi dan label slot, lalu buat jadwal.
4. **Results Analysis**: lihat metrik dan jadwal per mahasiswa.

## Algoritma: Greedy Graph Coloring

Penjadwalan mata kuliah dimodelkan sebagai **pewarnaan graf**:

| Penjadwalan | Teori graf |
|---|---|
| Mata kuliah | Simpul (vertex) |
| Dua mata kuliah diambil mahasiswa yang sama | Sisi (edge) = konflik |
| Slot waktu (hari/sesi) | Warna |
| Tidak boleh bentrok | Dua simpul bertetangga tidak boleh berwarna sama |
| Jadwal paling efisien | Jumlah warna sesedikit mungkin |

### Cara kerja (Welsh–Powell)

1. Bangun **graf konflik**: untuk setiap mahasiswa, semua pasangan mata kuliah yang ia ambil dihubungkan dengan sisi.
2. **Urutkan** simpul berdasarkan derajat terbesar (paling banyak konflik).
3. Untuk tiap simpul, lihat slot yang sudah dipakai tetangganya, lalu beri **slot terkecil yang masih bebas**.
4. Keputusan tidak diubah lagi (ciri algoritma **greedy**).

Hasil greedy selalu **valid** (tidak ada jadwal bentrok), tetapi jumlah slot **belum tentu minimum**. Dashboard menampilkan batas bawah, batas atas, dan status optimal jika graf cukup kecil.

Strategi urutan yang tersedia: `welsh_powell` (utama), `input_order`, dan `dsatur`.

### Contoh hasil (data pada materi kuliah)

5 mahasiswa, 7 mata kuliah, 13 konflik:

| Hari | Mata kuliah |
|---|---|
| Senin (slot 1) | Kalkulus, Struktur Data |
| Selasa (slot 2) | Fisika Dasar, Kimia Dasar |
| Rabu (slot 3) | Logika Informatika, Bahasa Inggris |
| Kamis (slot 4) | Dasar Pemrograman |

Total **4 slot**, dan terbukti **optimal** (tidak mungkin 3 slot).

### Cara memakai fungsi algoritma

```python
from algorithms import (
    build_conflict_graph, greedy_coloring, build_schedule, analyze_optimality
)

enrollments = {
    "Andi": ["KAL", "FIS", "LOG"],
    "Budi": ["KAL", "KIM", "ING"],
    "Citra": ["FIS", "ING", "SD"],
    "Dewi": ["LOG", "SD", "DP"],
    "Eka": ["KIM", "DP"],
}

graph = build_conflict_graph(enrollments)    # Graph(|V|=7, |E|=13)
result = greedy_coloring(graph)              # default: welsh_powell
print(build_schedule(result))                # {'Senin': ['KAL', 'SD'], ...}
print(analyze_optimality(graph, result)["message"])
```

Penjelasan lengkap, pseudocode, dan simulasi langkah demi langkah ada di
[`docs/algorithm_explanation.md`](docs/algorithm_explanation.md).

### Menjalankan pengujian

```bash
pip install pytest
python -m pytest tests -v
```

Semua tes harus lulus (59 di antaranya tes algoritma).

## Deployment (Streamlit Community Cloud)

1. Push proyek ke GitHub.
2. Buka share.streamlit.io, masuk dengan GitHub, lalu buat app baru.
3. Pilih repo dan branch, isi main file `app.py`, lalu Deploy.
