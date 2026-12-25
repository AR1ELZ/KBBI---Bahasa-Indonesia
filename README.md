# KBBI - Kumpulan Kata Bahasa Indonesia

![Jumlah Kata](https://img.shields.io/badge/Jumlah%20Kata-10.000-blue)
![Format](https://img.shields.io/badge/Format-Luau%20%7C%20Roblox-orange)
![Lisensi](https://img.shields.io/badge/Lisensi-MIT-green)

Dataset **10.000 kata bahasa Indonesia** yang dikemas sebagai **ModuleScript Luau** siap pakai untuk game **Roblox** — cocok untuk game tebak kata (seperti Wordle Indonesia), generator kata, filter kata, crossword, dan lain-lain.

## Isi Repository

| File | Keterangan |
| --- | --- |
| `KBBI.luau` | ModuleScript berisi 10.000 kata + fungsi pembantu (ambil kata acak, cek kata, dll.) |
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
