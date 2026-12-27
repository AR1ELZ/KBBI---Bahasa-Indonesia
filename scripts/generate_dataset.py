#!/usr/bin/env python3
"""Pembangkit dataset KBBI 120.000 kata (deterministik, seed 2026).

Dijalankan otomatis oleh workflow .github/workflows/import-dataset.yml.
Prasyarat di direktori kerja repo:
  - KBBI.luau               : versi 10.000 / 30.000 / 50.000 / 100.000 kata (sudah ada di repo)
  - kata-dasar.txt          : sumber Sastrawi (diunduh oleh workflow)
  - all_entries_v6.1.0.txt  : sumber KBBI v6 wordlist (diunduh oleh workflow)

Output (ditimpa): KBBI.luau, KBBI.json, KBBI.txt, README.md — set kata
identik di ketiga format, terurut alfabetis, semua entri tanpa spasi.

Komposisi 120.000 kata:
  - 10.000 kata versi awal (sampel kata dasar Sastrawi, seed 2026)
  - 19.596 kata sisa pool Sastrawi (29.596 kata dasar unik)
  - 20.404 kata pelengkap entri KBBI v6.1.0
    (404 kata pelengkap versi 2.0 + 20.000 kata tambahan versi 3.0, seed 2026)
  - 50.000 kata tambahan entri KBBI v6.1.0 versi 4.0 (seed 2026)
  - 20.000 kata tambahan versi 5.0 (seed 2026): entri tunggal KBBI v6.1.0
    + token kata tunggal hasil pemenggalan entri frasa & entri bertanda
    hubung dari wordlist KBBI v6.1.0 yang sama (semua token murni a-z,
    tanpa spasi — dipakai karena kandidat entri tunggal saja sudah
    tersisa kurang dari 20.000)

Penting: tahap 1-3 (versi 1.0-4.0) tetap memakai definisi pool lama
(HANYA entri tunggal v6) agar konvergen dengan dataset yang sudah
terbit. Definisi pool yang diperluas (v6_ext) dipakai HANYA di tahap 4.

Jika repo masih memuat KBBI.luau versi 10.000, 30.000, 50.000, atau
100.000 kata, skrip membangun ulang tahap-tahap sebelumnya di memori
terlebih dahulu (logika & seed sama persis dengan versi lama) sehingga
hasil akhir 120.000 kata KONVERGEN dari titik awal mana pun.

Verifikasi: sha256 ketiga output wajib sama dengan konstanta di bawah;
jika berbeda, skrip gagal dan tidak melakukan commit apa pun.

Idempotensi: jika KBBI.luau sudah berisi 120.000 kata, skrip hanya
memverifikasi sha256 (tanpa membangun ulang) sehingga aman dijalankan ulang.

Commit: setelah semua verifikasi lolos, skrip melakukan commit & push
dengan pesan yang benar (di dalam repo git, mis. GitHub Actions). Di luar
repo git, langkah ini dilewati.
"""
import hashlib
import json
import os
import random
import re
import subprocess
import sys

SEED = 2026
TOTAL = 120000      # total akhir
PER_LINE = 20       # kata per baris (luau & json)

SHA256_EXPECTED = {
    "KBBI.luau": "724599a257a5e1a6360f95b2032ac005c6b75c41a76f55fc01eab0629d4a777d",
    "KBBI.json": "77665a4e557833bcca8124b94524c10760f1c9c2ee025cb58a8ed8fd83f6ed53",
    "KBBI.txt": "cbf84e4dab3214d9ff70213b972fb636668124514a926aaa475bd6f3304af2c6",
}

PESAN_COMMIT = "Tambah 20.000 kata baru tanpa spasi (total 120.000 kata)"

README_CONTENT = r'''# KBBI - Kumpulan Kata Bahasa Indonesia

![Jumlah Kata](https://img.shields.io/badge/Jumlah%20Kata-120.000-blue)
![Format](https://img.shields.io/badge/Format-Luau%20%7C%20JSON%20%7C%20TXT-orange)
![Lisensi](https://img.shields.io/badge/Lisensi-MIT-green)

Dataset **120.000 kata bahasa Indonesia** yang tersedia dalam 3 format (**Luau**, **JSON**, **TXT**) siap pakai untuk game **Roblox** — cocok untuk game tebak kata (seperti Wordle Indonesia), generator kata, filter kata, crossword, dan lain-lain. Setiap entri berupa satu kata utuh (**tanpa spasi**).

## Isi Repository

| File | Keterangan |
| --- | --- |
| `KBBI.luau` | ModuleScript berisi 120.000 kata + fungsi pembantu (ambil kata acak, cek kata, dll.) |
| `KBBI.json` | Versi JSON: metadata + array `"kata"` berisi 120.000 kata yang sama |
| `KBBI.txt` | Versi TXT: satu kata per baris (120.000 baris), mudah dibaca bahasa apa pun |
| `README.md` | Dokumentasi repository ini |

## Cara Pakai di Roblox Studio

1. Buat **ModuleScript** (disarankan di `ReplicatedStorage`) dan beri nama `KBBI`.
2. Salin seluruh isi file [KBBI.luau](KBBI.luau) ke ModuleScript tersebut.
3. Panggil dari Script / LocalScript:

```lua
local KBBI = require(game.ReplicatedStorage.KBBI)

print(KBBI.JumlahKata)              --> 120000
print(KBBI.Acak())                  --> contoh: "abang"
print(KBBI.AcakBanyak(5))           --> 5 kata acak tanpa duplikat
print(KBBI.Ada("kucing"))           --> true
print(KBBI.Ambil(1))                --> kata pada indeks pertama
```

> **Tips:** panggil `math.randomseed(os.time())` satu kali saat game mulai agar hasil acak berbeda di setiap sesi.

## Daftar Fungsi

| Anggota | Keterangan |
| --- | --- |
| `KBBI.Kata` | Tabel berisi seluruh 120.000 kata |
| `KBBI.JumlahKata` | Jumlah total kata (120000) |
| `KBBI.Ambil(indeks)` | Ambil kata pada indeks tertentu |
| `KBBI.Acak()` | Ambil satu kata acak |
| `KBBI.AcakBanyak(n)` | Ambil n kata acak tanpa duplikat |
| `KBBI.Ada(kata)` | `true` jika kata ada di kamus (tidak peka huruf besar/kecil) |

## Format JSON & TXT

Ketiga file berisi **kumpulan kata yang identik** (120.000 kata, tanpa duplikat, tanpa spasi, terurut alfabetis) — pilih format yang paling pas untuk kebutuhanmu.

### KBBI.json

Objek JSON berisi metadata + array `"kata"`:

```json
{
  "nama": "KBBI - Dataset Kata Bahasa Indonesia",
  "jumlah_kata": 120000,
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

print(data.jumlah_kata)   --> 120000
print(data.kata[1])       --> "aba"
print(table.find(data.kata, "kucing") ~= nil)  --> true
```

> Aktifkan **Allow HTTP Requests** di Game Settings agar `GetAsync` bisa dipakai. File JSON juga bisa dibaca di Python, JavaScript, dan bahasa lain tanpa konversi apa pun.

### KBBI.txt

Satu kata per baris (120.000 baris, terurut alfabetis) — format paling universal:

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

print(#daftar)      --> 120000
print(daftar[1])    --> "aba"
```

## Spesifikasi Data

- Jumlah kata: **120.000**
- Bentuk: kata bahasa Indonesia, huruf kecil, hanya huruf `a-z` (tanpa angka/simbol)
- **Tanpa spasi** — setiap entri satu kata utuh
- Tanpa duplikat, terurut alfabetis
- Komposisi:
  - **10.000 kata** versi awal — sampel acak deterministik (seed `2026`) dari 29.596 kata dasar Sastrawi
  - **19.596 kata** — sisa kata dasar Sastrawi yang belum termasuk versi awal
  - **20.404 kata** — pelengkap entri tunggal KBBI v6.1.0 (404 kata versi 2.0 + 20.000 kata versi 3.0, dipilih deterministik, seed `2026`)
  - **50.000 kata** — tambahan entri tunggal KBBI v6.1.0 versi 4.0 (dipilih deterministik, seed `2026`)
  - **20.000 kata** — tambahan versi 5.0: entri tunggal KBBI v6.1.0 + token kata tunggal dari entri frasa & entri bertanda hubung KBBI v6.1.0 (dipilih deterministik, seed `2026`)

## Sumber Data

- [`data/kata-dasar.txt`](https://github.com/sastrawi/sastrawi/blob/master/data/kata-dasar.txt) milik proyek **[Sastrawi](https://github.com/sastrawi/sastrawi)** — library stemming bahasa Indonesia berlisensi MIT (29.596 kata dasar unik setelah pembersihan).
- [**kbbi-v6-wordlist**](https://github.com/aryakdaniswara/kbbi-v6-wordlist) — daftar entri KBBI v6.1.0, dipakai sebagai sumber 90.404 kata pelengkap (entri tunggal + token kata tunggal dari entri frasa/bertanda hubung).

> **Catatan:** dataset ini adalah kumpulan kata bahasa Indonesia, **bukan** salinan resmi KBBI terbitan Badan Pengembangan dan Pembinaan Bahasa (Kemdikbud). Untuk arti dan definisi resmi sebuah kata, silakan cek [kbbi.kemdikbud.go.id](https://kbbi.kemdikbud.go.id).

## Riwayat Versi

| Versi | Jumlah Kata | Perubahan |
| --- | --- | --- |
| 1.0 | 10.000 | Sampel kata dasar Sastrawi (seed 2026) |
| 2.0 | 30.000 | +19.596 sisa kata dasar Sastrawi, +404 pelengkap KBBI v6.1.0, semua kata tanpa spasi |
| 3.0 | 50.000 | +20.000 kata tambahan dari entri KBBI v6.1.0 (semua tanpa spasi) |
| 4.0 | 100.000 | +50.000 kata tambahan dari entri KBBI v6.1.0 (semua tanpa spasi) |
| 5.0 | 120.000 | +20.000 kata tambahan (entri tunggal + token frasa KBBI v6.1.0, semua tanpa spasi) |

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


def commit_dan_push():
    """Commit & push dataset setelah semua verifikasi lolos.

    Di GitHub Actions (dalam repo git): commit dengan PESAN_COMMIT lalu push.
    Di luar repo git (mis. simulasi lokal): dilewati.
    """
    if not os.path.isdir(".git"):
        print("bukan repo git — commit otomatis dilewati")
        return
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=False)
    subprocess.run(["git", "config", "user.email",
                    "41898282+github-actions[bot]@users.noreply.github.com"], check=False)
    subprocess.run(["git", "add", "KBBI.luau", "KBBI.json", "KBBI.txt", "README.md"],
                   check=False)
    r = subprocess.run(["git", "diff", "--cached", "--quiet"])
    if r.returncode == 0:
        print("tidak ada perubahan untuk di-commit")
        return
    subprocess.run(["git", "commit", "-m", PESAN_COMMIT], check=False)
    p = subprocess.run(["git", "push"], check=False)
    print("commit & push dataset:", "OK" if p.returncode == 0 else "GAGAL")


# ---------- 1. kata lama dari KBBI.luau yang sudah ada di repo ----------
src = open("KBBI.luau", encoding="utf-8").read()
i = src.index("local Kata = {")
existing = re.findall(r'"([a-z]+)"', src[i:src.index("}", i)])
print("kata dalam KBBI.luau saat ini:", len(existing))

if len(existing) == TOTAL:
    # Idempotensi: dataset 120.000 sudah ada -> hanya verifikasi, tidak membangun ulang
    gagal = verifikasi_dataset()
    if not os.path.exists("README.md"):
        with open("README.md", "w", encoding="utf-8", newline="\n") as f:
            f.write(README_CONTENT)
        print("README.md ditulis ulang")
    if gagal:
        sys.exit("ERROR: verifikasi dataset gagal")
    print("SELESAI: dataset 120.000 sudah ada & valid — tidak ada perubahan")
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

# v6_direct: entri tunggal murni a-z (definisi pool versi 1.0-4.0 — JANGAN diubah)
v6_direct = set()
# v6_ext: v6_direct + token kata tunggal dari entri frasa / bertanda hubung
#         (definisi pool baru, dipakai HANYA di tahap 4 / versi 5.0)
v6_ext = set()
for l in open("all_entries_v6.1.0.txt", encoding="utf-8"):
    w = l.strip()
    if re.fullmatch(r"[a-z]{2,}", w):
        v6_direct.add(w)
        v6_ext.add(w)
    else:
        for tok in re.split(r"[\s\-]+", w.lower()):
            if re.fullmatch(r"[a-z]{2,}", tok):
                v6_ext.add(tok)
print("pool Sastrawi:", len(pool), "| v6 entri tunggal:", len(v6_direct),
      "| v6 diperluas (dgn token frasa):", len(v6_ext))

# ---------- 3. tahap 1 (jika masih 10.000 kata): bangun set 30.000 ----------
base30 = None
if len(existing) == 10000:
    new_sast = sorted(pool - base)  # 19.596 kata
    fresh1 = sorted(v6_direct - pool - base)
    supp1 = sorted(random.Random(SEED).sample(fresh1, 404))
    base30 = sorted(base | set(new_sast) | set(supp1))
    assert len(base30) == 30000, f"tahap 1: {len(base30)} != 30000"
    print("tahap 1 (dari 10.000): baru Sastrawi =", len(new_sast), "| pelengkap =", len(supp1))
elif len(existing) >= 30000:
    hilang = pool - base
    assert not hilang, f"kata Sastrawi hilang dari dataset: {sorted(hilang)[:10]}"
    base30 = base  # set
    print("tahap 1: dataset lama sudah memuat seluruh Sastrawi")
else:
    sys.exit(f"ERROR: KBBI.luau berisi {len(existing)} kata — skrip menerima 10.000, 30.000, 50.000, 100.000, atau 120.000")

# ---------- 4. tahap 2 (jika belum 50.000): +20.000 kata baru dari KBBI v6 ----------
base50 = None
if len(existing) >= 50000:
    base50 = base  # set
else:
    fresh2 = sorted(v6_direct - pool - set(base30))
    print("kandidat baru v6 (fresh, tahap 2):", len(fresh2))
    assert len(fresh2) >= 20000, "kandidat fresh tahap 2 kurang"
    supp2 = sorted(random.Random(SEED).sample(fresh2, 20000))
    base50 = set(base30) | set(supp2)
    assert len(base50) == 50000, f"tahap 2: {len(base50)} != 50000"
    print("tahap 2: +20.000 kata -> 50.000")

# ---------- 5. tahap 3 (jika belum 100.000): +50.000 kata baru dari KBBI v6 ----------
base100 = None
if len(existing) >= 100000:
    base100 = base  # set
    print("tahap 3: dataset lama sudah 100.000 kata")
else:
    fresh3 = sorted(v6_direct - pool - set(base50))
    print("kandidat baru v6 (fresh, tahap 3):", len(fresh3))
    assert len(fresh3) >= 50000, "kandidat fresh tahap 3 kurang"
    supp3 = sorted(random.Random(SEED).sample(fresh3, 50000))
    base100 = set(base50) | set(supp3)
    assert len(base100) == 100000, f"tahap 3: {len(base100)} != 100000"
    print("tahap 3: +50.000 kata -> 100.000")

# ---------- 6. tahap 4: +20.000 kata baru (entri tunggal + token frasa v6) ----------
fresh5 = sorted(v6_ext - pool - set(base100))
print("kandidat baru v6 diperluas (fresh, tahap 4):", len(fresh5))
NEW_TOTAL = TOTAL - len(base100)
assert NEW_TOTAL == 20000, f"kebutuhan kata baru {NEW_TOTAL} != 20000"
assert len(fresh5) >= NEW_TOTAL, "kandidat fresh tahap 4 kurang"
supp5 = sorted(random.Random(SEED).sample(fresh5, NEW_TOTAL))
print("contoh 20 kata baru:", supp5[:20])

# ---------- 7. total 120.000 ----------
total = sorted(set(base100) | set(supp5))
assert len(total) == TOTAL, f"total {len(total)} != {TOTAL}"
assert len(set(total)) == TOTAL
assert total == sorted(total)
for w in total:
    assert re.fullmatch(r"[a-z]{2,}", w), f"kata tidak valid: {w!r}"  # tanpa spasi & simbol
print("TOTAL:", len(total), "| pertama:", total[0], "| terakhir:", total[-1])

# ---------- 8. KBBI.luau ----------
header = '''--[[
\tKBBI - Kumpulan Kata Bahasa Indonesia
\t=====================================================================
\tJumlah kata : 120.000 kata bahasa Indonesia (semua kata tanpa spasi)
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

\t        print(KBBI.JumlahKata)              --> 120000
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

# ---------- 9. KBBI.txt ----------
with open("KBBI.txt", "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(total) + "\n")

# ---------- 10. KBBI.json (metadata + array) ----------
data = {
    "nama": "KBBI - Dataset Kata Bahasa Indonesia",
    "deskripsi": "120.000 kata bahasa Indonesia (non-resmi), untuk game Roblox, edukasi, dan aplikasi kata",
    "sumber": "data/kata-dasar.txt proyek Sastrawi (lisensi MIT) + pelengkap KBBI v6.1.0 wordlist",
    "sumber_url": "https://github.com/sastrawi/sastrawi",
    "sumber_tambahan": "90.404 kata pelengkap dari KBBI v6.1.0 (404 versi 2.0 + 20.000 versi 3.0 + 50.000 versi 4.0 + 20.000 versi 5.0, repo kbbi-v6-wordlist)",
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

# ---------- 11. README.md ----------
with open("README.md", "w", encoding="utf-8", newline="\n") as f:
    f.write(README_CONTENT)
print("README.md ditulis")

# ---------- 12. verifikasi sha256 terhadap konstanta ----------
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
print("tanpa spasi di seluruh 120.000 kata:", all(" " not in w for w in total))
if gagal or not ok:
    sys.exit("ERROR: verifikasi gagal, tidak ada commit yang dibuat")
commit_dan_push()
print("SELESAI: dataset 120.000 kata valid")
