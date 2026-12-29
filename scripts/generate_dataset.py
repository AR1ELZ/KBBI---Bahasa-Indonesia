#!/usr/bin/env python3
"""Pembangkit dataset KBBI 150.000 kata (deterministik, seed 2026).

Dijalankan otomatis oleh workflow .github/workflows/import-dataset.yml.
Prasyarat di direktori kerja repo:
  - KBBI.luau               : versi 10.000 / 30.000 / 50.000 / 100.000 /
                              120.000 kata (sudah ada di repo)
  - kata-dasar.txt          : sumber Sastrawi (diunduh oleh workflow)
  - all_entries_v6.1.0.txt  : sumber KBBI v6 wordlist (diunduh oleh workflow)
  - id_ID.aff + id_ID.dic   : kamus ejaan hunspell id_ID v2 (diunduh skrip,
                              sha256 dipin)
  - id_full.txt             : korpus frekuensi OpenSubtitles bahasa
                              Indonesia (diunduh skrip, sha256 dipin)

Output (ditimpa): KBBI.luau, KBBI.json, KBBI.txt, README.md — set kata
identik di ketiga format, terurut alfabetis, semua entri tanpa spasi.

Komposisi 150.000 kata:
  - 10.000 kata versi awal (sampel kata dasar Sastrawi, seed 2026)
  - 19.596 kata sisa pool Sastrawi (29.596 kata dasar unik)
  - 20.404 kata pelengkap entri KBBI v6.1.0 (404 kata pelengkap versi 2.0
    + 20.000 kata tambahan versi 3.0, seed 2026)
  - 50.000 kata tambahan entri tunggal KBBI v6.1.0 versi 4.0 (seed 2026)
  - 20.000 kata tambahan versi 5.0 (seed 2026): entri tunggal KBBI v6.1.0
    + token kata tunggal hasil pemenggalan entri frasa & entri bertanda
    hubung dari wordlist KBBI v6.1.0 yang sama (semua token murni a-z,
    tanpa spasi)
  - 30.000 kata tambahan versi 6.0 (seed 2026), berlapis kualitas:
      A  sisa entri/token KBBI v6.1.0 yang belum dipakai
      C  bentukan morfologis murni dari kamus ejaan hunspell id_ID v2
         tanpa klitik, tervalidasi mesin hunspell (spylls)
      D  kata dengan bukti pemakaian nyata di korpus OpenSubtitles yang
         lolos validasi mesin hunspell
      E  bentukan dengan maksimal satu klitik (ku/mu/nya), tanpa
         partikel, tervalidasi mesin hunspell
      F1 bentukan berpartikel tunggal (-lah/-kah), tervalidasi
      F2 sisa bentukan valid lainnya (dipakai seperlunya sampai 30.000)

Penting: tahap 1-4 (versi 1.0-5.0) tetap memakai definisi pool lama
(HANYA entri tunggal v6 / token frasa) agar konvergen dengan dataset
yang sudah terbit. Ekspansi hunspell & korpus dipakai HANYA di tahap 5.

Jika repo masih memuat KBBI.luau versi 10.000, 30.000, 50.000, 100.000,
atau 120.000 kata, skrip membangun ulang tahap-tahap sebelumnya di memori
terlebih dahulu (logika & seed sama persis dengan versi lama) sehingga
hasil akhir 150.000 kata KONVERGEN dari titik awal mana pun.

Verifikasi: sha256 ketiga output wajib sama dengan konstanta di bawah;
jika berbeda, skrip gagal dan tidak melakukan commit apa pun. Sha256
sumber unduhan (hunspell id_ID, korpus OpenSubtitles) juga dipin.

Idempotensi: jika KBBI.luau sudah berisi 150.000 kata, skrip hanya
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
import urllib.request

SEED = 2026
TOTAL = 150000      # total akhir
PER_LINE = 20       # kata per baris (luau & json)

SPYLLS_VERSION = "0.1.7"

# sumber unduhan tahap 5 — sha256 dipin agar build deterministik
SUMBER_UNDUH = {
    "id_ID.aff": (
        "https://raw.githubusercontent.com/LibreOffice/dictionaries/master/id/id_ID.aff",
        "c625d5b237a489c452cf1f9c666600103e8093667dff89e7030a24217995dc79",
    ),
    "id_ID.dic": (
        "https://raw.githubusercontent.com/LibreOffice/dictionaries/master/id/id_ID.dic",
        "775ff17a52801f3d2ee80120952fb44cc9bac6c3cf61740de775e439851a5803",
    ),
    "id_full.txt": (
        "https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2016/id/id_full.txt",
        "e8d98720854fdb434b455ec138684c089b0733d6140d4681f991a94d367ad463",
    ),
}

SHA256_EXPECTED = {
    "KBBI.luau": "8994f60158442b494bce2548771cae083f153d656fdd4859e9184593c691e701",
    "KBBI.json": "ae2c101519e29c42a6fc6fa70b9e296ab49e7def5a3fb44b5c985e5dddb4b747",
    "KBBI.txt": "bd5a2729a0cfd10b37e4a066b4e9e7489133f61b55c7aa3ddbc26542023f45bf",
}

PESAN_COMMIT = "Tambah 30.000 kata baru tanpa spasi (total 150.000 kata)"

README_CONTENT = r'''# KBBI - Kumpulan Kata Bahasa Indonesia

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


def unduh_sumber_terpin():
    """Pastikan sumber unduhan tahap 5 ada di direktori kerja & sha256 cocok."""
    for nama, (url, sha) in SUMBER_UNDUH.items():
        if os.path.exists(nama):
            if sha256(nama) == sha:
                print(f"sumber {nama}: sudah ada, sha256 cocok")
                continue
            print(f"sumber {nama}: sha256 tidak cocok, diunduh ulang")
            os.remove(nama)
        print(f"mengunduh {nama} ...")
        urllib.request.urlretrieve(url, nama)
        if sha256(nama) != sha:
            sys.exit(f"ERROR: sha256 {nama} tidak cocok setelah diunduh")
    print("semua sumber unduhan terpin & valid")


def pastikan_spylls():
    """Pastikan spylls (hunspell murni Python) tersedia dengan versi terpin."""
    try:
        import spylls.hunspell  # noqa: F401
        return
    except ImportError:
        pass
    print(f"menginstal spylls=={SPYLLS_VERSION} ...")
    subprocess.run([sys.executable, "-m", "pip", "install", "--quiet",
                    f"spylls=={SPYLLS_VERSION}"], check=True)


# ---------- 1. kata lama dari KBBI.luau yang sudah ada di repo ----------
src = open("KBBI.luau", encoding="utf-8").read()
i = src.index("local Kata = {")
existing = re.findall(r'"([a-z]+)"', src[i:src.index("}", i)])
print("kata dalam KBBI.luau saat ini:", len(existing))

if len(existing) == TOTAL:
    # Idempotensi: dataset 150.000 sudah ada -> hanya verifikasi, tidak membangun ulang
    gagal = verifikasi_dataset()
    if not os.path.exists("README.md"):
        with open("README.md", "w", encoding="utf-8", newline="\n") as f:
            f.write(README_CONTENT)
        print("README.md ditulis ulang")
    if gagal:
        sys.exit("ERROR: verifikasi dataset gagal")
    print("SELESAI: dataset 150.000 sudah ada & valid — tidak ada perubahan")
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
#         (definisi pool baru, dipakai di tahap 4 / versi 5.0 dan tahap 5)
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
    sys.exit(f"ERROR: KBBI.luau berisi {len(existing)} kata — skrip menerima 10.000, 30.000, 50.000, 100.000, 120.000, atau 150.000")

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

# ---------- 6. tahap 4 (jika belum 120.000): +20.000 kata (entri tunggal + token frasa v6) ----------
base120 = None
if len(existing) >= 120000:
    base120 = base  # set
    print("tahap 4: dataset lama sudah 120.000 kata")
else:
    fresh5 = sorted(v6_ext - pool - set(base100))
    print("kandidat baru v6 diperluas (fresh, tahap 4):", len(fresh5))
    assert len(fresh5) >= 20000, "kandidat fresh tahap 4 kurang"
    supp5 = sorted(random.Random(SEED).sample(fresh5, 20000))
    base120 = set(base100) | set(supp5)
    assert len(base120) == 120000, f"tahap 4: {len(base120)} != 120000"
    print("tahap 4: +20.000 kata -> 120.000")

# ---------- 7. tahap 5 (versi 6.0): +30.000 kata berlapis kualitas ----------
unduh_sumber_terpin()
pastikan_spylls()

cond_cache = {}


def _cond_re(cond, suffix):
    key = (cond, suffix)
    if key not in cond_cache:
        if cond in (".", ""):
            r = r".*"
        else:
            r = ""
            for ch in cond:
                if ch == ".":
                    r += "."
                elif ch == "[":
                    r += "["
                elif ch == "^" and r.endswith("["):
                    r += "^"
                elif ch == "]":
                    r += "]"
                else:
                    r += re.escape(ch)
            r = r + ("$" if suffix else "^")
        cond_cache[key] = re.compile(r)
    return cond_cache[key]


KLITIK_SFX_AKHIRAN = ("lah", "kah", "nya", "pun", "ku", "mu")
KLITIK_PFX = ("ku", "kau", "mu")
PARTIKEL_AKHIRAN = ("lah", "kah", "pun")
KLITIK_GANDA_AKHIRAN = ("kulah", "kukah", "mulah", "mukah",
                        "nyalah", "nyakah", "annyalah", "annyakah")

rules = {"SFX": {}, "PFX": {}}
with open("id_ID.aff", encoding="iso-8859-1") as _f:
    for _line in _f:
        _line = _line.rstrip("\n")
        if not _line.startswith(("SFX ", "PFX ")):
            continue
        _parts = _line.split()
        if len(_parts) == 4 and _parts[2] in ("Y", "N"):
            continue  # header blok afiks
        if len(_parts) >= 4:
            _rtype, _flag, _strip, _affix_field = _parts[0], _parts[1], _parts[2], _parts[3]
            _cond = _parts[4] if len(_parts) > 4 else "."
            if "/" in _affix_field:
                _affix, _cont = _affix_field.split("/", 1)
                _cont_flags = [_cont[i:i + 2] for i in range(0, len(_cont), 2)]
            else:
                _affix, _cont_flags = _affix_field, []
            _affix = "" if _affix == "0" else _affix
            _klitik = (_rtype == "SFX" and _affix.endswith(KLITIK_SFX_AKHIRAN)) or \
                      (_rtype == "PFX" and _affix in KLITIK_PFX)
            rules.setdefault(_rtype, {}).setdefault(_flag, []).append({
                "strip": "" if _strip == "0" else _strip,
                "affix": _affix,
                "cond": _cond,
                "cont": _cont_flags,
                "klitik": _klitik,
            })

dic_entries = []
with open("id_ID.dic", encoding="iso-8859-1") as _f:
    next(_f)  # baris pertama = jumlah entri
    for _line in _f:
        _line = _line.strip()
        if not _line:
            continue
        _w_orig, _, _flags = _line.partition("/")
        _w = _w_orig.strip().lower()
        if not re.fullmatch(r"[a-z]{2,}", _w):
            continue
        _fs = [_flags[i:i + 2] for i in range(0, len(_flags), 2)] if _flags else []
        _lower = _w_orig.strip().islower()
        if _lower:
            dic_entries.append((_w, _fs))

# proposal bentukan morfologis: kata -> jumlah aturan klitik di rantai afiksnya
proposals = {}
for _w, _fs in dic_entries:
    frontier = [(_w, tuple(_fs), 0)]
    seen = set()
    depth = 0
    while frontier and depth < 6:
        nxt = []
        for word, flags, nk in frontier:
            key = (word, flags)
            if key in seen:
                continue
            seen.add(key)
            for fl in flags:
                for rtype in ("SFX", "PFX"):
                    for rule in rules[rtype].get(fl, []):
                        strip, affix = rule["strip"], rule["affix"]
                        if rtype == "SFX":
                            if strip and not word.endswith(strip):
                                continue
                            if not _cond_re(rule["cond"], True).match(word):
                                continue
                            baru = word[: len(word) - len(strip)] + affix
                        else:
                            if strip and not word.startswith(strip):
                                continue
                            if not _cond_re(rule["cond"], False).match(word):
                                continue
                            baru = affix + word[len(strip):]
                        if not re.fullmatch(r"[a-z]{2,}", baru):
                            continue
                        if baru not in proposals:
                            proposals[baru] = nk + (1 if rule["klitik"] else 0)
                            if rule["cont"]:
                                nxt.append((baru, tuple(rule["cont"]), proposals[baru]))
        frontier = nxt
        depth += 1
print("proposal ekspansi hunspell:", len(proposals))

korpus = set()
for l in open("id_full.txt", encoding="utf-8"):
    w = l.split(" ", 1)[0].strip().lower()
    if re.fullmatch(r"[a-z]{2,}", w):
        korpus.add(w)
print("korpus OpenSubtitles (id_full) unik:", len(korpus))

from spylls.hunspell import Dictionary
hunspell = Dictionary.from_files("id_ID")


def _valid(kata_list):
    return [w for w in kata_list if hunspell.lookup(w)]


A6 = sorted(v6_ext - base120)
assert len(A6) == 5464, f"tier A {len(A6)} != 5464"
print("tahap 5 / A — sisa entri KBBI v6:", len(A6))

C_pool = sorted(w for w, nk in proposals.items() if nk == 0)
C_pool = sorted(set(C_pool) - base120 - set(A6))
Cv = sorted(_valid(C_pool))
assert len(Cv) == 1902, f"tier C {len(Cv)} != 1902"
print("tahap 5 / C — bentukan morfologis murni (tanpa klitik):", len(Cv))

D_pool = sorted((korpus - base120) - set(A6) - set(Cv))
Dv = sorted(_valid(D_pool))
assert len(Dv) == 11068, f"tier D {len(Dv)} != 11068"
print("tahap 5 / D — kata ber-bukti korpus + valid:", len(Dv))

terpakai = base120 | set(A6) | set(Cv) | set(Dv)
E_pool = sorted(w for w, nk in proposals.items()
                if 0 < nk <= 1 and not w.endswith(PARTIKEL_AKHIRAN)
                and w not in terpakai)
Ev = sorted(_valid(E_pool))
print("tahap 5 / E — bentukan <=1 klitik tanpa partikel:", len(Ev))

F_pool = sorted(w for w in proposals
                if w not in terpakai and w not in set(Ev))
F1 = sorted(w for w in F_pool if not w.endswith(KLITIK_GANDA_AKHIRAN))
F1 = sorted(_valid(F1))
print("tahap 5 / F1 — bentukan partikel tunggal:", len(F1))

F2_pool = sorted(set(F_pool) - set(F1))
F2v = sorted(_valid(F2_pool))
print("tahap 5 / F2 — sisa bentukan valid:", len(F2v))

ambul = len(A6) + len(Cv) + len(Dv) + len(Ev) + len(F1)
sisa = TOTAL - len(base120) - ambul
assert sisa >= 0, f"kebutuhan kata negatif: {sisa}"
assert sisa == 2757, f"sisa lapisan F2 {sisa} != 2757"
assert len(F2v) >= sisa, f"kandidat F2 {len(F2v)} kurang dari {sisa}"
supp_F2 = sorted(random.Random(SEED).sample(F2v, sisa))
print(f"tahap 5 / F2 — diambil {sisa} dari {len(F2v)} (seed {SEED})")

supp6 = sorted(set(A6) | set(Cv) | set(Dv) | set(Ev) | set(F1) | set(supp_F2))
assert len(supp6) == 30000, f"tahap 5 total {len(supp6)} != 30000"
assert not (set(supp6) & base120), "tahap 5 ada kata yang sudah ada di dataset"
print("contoh 30 kata baru:", supp6[:30])

# ---------- 8. total 150.000 ----------
total = sorted(set(base120) | set(supp6))
assert len(total) == TOTAL, f"total {len(total)} != {TOTAL}"
assert len(set(total)) == TOTAL
assert total == sorted(total)
for w in total:
    assert re.fullmatch(r"[a-z]{2,}", w), f"kata tidak valid: {w!r}"  # tanpa spasi & simbol
print("TOTAL:", len(total), "| pertama:", total[0], "| terakhir:", total[-1])

# ---------- 9. KBBI.luau ----------
header = '''--[[
\tKBBI - Kumpulan Kata Bahasa Indonesia
\t=====================================================================
\tJumlah kata : 150.000 kata bahasa Indonesia (semua kata tanpa spasi)
\tFormat      : ModuleScript Luau (Roblox Studio)
\tSumber data : data/kata-dasar.txt proyek Sastrawi (lisensi MIT)
\t              https://github.com/sastrawi/sastrawi
\tPelengkap   : KBBI v6.1.0 wordlist
\t              https://github.com/aryakdaniswara/kbbi-v6-wordlist
\t              + bentukan morfologis tervalidasi kamus ejaan hunspell
\t                id_ID v2 (LibreOffice Dictionaries) + korpus
\t                OpenSubtitles (FrequencyWords)
\tVersi lain  : KBBI.json dan KBBI.txt berisi set kata yang sama
\tLisensi     : MIT

\tCara pakai di Roblox Studio:
\t  1. Buat ModuleScript (disarankan di ReplicatedStorage), beri nama KBBI.
\t  2. Salin seluruh isi file ini ke dalam ModuleScript tersebut.
\t  3. Panggil dari Script / LocalScript lain:

\t        local KBBI = require(game.ReplicatedStorage.KBBI)

\t        print(KBBI.JumlahKata)              --> 150000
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

# ---------- 10. KBBI.txt ----------
with open("KBBI.txt", "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(total) + "\n")

# ---------- 11. KBBI.json (metadata + array) ----------
data = {
    "nama": "KBBI - Dataset Kata Bahasa Indonesia",
    "deskripsi": "150.000 kata bahasa Indonesia (non-resmi), untuk game Roblox, edukasi, dan aplikasi kata",
    "sumber": "data/kata-dasar.txt proyek Sastrawi (lisensi MIT) + pelengkap KBBI v6.1.0 wordlist + bentukan morfologis tervalidasi hunspell id_ID + kata ber-bukti korpus OpenSubtitles",
    "sumber_url": "https://github.com/sastrawi/sastrawi",
    "sumber_tambahan": "120.404 kata pelengkap KBBI v6.1.0 (404 versi 2.0 + 20.000 versi 3.0 + 50.000 versi 4.0 + 20.000 versi 5.0 + 30.000 versi 6.0: sisa entri KBBI v6, bentukan morfologis tervalidasi kamus ejaan hunspell id_ID v2, dan kata ber-bukti korpus OpenSubtitles), repo kbbi-v6-wordlist",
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

# ---------- 12. README.md ----------
with open("README.md", "w", encoding="utf-8", newline="\n") as f:
    f.write(README_CONTENT)
print("README.md ditulis")

# ---------- 13. verifikasi sha256 terhadap konstanta ----------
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
print(f"tanpa spasi di seluruh {len(total)} kata:", all(" " not in w for w in total))
if gagal or not ok:
    sys.exit("ERROR: verifikasi gagal, tidak ada commit yang dibuat")
commit_dan_push()
print("SELESAI: dataset 150.000 kata valid")
