# KBBI - Kumpulan Kata Bahasa Indonesia

![Jumlah Kata](https://img.shields.io/badge/Jumlah%20Kata-10.000-blue)
![Format](https://img.shields.io/badge/Format-Luau%20%7C%20JSON%20%7C%20TXT-orange)
![Lisensi](https://img.shields.io/badge/Lisensi-MIT-green)

Dataset **10.000 kata bahasa Indonesia** yang tersedia dalam 3 format (**Luau**, **JSON**, **TXT**) siap pakai untuk game **Roblox** — cocok untuk game tebak kata (seperti Wordle Indonesia), generator kata, filter kata, crossword, dan lain-lain.

## Isi Repository

| File | Keterangan |
| --- | --- |
| `KBBI.luau` | ModuleScript berisi 10.000 kata + fungsi pembantu (ambil kata acak, cek kata, dll.) |
| `KBBI.json` | Versi JSON: metadata + array `"kata"` berisi 10.000 kata yang sama |
| `KBBI.txt` | Versi TXT: satu kata per baris (10.000 baris), mudah dibaca bahasa apa pun |
| `README.md` | Dokumentasi repository ini |

## Cara Pakai di Roblox Studio

1. Buat **ModuleScript** (disarankan di `ReplicatedStorage`) dan beri nama `KBBI`.
2. Salin seluruh isi file [KBBI.luau](KBBI.luau) ke ModuleScript tersebut.
3. Panggil dari Script / LocalScript:

```lua
local KBBI = require(game.ReplicatedStorage.KBBI)

print(KBBI.JumlahKata)              --> 10000
print(KBBI.Acak())                  --> contoh: "abang"
print(KBBI.AcakBanyak(5))           --> 5 kata acak tanpa duplikat
print(KBBI.Ada("kucing"))           --> true
print(KBBI.Ambil(1))                --> kata pada indeks pertama
```

> **Tips:** panggil `math.randomseed(os.time())` satu kali saat game mulai agar hasil acak berbeda di setiap sesi.

## Daftar Fungsi

| Anggota | Keterangan |
| --- | --- |
| `KBBI.Kata` | Tabel berisi seluruh 10.000 kata |
| `KBBI.JumlahKata` | Jumlah total kata (10000) |
| `KBBI.Ambil(indeks)` | Ambil kata pada indeks tertentu |
| `KBBI.Acak()` | Ambil satu kata acak |
| `KBBI.AcakBanyak(n)` | Ambil n kata acak tanpa duplikat |
| `KBBI.Ada(kata)` | `true` jika kata ada di kamus (tidak peka huruf besar/kecil) |

## Format JSON & TXT

Ketiga file berisi **kumpulan kata yang identik** (10.000 kata dasar, tanpa duplikat, terurut alfabetis) — pilih format yang paling pas untuk kebutuhanmu.

### KBBI.json

Objek JSON berisi metadata + array `"kata"`:

```json
{
  "nama": "KBBI - Dataset Kata Bahasa Indonesia",
  "jumlah_kata": 10000,
  "seed": 2026,
  "urutan": "alfabetis",
  "kata": ["abadiah", "abaimana", "..."]
}
```

Contoh memakai JSON di Luau (Roblox) lewat `HttpService`:

```lua
local HttpService = game:GetService("HttpService")
local jsonString = HttpService:GetAsync("https://raw.githubusercontent.com/AR1ELZ/KBBI---Bahasa-Indonesia/main/KBBI.json")
local data = HttpService:JSONDecode(jsonString)

print(data.jumlah_kata)   --> 10000
print(data.kata[1])       --> "abadiah"
print(table.find(data.kata, "kucing") ~= nil)  --> true
```

> Aktifkan **Allow HTTP Requests** di Game Settings agar `GetAsync` bisa dipakai. File JSON juga bisa dibaca di Python, JavaScript, dan bahasa lain tanpa konversi apa pun.

### KBBI.txt

Satu kata per baris (10.000 baris, terurut alfabetis) — format paling universal:

```
abadiah
abaimana
abaka
...
```

Contoh memakai TXT di Luau (Roblox):

```lua
local HttpService = game:GetService("HttpService")
local isi = HttpService:GetAsync("https://raw.githubusercontent.com/AR1ELZ/KBBI---Bahasa-Indonesia/main/KBBI.txt")
local daftar = string.split(isi, "\n")

print(#daftar)      --> 10000
print(daftar[1])    --> "abadiah"
```

## Spesifikasi Data

- Jumlah kata: **10.000**
- Bentuk: **kata dasar**, huruf kecil, hanya huruf `a-z` (tanpa angka/simbol)
- Tanpa duplikat, terurut alfabetis
- Dipilih dengan **sampel acak deterministik** (seed `2026`) dari 29.596 kata dasar, sehingga dataset dapat direproduksi ulang dengan hasil yang sama

## Sumber Data

Daftar kata bersumber dari file [`data/kata-dasar.txt`](https://github.com/sastrawi/sastrawi/blob/master/data/kata-dasar.txt) milik proyek **[Sastrawi](https://github.com/sastrawi/sastrawi)** — library stemming bahasa Indonesia berlisensi MIT.

> **Catatan:** dataset ini adalah kumpulan kata dasar bahasa Indonesia, **bukan** salinan resmi KBBI terbitan Badan Pengembangan dan Pembinaan Bahasa (Kemdikbud). Untuk arti dan definisi resmi sebuah kata, silakan cek [kbbi.kemdikbud.go.id](https://kbbi.kemdikbud.go.id).

## Lisensi

Kode dan dataset di repository ini dilisensikan **MIT**.
