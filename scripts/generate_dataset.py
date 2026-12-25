#!/usr/bin/env python3
"""Pembangkit dataset KBBI 30.000 kata (deterministik, seed 2026).

Dijalankan otomatis oleh workflow .github/workflows/import-dataset.yml.
Prasyarat di direktori kerja repo:
  - KBBI.luau               : versi 10.000 kata (sudah ada di repo)
  - kata-dasar.txt          : sumber Sastrawi (diunduh oleh workflow)
  - all_entries_v6.1.0.txt  : sumber KBBI v6 wordlist (diunduh oleh workflow)

Output (ditimpa): KBBI.luau, KBBI.json, KBBI.txt — set kata identik,
terurut alfabetis, tanpa spasi.

Komposisi 30.000 kata:
  - 10.000 kata versi awal (diekstrak dari KBBI.luau)
  - 19.596 kata sisa pool Sastrawi (29.596 kata dasar unik)
  - 404 kata pelengkap dari KBBI v6.1.0 (dipilih deterministik, seed 2026)

Verifikasi: sha256 ketiga output wajib sama dengan konstanta di bawah;
jika berbeda, skrip gagal dan tidak melakukan commit apa pun.
"""
import hashlib
import json
import os
import random
import re
import sys

SEED = 2026
NEW_TOTAL = 20000   # kata baru
TOTAL = 30000       # total akhir
PER_LINE = 20       # kata per baris (luau & json)

SHA256_EXPECTED = {
    "KBBI.luau": "60998d961a0ba6c0c1fbc163b3cd8edd368f70c6e363ca518c4aeaa777bd9944",
    "KBBI.json": "3c465c3a5f45e29d5505ae5eb68da078f4baf65ba893dfcc851a99564fc49401",
    "KBBI.txt": "29dbb6b38b90ccb92f9a79d58bc8e043ec4d09fe3e84d428978627df5b2a7804",
}


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ---------- 1. kata lama dari KBBI.luau yang sudah ada di repo ----------
src = open("KBBI.luau", encoding="utf-8").read()
i = src.index("local Kata = {")
existing = re.findall(r'"([a-z]+)"', src[i:src.index("}", i)])
assert len(existing) == 10000 and len(set(existing)) == 10000 and existing == sorted(existing), "KBBI.luau lama tidak valid"
print("kata lama (luau):", len(existing))

# ---------- 2. pool Sastrawi (metode pembersihan sama seperti build asli) ----------
pool = set()
for l in open("kata-dasar.txt", encoding="utf-8-sig"):
    w = l.strip().lower()
    if re.fullmatch(r"[a-z]{2,}", w):
        pool.add(w)
assert len(pool) == 29596, f"pool Sastrawi {len(pool)} != 29596"
new_sast = sorted(pool - set(existing))
print("baru dari Sastrawi:", len(new_sast))

# ---------- 3. pelengkap KBBI v6 (hanya entri yang SUDAH lowercase a-z murni) ----------
v6 = set()
for l in open("all_entries_v6.1.0.txt", encoding="utf-8"):
    w = l.strip()
    if re.fullmatch(r"[a-z]{2,}", w):
        v6.add(w)
fresh = sorted(v6 - pool - set(existing))
print("v6 valid lowercase:", len(v6), "| fresh:", len(fresh))

need = NEW_TOTAL - len(new_sast)
print("pelengkap dibutuhkan:", need)
assert len(fresh) >= need, "kandidat fresh kurang"
supp = sorted(random.Random(SEED).sample(fresh, need))
print("contoh 20 pelengkap:", supp[:20])

# ---------- 4. total 30.000 ----------
total = sorted(set(existing) | set(new_sast) | set(supp))
assert len(total) == TOTAL, f"total {len(total)} != {TOTAL}"
assert len(set(total)) == TOTAL
assert total == sorted(total)
for w in total:
    assert re.fullmatch(r"[a-z]{2,}", w), f"kata tidak valid: {w!r}"
print("TOTAL:", len(total), "| pertama:", total[0], "| terakhir:", total[-1])

# ---------- 5. KBBI.luau ----------
header = '''--[[
\tKBBI - Kumpulan Kata Bahasa Indonesia
\t=====================================================================
\tJumlah kata : 30.000 kata bahasa Indonesia (semua kata tanpa spasi)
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

\t        print(KBBI.JumlahKata)              --> 30000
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

# ---------- 6. KBBI.txt ----------
with open("KBBI.txt", "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(total) + "\n")

# ---------- 7. KBBI.json (metadata + array) ----------
data = {
    "nama": "KBBI - Dataset Kata Bahasa Indonesia",
    "deskripsi": "30.000 kata bahasa Indonesia (non-resmi), untuk game Roblox, edukasi, dan aplikasi kata",
    "sumber": "data/kata-dasar.txt proyek Sastrawi (lisensi MIT) + pelengkap KBBI v6.1.0 wordlist",
    "sumber_url": "https://github.com/sastrawi/sastrawi",
    "sumber_tambahan": "404 kata pelengkap dari KBBI v6.1.0 (repo kbbi-v6-wordlist)",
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

# ---------- 8. verifikasi sha256 terhadap versi terverifikasi ----------
gagal = False
for name, expect in SHA256_EXPECTED.items():
    got = sha256(name)
    status = "OK" if got == expect else "TIDAK COCOK"
    print(f"sha256 {name}: {got} {status}")
    if got != expect:
        gagal = True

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
if gagal or not ok:
    sys.exit("ERROR: verifikasi gagal, tidak ada commit yang dibuat")
print("SELESAI: dataset 30.000 kata valid")
