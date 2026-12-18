# Penjelasan Algoritma: Penjadwalan dengan Greedy Graph Coloring

Dokumen ini menjelaskan implementasi pada `algorithms/graph_builder.py` dan
`algorithms/graph_coloring.py`. Acuan materi: *Pengantar Teori Graf* dan
*Aplikasi Teori Graf* (Matematika Diskrit, ITS).

---

## 1. Ide Utama

Masalah penjadwalan mata kuliah diubah menjadi masalah **pewarnaan graf**.

| Penjadwalan | Teori graf |
|---|---|
| Mata kuliah | Simpul (vertex) |
| Dua mata kuliah diambil oleh mahasiswa yang sama (konflik) | Sisi (edge) |
| Slot waktu (Senin, Selasa, ...) | Warna |
| Tidak boleh bentrok | Dua simpul bertetangga tidak boleh berwarna sama |
| Jadwal paling efisien | Jumlah warna sesedikit mungkin |

Jumlah warna minimum disebut **bilangan kromatik** χ(G).

---

## 2. Representasi Graf (`graph_builder.py`)

Graf didefinisikan sebagai **G = (V, E)**, dengan V himpunan simpul tidak kosong
dan E himpunan sisi.

Jenis graf yang dipakai: **graf sederhana tak-berarah** (tanpa gelang dan tanpa
sisi ganda).

- Sisi `(A, B)` sama dengan `(B, A)`.
- Sisi yang muncul dari banyak mahasiswa hanya dicatat **satu kali**.
- Gelang `(A, A)` ditolak (`ValueError`), karena mata kuliah tidak mungkin
  konflik dengan dirinya sendiri.

Struktur data: **daftar ketetanggaan** (dictionary simpul → tetangga), sama seperti
di materi Python. Urutan simpul mengikuti urutan penambahan sehingga hasil
**deterministik**.

### API `Graph`

| Method / properti | Fungsi |
|---|---|
| `add_vertex(v)`, `add_edge(u, v)` | Menambah simpul / sisi |
| `vertices`, `edges` | Daftar V dan E |
| `num_vertices`, `num_edges` | \|V\| dan \|E\| |
| `neighbors(v)`, `degree(v)`, `degrees()` | Ketetanggaan dan derajat d(v) |
| `has_edge(u, v)` | Cek ketetanggaan |
| `adjacency_list()` | Dictionary ketetanggaan |
| `handshaking_holds()` | Cek lemma jabat tangan: Σ d(v) = 2\|E\| |

---

## 3. Membentuk Graf Konflik

**Aturan:** untuk setiap mahasiswa, ambil semua pasangan mata kuliah yang ia
ambil. Jika seseorang mengambil A dan B, tambahkan sisi A — B.

```python
from algorithms import build_conflict_graph

enrollments = {
    "Andi":  ["KAL", "FIS", "LOG"],
    "Budi":  ["KAL", "KIM", "ING"],
    "Citra": ["FIS", "ING", "SD"],
    "Dewi":  ["LOG", "SD", "DP"],
    "Eka":   ["KIM", "DP"],
}
graph = build_conflict_graph(enrollments)   # Graph(|V|=7, |E|=13)
```

Seorang mahasiswa yang mengambil *k* mata kuliah menghasilkan **C(k, 2)** sisi
(sebuah klik / graf lengkap K<sub>k</sub>). Andi mengambil 3 mata kuliah, sehingga
terbentuk segitiga KAL–FIS–LOG.

Fungsi pendukung:

- `enrollments_from_records([(mahasiswa, matkul), ...])`: mengubah data CSV format
  panjang menjadi dictionary.
- `conflict_reasons(enrollments)`: mencari mahasiswa penyebab tiap konflik
  (dipakai dashboard untuk penjelasan).
- Parameter `courses=[...]` pada `build_conflict_graph` menjaga mata kuliah tanpa
  konflik tetap muncul sebagai **simpul terpencil**.

### Hasil pada data contoh

| Mata kuliah | Konflik dengan | Derajat |
|---|---|---|
| KAL | FIS, LOG, KIM, ING | 4 |
| FIS | KAL, LOG, ING, SD | 4 |
| LOG | KAL, FIS, SD, DP | 4 |
| KIM | KAL, ING, DP | 3 |
| ING | KAL, FIS, KIM, SD | 4 |
| SD | FIS, LOG, ING, DP | 4 |
| DP | LOG, KIM, SD | 3 |

Pemeriksaan lemma jabat tangan: 4+4+4+3+4+4+3 = **26 = 2 × 13** sisi ✓

---

## 4. Algoritma Greedy Graph Coloring (Welsh–Powell)

### Langkah

1. **Urutkan** simpul berdasarkan derajat terbesar (paling banyak konflik).
   Derajat sama dipertahankan sesuai urutan data.
2. Ambil simpul berikutnya, **kumpulkan slot yang sudah dipakai tetangganya**.
3. Mulai dari slot 1, naikkan sampai menemukan slot yang **tidak dipakai tetangga**.
4. **Tetapkan** slot itu. Keputusan tidak pernah diubah lagi.
5. Ulangi sampai semua simpul mendapat slot.

### Pseudocode

```text
GREEDY-COLORING(G)
  order  <- simpul G diurutkan menurun berdasarkan derajat
  color  <- dictionary kosong
  for each v in order do
      used <- { color[u] : u tetangga v dan u sudah berwarna }
      c <- 1
      while c in used do
          c <- c + 1
      color[v] <- c
  return color
```

### Mengapa disebut greedy?

Setiap simpul langsung diberi **slot terkecil yang mungkin** (pilihan terbaik
lokal) dan tidak ditinjau ulang. Algoritma tidak memikirkan akibatnya pada
simpul-simpul yang diproses kemudian.

### Penggunaan

```python
from algorithms import greedy_coloring, build_schedule

result = greedy_coloring(graph)          # default: welsh_powell
result.order        # urutan pewarnaan
result.coloring     # {'KAL': 1, 'FIS': 2, ...}
result.num_colors   # 4
result.steps        # langkah demi langkah (untuk tabel dashboard)
build_schedule(result)
# {'Senin': ['KAL', 'SD'], 'Selasa': ['FIS', 'KIM'],
#  'Rabu': ['LOG', 'ING'], 'Kamis': ['DP']}
```

---

## 5. Simulasi Langkah demi Langkah

Urutan pewarnaan: **KAL, FIS, LOG, ING, SD, KIM, DP**
(derajat 4, 4, 4, 4, 4, 3, 3; derajat sama mengikuti urutan data).

| # | Mata kuliah | Derajat | Slot tetangga yang sudah terpakai | Slot dipilih |
|---|---|---|---|---|
| 1 | KAL | 4 | – | **1** (Senin) |
| 2 | FIS | 4 | KAL=1 | **2** (Selasa) |
| 3 | LOG | 4 | FIS=2, KAL=1 | **3** (Rabu) |
| 4 | ING | 4 | FIS=2, KAL=1 | **3** (Rabu) |
| 5 | SD | 4 | ING=3, FIS=2, LOG=3 | **1** (Senin) |
| 6 | KIM | 3 | ING=3, KAL=1 | **2** (Selasa) |
| 7 | DP | 3 | KIM=2, LOG=3, SD=1 | **4** (Kamis) |

Hasil jadwal:

| Hari | Mata kuliah |
|---|---|
| Senin (slot 1) | Kalkulus, Struktur Data |
| Selasa (slot 2) | Fisika Dasar, Kimia Dasar |
| Rabu (slot 3) | Logika Informatika, Bahasa Inggris |
| Kamis (slot 4) | Dasar Pemrograman |

Jadwal ini sama dengan hasil pada materi (slide "Hasil Penjadwalan").

---

## 6. Strategi Urutan

| Strategi | Cara kerja | Catatan |
|---|---|---|
| `welsh_powell` (default) | Derajat terbesar lebih dulu | Algoritma utama sesuai materi |
| `input_order` | Urutan data apa adanya | Pembanding |
| `dsatur` | Pilih simpul yang tetangganya memakai warna berbeda paling banyak (saturasi), lalu derajat | Tetap greedy; sering lebih hemat slot |

```python
greedy_coloring(graph, strategy="dsatur")
greedy_coloring(graph, order=["SD", "KAL", ...])   # urutan kustom
```

---

## 7. Apakah Hasil Greedy Sudah Optimal?

Hasil greedy **selalu valid** (tidak ada jadwal bentrok), tetapi jumlah slot
**belum tentu minimum**. Fungsi pemeriksa yang tersedia:

| Fungsi | Kegunaan |
|---|---|
| `is_valid_coloring(graph, coloring)` | Memastikan tidak ada dua mata kuliah bertetangga dengan slot sama |
| `find_conflicts(graph, coloring)` | Daftar sisi yang bentrok |
| `clique_lower_bound(graph)` | Batas bawah χ(G): ukuran klik terbesar |
| `chromatic_number_exact(graph)` | χ(G) eksak dengan backtracking (graf ≤ 15 simpul) |
| `analyze_optimality(graph, result)` | Ringkasan batas bawah, batas atas, dan status optimal |

**Batas:** ukuran klik terbesar ≤ χ(G) ≤ Δ(G) + 1 (Δ = derajat maksimum).

Pada data contoh: klik terbesar = 3 (KAL–FIS–LOG), Δ + 1 = 5, dan χ(G) = **4**,
sehingga hasil greedy 4 slot **optimal**. Buktinya sama dengan materi: dengan 3
warna, DP tidak memiliki warna tersisa (kontradiksi).

### Contoh greedy tidak optimal

Graf bipartit "mahkota" (6 simpul) memiliki χ = 2, tetapi urutan
`a1, b1, a2, b2, a3, b3` membuat greedy memakai **3 warna**. DSATUR berhasil
memakai 2 warna. Ini sejalan dengan pelajaran pada materi: *greedy cepat dan
sederhana, tetapi tidak selalu optimal.* Menentukan χ(G) secara umum adalah
masalah **NP-hard**, itulah alasan batas `max_vertices` pada fungsi eksak.

---

## 8. Kompleksitas

| Bagian | Waktu |
|---|---|
| Membangun graf konflik | O(S · k²) (S mahasiswa, k mata kuliah per mahasiswa) |
| Pengurutan derajat | O(V log V) |
| Pewarnaan greedy | O(V + E) |
| DSATUR | O(V² + E) |
| χ(G) eksak (backtracking) | eksponensial; hanya untuk graf kecil |

---

## 9. Kontrak Antarmuka untuk Anggota 2 dan Anggota 3

```python
from algorithms import (
    build_conflict_graph, enrollments_from_records, conflict_reasons,
    greedy_coloring, build_schedule, analyze_optimality, is_valid_coloring,
)
```

| Kebutuhan | Fungsi | Bentuk output |
|---|---|---|
| Data CSV → input algoritma | `enrollments_from_records(records)` | `{mahasiswa: [matkul]}` |
| Graf konflik | `build_conflict_graph(enrollments, courses=None)` | `Graph` |
| Simpul & sisi untuk gambar graf | `graph.vertices`, `graph.edges` | `list[str]`, `list[tuple]` |
| Warna simpul pada gambar | `result.coloring` | `{matkul: slot}` (slot mulai 1) |
| Tabel jadwal | `build_schedule(result, slot_labels)` | `{label: [matkul]}` |
| Tabel proses langkah demi langkah | `result.steps` | `list[ColoringStep]` |
| Jumlah slot | `result.num_colors` | `int` |
| Derajat tiap matkul (metrik) | `graph.degrees()` | `{matkul: int}` |
| Alasan konflik | `conflict_reasons(enrollments)` | `{frozenset({A, B}): [mahasiswa]}` |
| Status optimal | `analyze_optimality(graph, result)` | `dict` |

Semua modul **pure Python** (tanpa dependensi eksternal). Pengujian memakai `pytest`,
jadi tambahkan `pytest` ke `requirements.txt` jika ingin tes dijalankan di CI.

---

## 10. Menjalankan Pengujian

```bash
python -m pytest tests -v
```

Cakupan pengujian (59 tes):

- Graf: derajat, sisi ganda, gelang, simpul terpencil, graf lengkap K<sub>n</sub>.
- Graf konflik: 7 simpul, 13 sisi, derajat, dan lemma jabat tangan sesuai materi.
- Pewarnaan: urutan, slot, dan jadwal sesuai materi; K<sub>n</sub> butuh n warna;
  C<sub>n</sub> butuh 2 (genap) atau 3 (ganjil) warna.
- Kasus tepi: graf kosong, satu simpul, tanpa sisi, urutan kustom tidak lengkap.
- Greedy tidak optimal (graf mahkota) dan perbandingan dengan DSATUR.
- Tidak ada mahasiswa yang bentrok pada jadwal akhir.
