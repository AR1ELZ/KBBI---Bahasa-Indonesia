#!/usr/bin/env python3
"""Pembangkit dataset KBBI 50.000 kata (deterministik, seed 2026).

Dijalankan otomatis oleh workflow .github/workflows/import-dataset.yml.
Prasyarat di direktori kerja repo:
  - KBBI.luau               : versi 10.000 atau 30.000 kata (sudah ada di repo)
  - kata-dasar.txt          : sumber Sastrawi (diunduh oleh workflow)
  - all_entries_v6.1.0.txt  : sumber KBBI v6 wordlist (diunduh oleh workflow)

Output (ditimpa): KBBI.luau, KBBI.json, KBBI.txt, README.md — set kata
identik di ketiga format, terurut alfabetis, semua entri tanpa spasi.

Komposisi 50.000 kata:
  - 10.000 kata versi awal (sampel kata dasar Sastrawi, seed 2026)
  - 19.596 kata sisa pool Sastrawi (29.596 kata dasar unik)
  - 20.404 kata pelengkap entri KBBI v6.1.0
    (404 kata pelengkap versi 2.0 + 20.000 kata tambahan versi 3.0, seed 2026)

Jika repo masih memuat KBBI.luau versi 10.000 kata, skrip membangun ulang
tahap 2.0 di memori terlebih dahulu (logika & seed sama persis dengan versi
lama) sehingga hasil akhir 50.000 kata KONVERGEN dari titik awal mana pun.

Verifikasi: sha256 ketiga output wajib sama dengan konstanta di bawah;
jika berbeda, skrip gagal dan tidak melakukan commit apa pun.

Idempotensi: jika KBBI.luau sudah berisi 50.000 kata, skrip hanya
memverifikasi sha256 (tanpa membangun ulang) sehingga aman dijalankan ulang.
"""
import hashlib
import json
import os
import random
import re
import sys

SEED = 2026
TOTAL = 50000       # total akhir
PER_LINE = 20       # kata per baris (luau & json)

SHA256_EXPECTED = {
    "KBBI.luau": "9e8d6733bbb8185a2ee9b3c0797e113ff3359d62f90978368e10a148136d5398",
    "KBBI.json": "db76076184bf373671e0485167a69d0c295f3bda5f96c5367150d9ec0a277579",
    "KBBI.txt": "e9492b43558947de0708ecb4ad7331f4572061c6c2ab2d92a983ecbd7f7ad049",
}

README_CONTENT = r'''# KBBI - Kumpulan Kata Bahasa Indonesia

![Jumlah Kata](https://img.shields.io/badge/Jumlah%20Kata-50.000-blue)
![Format](https://img.shields.io/badge/Format-Luau%20%7C%20JSON%20%7C%20TXT-orange)
![Lisensi](https://img.shields.io/badge/Lisensi-MIT-green)

Dataset **50.000 kata bahasa Indonesia** yang tersedia dalam 3 format (**Luau**, **JSON**, **TXT**) siap pakai untuk game **Roblox** — cocok untuk game tebak kata (seperti Wordle Indonesia), generator kata, filter kata, crossword, dan lain-lain. Setiap entri berupa satu kata utuh (**tanpa spasi**).

## Isi Repository

| File | Keterangan |
| --- | --- |
| `KBBI.luau` | ModuleScript berisi 50.000 kata + fungsi pembantu (ambil kata acak, cek kata, dll.) |
| `KBBI.json` | Versi JSON: metadata + array `"kata"` berisi 50.000 kata yang sama |
| `KBBI.txt` | Versi TXT: satu kata per baris (50.000 baris), mudah dibaca bahasa apa pun |
| `README.md` | Dokumentasi repository ini |

## Cara Pakai di Roblox Studio

1. Buat **ModuleScript** (disarankan di `ReplicatedStorage`) dan beri nama `KBBI`.
2. Salin seluruh isi file [KBBI.luau](KBBI.luau) ke ModuleScript tersebut.
3. Panggil dari Script / LocalScript:

```lua
local KBBI = require(game.ReplicatedStorage.KBBI)

print(KBBI.JumlahKata)              --> 50000
print(KBBI.Acak())                  --> contoh: "abang"
print(KBBI.AcakBanyak(5))           --> 5 kata acak tanpa duplikat
print(KBBI.Ada("kucing"))           --> true
print(KBBI.Ambil(1))                --> kata pada indeks pertama
```

> **Tips:** panggil `math.randomseed(os.time())` satu kali saat game mulai agar hasil acak berbeda di setiap sesi.

## Daftar Fungsi

| Anggota | Keterangan |
| --- | --- |
| `KBBI.Kata` | Tabel berisi seluruh 50.000 kata |
| `KBBI.JumlahKata` | Jumlah total kata (50000) |
| `KBBI.Ambil(indeks)` | Ambil kata pada indeks tertentu |
| `KBBI.Acak()` | Ambil satu kata acak |
| `KBBI.AcakBanyak(n)` | Ambil n kata acak tanpa duplikat |
| `KBBI.Ada(kata)` | `true` jika kata ada di kamus (tidak peka huruf besar/kecil) |

## Format JSON & TXT

Ketiga file berisi **kumpulan kata yang identik** (50.000 kata, tanpa duplikat, tanpa spasi, terurut alfabetis) — pilih format yang paling pas untuk kebutuhanmu.

### KBBI.json

Objek JSON berisi metadata + array `"kata"`:

```json
{
  "nama": "KBBI - Dataset Kata Bahasa Indonesia",
  "jumlah_kata": 50000,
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

print(data.jumlah_kata)   --> 50000
print(data.kata[1])       --> "aba"
print(table.find(data.kata, "kucing") ~= nil)  --> true
```

> Aktifkan **Allow HTTP Requests** di Game Settings agar `GetAsync` bisa dipakai. File JSON juga bisa dibaca di Python, JavaScript, dan bahasa lain tanpa konversi apa pun.

### KBBI.txt

Satu kata per baris (50.000 baris, terurut alfabetis) — format paling universal:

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

print(#daftar)      --> 50000
print(daftar[1])    --> "aba"
```

## Spesifikasi Data

- Jumlah kata: **50.000**
- Bentuk: kata bahasa Indonesia, huruf kecil, hanya huruf `a-z` (tanpa angka/simbol)
- **Tanpa spasi** — setiap entri satu kata utuh
- Tanpa duplikat, terurut alfabetis
- Komposisi:
  - **10.000 kata** versi awal — sampel acak deterministik (seed `2026`) dari 29.596 kata dasar Sastrawi
  - **19.596 kata** — sisa kata dasar Sastrawi yang belum termasuk versi awal
  - **20.404 kata** — pelengkap dari daftar entri KBBI v6.1.0 (404 kata versi 2.0 + 20.000 kata tambahan versi 3.0, dipilih deterministik, seed `2026`)

## Sumber Data

- [`data/kata-dasar.txt`](https://github.com/sastrawi/sastrawi/blob/master/data/kata-dasar.txt) milik proyek **[Sastrawi](https://github.com/sastrawi/sastrawi)** — library stemming bahasa Indonesia berlisensi MIT (29.596 kata dasar unik setelah pembersihan).
- [**kbbi-v6-wordlist**](https://github.com/aryakdaniswara/kbbi-v6-wordlist) — daftar entri KBBI v6.1.0, dipakai sebagai sumber 20.404 kata pelengkap.

> **Catatan:** dataset ini adalah kumpulan kata bahasa Indonesia, **bukan** salinan resmi KBBI terbitan Badan Pengembangan dan Pembinaan Bahasa (Kemdikbud). Untuk arti dan definisi resmi sebuah kata, silakan cek [kbbi.kemdikbud.go.id](https://kbbi.kemdikbud.go.id).

## Riwayat Versi

| Versi | Jumlah Kata | Perubahan |
| --- | --- | --- |
| 1.0 | 10.000 | Sampel kata dasar Sastrawi (seed 2026) |
| 2.0 | 30.000 | +19.596 sisa kata dasar Sastrawi, +404 pelengkap KBBI v6.1.0, semua kata tanpa spasi |
| 3.0 | 50.000 | +20.000 kata tambahan dari entri KBBI v6.1.0 (semua tanpa spasi) |

## Lisensi

Kode dan dataset di repository ini dilisensikan **MIT**.
'''


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def verifikasi_dataset():
    gagal = False
    allow_tbd = os.environ.get("KBBI_ALLOW_TBD_SHA") == "1"
    for name, expect in SHA256_EXPECTED.items():
        got = sha256(name)
        if expect.startswith("TBD"):
            if allow_tbd:
                print(f"sha256 {name}: {got} (konstanta belum diisi — dilewati)")
                continue
            print(f"sha256 {name}: konstanta TBD belum diisi di skrip!")
            gagal = True
            continue
        status = "OK" if got == expect else "TIDAK COCOK"
        print(f"sha256 {name}: {got} {status}")
        if got != expect:
            gagal = True
    return gagal


# ---------- 1. kata lama dari KBBI.luau yang sudah ada di repo ----------
src = open("KBBI.luau", encoding="utf-8").read()
i = src.index("local Kata = {")
existing = re.findall(r'"([a-z]+)"', src[i:src.index("}", i)])
print("kata dalam KBBI.luau saat ini:", len(existing))

if len(existing) == TOTAL:
    # Idempotensi: dataset 50.000 sudah ada -> hanya verifikasi, tidak membangun ulang
    gagal = verifikasi_dataset()
    if not os.path.exists("README.md"):
        with open("README.md", "w", encoding="utf-8", newline="\n") as f:
            f.write(README_CONTENT)
        print("README.md ditulis ulang")
    if gagal:
        sys.exit("ERROR: verifikasi dataset gagal")
    print("SELESAI: dataset 50.000 sudah ada & valid — tidak ada perubahan")
    sys.exit(0)

assert len(existing) == len(set(existing)) and existing == sorted(existing), "KBBI.luau lama tidak valid"
base = set(existing)
print("kata lama (luau):", len(base))

# ---------- 2. pool sumber ----------
pool = set()
for l in open("kata-dasar.txt", encoding="utf-8-sig"):
    w = l.strip().lower()
    if re.fullmatch(r"[a-z]{2,}", w):
        pool.add(w)
assert len(pool) == 29596, f"pool Sastrawi {len(pool)} != 29596"

v6 = set()
for l in open("all_entries_v6.1.0.txt", encoding="utf-8"):
    w = l.strip()
    if re.fullmatch(r"[a-z]{2,}", w):
        v6.add(w)
print("pool Sastrawi:", len(pool), "| v6 valid lowercase:", len(v6))

# ---------- 3. tahap 1 (jika masih 10.000 kata): bangun set 30.000 di memori ----------
if len(existing) == 10000:
    new_sast = sorted(pool - base)  # 19.596 kata
    fresh1 = sorted(v6 - pool - base)
    supp1 = sorted(random.Random(SEED).sample(fresh1, 404))
    base30 = sorted(base | set(new_sast) | set(supp1))
    assert len(base30) == 30000, f"tahap 1: {len(base30)} != 30000"
    print("tahap 1 (dari 10.000): baru Sastrawi =", len(new_sast), "| pelengkap =", len(supp1))
elif len(existing) == 30000:
    base30 = sorted(base)
    hilang = pool - base
    assert not hilang, f"kata Sastrawi hilang dari dataset: {sorted(hilang)[:10]}"
    print("tahap 1 (dari 30.000): dataset lama sudah memuat seluruh Sastrawi")
else:
    sys.exit(f"ERROR: KBBI.luau berisi {len(existing)} kata — skrip menerima 10.000, 30.000, atau 50.000")

# ---------- 4. tahap 2: +20.000 kata baru dari KBBI v6 (tanpa spasi) ----------
fresh2 = sorted(set(v6) - set(pool) - set(base30))
print("kandidat baru v6 (fresh):", len(fresh2))
NEW_TOTAL = TOTAL - len(base30)
assert NEW_TOTAL == 20000, f"kebutuhan kata baru {NEW_TOTAL} != 20000"
assert len(fresh2) >= NEW_TOTAL, "kandidat fresh kurang"
supp2 = sorted(random.Random(SEED).sample(fresh2, NEW_TOTAL))
print("contoh 20 kata baru:", supp2[:20])

# ---------- 5. total 50.000 ----------
total = sorted(set(base30) | set(supp2))
assert len(total) == TOTAL, f"total {len(total)} != {TOTAL}"
assert len(set(total)) == TOTAL
assert total == sorted(total)
for w in total:
    assert re.fullmatch(r"[a-z]{2,}", w), f"kata tidak valid: {w!r}"  # tanpa spasi & simbol
print("TOTAL:", len(total), "| pertama:", total[0], "| terakhir:", total[-1])

# ---------- 6. KBBI.luau ----------
header = '''--[[
\tKBBI - Kumpulan Kata Bahasa Indonesia
\t=====================================================================
\tJumlah kata : 50.000 kata bahasa Indonesia (semua kata tanpa spasi)
\tFormat      : ModuleScript Luau (Roblox Studio)
\tSumber data : data/kata-dasar.txt proyek Sastrawi (lisensi MIT)
\t              https://github.com/sastrawi/sastrawi
\tPelengkap   : KBBI v6.1.0 wordlist
\t              https://github.com/aryakdaniswara/kbbi-v6-wordlist
\tVersi lain  : KBBI.json dan KBBI.txt berisi set kata yang sama
\tLisensi     : MIT

\tCara pakai di Roblox Studio:
\t  1. Buat ModuleScript (disarankan di ReplicatedStorage), beri nama KBBI.
\t  2. Salin seluruh isi file ini ke dalam ModuleScript tersebut.
\t  3. Panggil dari Script / LocalScript lain:

\t        local KBBI = require(game.ReplicatedStorage.KBBI)

\t        print(KBBI.JumlahKata)              --> 50000
\t        print(KBBI.Acak())                  --> contoh: "abang"
\t        print(KBBI.Ada("kucing"))           --> true
\t        print(table.concat(KBBI.AcakBanyak(5), ", "))

\tCatatan: panggil math.randomseed(os.time()) sekali saat game mulai
\tagar hasil acak berbeda di setiap sesi.
]]

local Kata = {
'''
body_lines = []
for i2 in range(0, len(total), PER_LINE):
    chunk = ",".join('"%s"' % w for w in total[i2:i2 + PER_LINE])
    body_lines.append("\t" + chunk + ",")

footer = '''}

-- tabel pencarian cepat (O(1)) untuk fungsi Ada()
local Set = {}
for _, kata in ipairs(Kata) do
\tSet[kata] = true
end

KBBI.Kata = Kata -- tabel berisi seluruh kata
KBBI.JumlahKata = #Kata

-- Ambil kata berdasarkan indeks (1 sampai KBBI.JumlahKata)
function KBBI.Ambil(indeks)
\treturn Kata[indeks]
end

-- Ambil satu kata acak
function KBBI.Acak()
\treturn Kata[math.random(1, KBBI.JumlahKata)]
end

-- Ambil beberapa kata acak tanpa duplikat
function KBBI.AcakBanyak(jumlah)
\tlocal hasil, pakai = {}, {}
\tjumlah = math.min(jumlah, KBBI.JumlahKata)
\twhile #hasil < jumlah do
\t\tlocal kata = Kata[math.random(1, KBBI.JumlahKata)]
\t\tif not pakai[kata] then
\t\t\tpakai[kata] = true
\t\t\ttable.insert(hasil, kata)
\t\tend
\tend
\treturn hasil
end

-- Cek apakah sebuah kata ada di dalam kamus (tidak peka huruf besar/kecil)
function KBBI.Ada(kata)
\treturn Set[string.lower(tostring(kata))] == true
end

return KBBI
'''
with open("KBBI.luau", "w", encoding="utf-8", newline="\n") as f:
    f.write(header + "\n".join(body_lines) + "\n" + footer)

# ---------- 7. KBBI.txt ----------
with open("KBBI.txt", "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(total) + "\n")

# ---------- 8. KBBI.json (metadata + array) ----------
data = {
    "nama": "KBBI - Dataset Kata Bahasa Indonesia",
    "deskripsi": "50.000 kata bahasa Indonesia (non-resmi), untuk game Roblox, edukasi, dan aplikasi kata",
    "sumber": "data/kata-dasar.txt proyek Sastrawi (lisensi MIT) + pelengkap KBBI v6.1.0 wordlist",
    "sumber_url": "https://github.com/sastrawi/sastrawi",
    "sumber_tambahan": "20.404 kata pelengkap dari KBBI v6.1.0 (repo kbbi-v6-wordlist)",
    "sumber_tambahan_url": "https://github.com/aryakdaniswara/kbbi-v6-wordlist",
    "lisensi": "MIT",
    "jumlah_kata": len(total),
    "seed": SEED,
    "urutan": "alfabetis",
    "tanpa_spasi": True,
    "kata": total,
}
meta = {k: v for k, v in data.items() if k != "kata"}
lines = ["{"]
for k in meta:
    lines.append(f'  "{k}": {json.dumps(meta[k], ensure_ascii=False)},')
lines.append('  "kata": [')
for i2 in range(0, len(total), PER_LINE):
    chunk = total[i2:i2 + PER_LINE]
    row = ", ".join(f'"{w}"' for w in chunk)
    tail = "," if i2 + PER_LINE < len(total) else ""
    lines.append("    " + row + tail)
lines += ["  ]", "}"]
with open("KBBI.json", "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")

# ---------- 9. README.md ----------
with open("README.md", "w", encoding="utf-8", newline="\n") as f:
    f.write(README_CONTENT)
print("README.md ditulis")

# ---------- 10. verifikasi sha256 terhadap konstanta ----------
gagal = verifikasi_dataset()

# verifikasi baca-kembali
back = json.load(open("KBBI.json", encoding="utf-8"))
txt_lines = open("KBBI.txt", encoding="utf-8").read().splitlines()
src2 = open("KBBI.luau", encoding="utf-8").read()
j2 = src2.index("local Kata = {")
kata2 = re.findall(r'"([a-z]+)"', src2[j2:src2.index("}", j2)])
ok = (back["kata"] == total and back["jumlah_kata"] == TOTAL
      and len(txt_lines) == TOTAL and txt_lines == total
      and kata2 == total)
print("konsistensi JSON == TXT == LUAU:", ok)
print("tanpa spasi di seluruh 50.000 kata:", all(" " not in w for w in total))
if gagal or not ok:
    sys.exit("ERROR: verifikasi gagal, tidak ada commit yang dibuat")
print("SELESAI: dataset 50.000 kata valid")
