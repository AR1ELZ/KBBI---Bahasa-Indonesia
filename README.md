# KBBI - Kumpulan Kata Bahasa Indonesia

![Jumlah Kata](https://img.shields.io/badge/Jumlah%20Kata-150.000-blue)
![Format](https://img.shields.io/badge/Format-Luau%20%7C%20JSON%20%7C%20TXT-orange)
![Lisensi](https://img.shields.io/badge/Lisensi-MIT-green)

Dataset **150.000 kata bahasa Indonesia** yang tersedia dalam 3 format (**Luau**, **JSON**, **TXT**) siap pakai untuk game **Roblox** — cocok untuk game tebak kata (seperti Wordle Indonesia), generator kata, filter kata, crossword, dan lain-lain. Setiap entri berupa satu kata utuh (**tanpa spasi**).

## Isi Repository

| File | Keterangan |
| --- | --- |
| `KBBI.luau` | ModuleScript berisi 150.000 kata + fungsi pembantu (ambil kata acak, cek kata, dll.) |
| `KBBI.json` | Versi JSON: metadata + array `"kata"` berisi 150.000 kata yang sama |
| `KBBI.txt` | Versi TXT: satu kata per baris (150.000 baris), mudah dibaca bahasa apa pun |
| `README.md` | Dokumentasi repository ini |

## Cara Pakai di Roblox Studio

1. Buat **ModuleScript** (disarankan di `ReplicatedStorage`) dan beri nama `KBBI`.
2. Salin seluruh isi file [KBBI.luau](KBBI.luau) ke ModuleScript tersebut.
3. Panggil dari Script / LocalScript:

```lua
local KBBI = require(game.ReplicatedStorage.KBBI)

print(KBBI.JumlahKata)              --> 150000
print(KBBI.Acak())                  --> contoh: "abang"
print(KBBI.AcakBanyak(5))           --> 5 kata acak tanpa duplikat
print(KBBI.Ada("kucing"))           --> true
print(KBBI.Ambil(1))                --> kata pada indeks pertama
```

> **Tips:** panggil `math.randomseed(os.time())` satu kali saat game mulai agar hasil acak berbeda di setiap sesi.

## Daftar Fungsi

| Anggota | Keterangan |
| --- | --- |
| `KBBI.Kata` | Tabel berisi seluruh 150.000 kata |
| `KBBI.JumlahKata` | Jumlah total kata (150000) |
| `KBBI.Ambil(indeks)` | Ambil kata pada indeks tertentu |
| `KBBI.Acak()` | Ambil satu kata acak |
| `KBBI.AcakBanyak(n)` | Ambil n kata acak tanpa duplikat |
| `KBBI.Ada(kata)` | `true` jika kata ada di kamus (tidak peka huruf besar/kecil) |

## Format JSON & TXT

Ketiga file berisi **kumpulan kata yang identik** (150.000 kata, tanpa duplikat, tanpa spasi, terurut alfabetis) — pilih format yang paling pas untuk kebutuhanmu.

### KBBI.json

Objek JSON berisi metadata + array `"kata"`:

```json
{
  "nama": "KBBI - Dataset Kata Bahasa Indonesia",
  "jumlah_kata": 150000,
  "seed": 2026,
  "urutan": "alfabetis",
  "tanpa_spasi": true,
  "kata": ["aba", "abad", "..."]
}
```

Contoh memakai JSON di Luau (Roblox) lewat `HttpService`:

```lua
local HttpService = game:GetService("HttpService")
local jsonString = HttpService:GetAsync("https://raw.githubusercontent.com/AR1ELZ/KBBI---Bahasa-Indonesia/main/KBBI.json")
local data = HttpService:JSONDecode(jsonString)

print(data.jumlah_kata)   --> 150000
print(data.kata[1])       --> "aba"
print(table.find(data.kata, "kucing") ~= nil)  --> true
```

> Aktifkan **Allow HTTP Requests** di Game Settings agar `GetAsync` bisa dipakai. File JSON juga bisa dibaca di Python, JavaScript, dan bahasa lain tanpa konversi apa pun.

### KBBI.txt

Satu kata per baris (150.000 baris, terurut alfabetis) — format paling universal:

```
aba
abad
abadi
...
```

Contoh memakai TXT di Luau (Roblox):

```lua
local HttpService = game:GetService("HttpService")
local isi = HttpService:GetAsync("https://raw.githubusercontent.com/AR1ELZ/KBBI---Bahasa-Indonesia/main/KBBI.txt")
local daftar = string.split(isi, "\n")

print(#daftar)      --> 150000
print(daftar[1])    --> "aba"
```

## Spesifikasi Data

- Jumlah kata: **150.000**
- Bentuk: kata bahasa Indonesia, huruf kecil, hanya huruf `a-z` (tanpa angka/simbol)
- **Tanpa spasi** — setiap entri satu kata utuh
- Tanpa duplikat, terurut alfabetis
- Komposisi:
  - **10.000 kata** versi awal — sampel acak deterministik (seed `2026`) dari 29.596 kata dasar Sastrawi
  - **19.596 kata** — sisa kata dasar Sastrawi yang belum termasuk versi awal
  - **20.404 kata** — pelengkap entri tunggal KBBI v6.1.0 (404 kata versi 2.0 + 20.000 kata versi 3.0, dipilih deterministik, seed `2026`)
  - **50.000 kata** — tambahan entri tunggal KBBI v6.1.0 versi 4.0 (dipilih deterministik, seed `2026`)
  - **20.000 kata** — tambahan versi 5.0: entri tunggal KBBI v6.1.0 + token kata tunggal dari entri frasa & entri bertanda hubung KBBI v6.1.0 (dipilih deterministik, seed `2026`)
  - **30.000 kata** — tambahan versi 6.0 (dipilih deterministik, seed `2026`), berlapis kualitas:
    - **5.464 kata** — sisa entri/token KBBI v6.1.0 yang belum terpakai
    - **1.902 kata** — bentukan morfologis murni (mem-, ber-, ter-, ke-an, pe-an, -an, -kan, -i, dst.) dari kamus ejaan **hunspell id_ID v2** tanpa klitik, tervalidasi mesin hunspell
    - **11.068 kata** — kata dengan bukti pemakaian nyata di korpus **OpenSubtitles** yang lolos validasi mesin hunspell
    - **4.569 kata** — bentukan dengan maksimal satu klitik (`ku`/`mu`/`nya`), tanpa partikel, tervalidasi mesin hunspell
    - **4.240 kata** — bentukan berpartikel tunggal (`-lah`/`-kah`), tervalidasi mesin hunspell
    - **2.757 kata** — sisa bentukan valid lainnya dari mesin hunspell (dipilih deterministik, seed `2026`), dipakai sampai jumlah 30.000 terpenuhi

## Sumber Data

- [`data/kata-dasar.txt`](https://github.com/sastrawi/sastrawi/blob/master/data/kata-dasar.txt) milik proyek **[Sastrawi](https://github.com/sastrawi/sastrawi)** — library stemming bahasa Indonesia berlisensi MIT (29.596 kata dasar unik setelah pembersihan).
- [**kbbi-v6-wordlist**](https://github.com/aryakdaniswara/kbbi-v6-wordlist) — daftar entri KBBI v6.1.0, dipakai sebagai sumber entri & token kata pelengkap.
- [**hunspell id_ID v2**](https://github.com/LibreOffice/dictionaries/tree/master/id) — kamus ejaan bahasa Indonesia (lisensi LGPL/GPL), dipakai sebagai mesin ekspansi morfologis sekaligus validator ejaan (via [spylls](https://pypi.org/project/spylls/), implementasi hunspell murni Python).
- [**FrequencyWords (OpenSubtitles)**](https://github.com/hermitdave/FrequencyWords) — korpus frekuensi kata bahasa Indonesia dari subtitle terbuka, dipakai sebagai bukti pemakaian nyata sebuah kata.

> **Catatan:** dataset ini adalah kumpulan kata bahasa Indonesia, **bukan** salinan resmi KBBI terbitan Badan Pengembangan dan Pembinaan Bahasa (Kemdikbud). Untuk arti dan definisi resmi sebuah kata, silakan cek [kbbi.kemdikbud.go.id](https://kbbi.kemdikbud.go.id).

## Riwayat Versi

| Versi | Jumlah Kata | Perubahan |
| --- | --- | --- |
| 1.0 | 10.000 | Sampel kata dasar Sastrawi (seed 2026) |
| 2.0 | 30.000 | +19.596 sisa kata dasar Sastrawi, +404 pelengkap KBBI v6.1.0, semua kata tanpa spasi |
| 3.0 | 50.000 | +20.000 kata tambahan dari entri KBBI v6.1.0 (semua tanpa spasi) |
| 4.0 | 100.000 | +50.000 kata tambahan dari entri KBBI v6.1.0 (semua tanpa spasi) |
| 5.0 | 120.000 | +20.000 kata tambahan (entri tunggal + token frasa KBBI v6.1.0, semua tanpa spasi) |
| 6.0 | 150.000 | +30.000 kata tambahan (sisa entri KBBI v6.1.0 + bentukan morfologis tervalidasi hunspell id_ID + kata ber-bukti korpus OpenSubtitles, semua tanpa spasi) |

## Lisensi

Kode dan dataset di repository ini dilisensikan **MIT**. Lapisan versi 6.0 memanfaatkan kamus ejaan hunspell id_ID (LGPL/GPL) dan korpus OpenSubtitles — penggunaan berupa daftar kata hasil ekspansi/validasi.
