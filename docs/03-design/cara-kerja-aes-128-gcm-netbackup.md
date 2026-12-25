# Cara Kerja AES-128-GCM pada NetBackup

Dokumen ini memuat tiga pembahasan yang diverifikasi terhadap kode sumber:

1. **Bagian A**: Asal kunci dan struktur objek S3 (acuan subbab 3.3.4).
2. **Bagian B**: Proses enkripsi AES-128-GCM pada proses backup (acuan subbab 3.3.5), termasuk rumus, penjelasan setiap komponen pada Gambar 3.4, aliran data per blok, dan contoh perhitungan.
3. **Bagian C**: Proses dekripsi AES-128-GCM pada proses restore/unduh dan verifikasi backup, termasuk verifikasi tag, pemulihan plaintext, dekompresi, cabang kegagalan, dan gerbang hash kedua.

Kode acuan utama:

| Berkas | Fungsi |
|---|---|
| `backend/app/crypto/payload_crypto.py` | `_resolve_master_key`, `derive_file_key`, `encrypt_payload_aes128`, `decrypt_payload_aes128` |
| `backend/app/services/s3_service.py` | `put_config_object` (enkripsi saat upload), `get_config_object` (dekripsi saat unduh), `get_encryption_dek` (jalur historis) |
| `backend/app/crypto/vault_crypto.py` | `encrypt_secret` dan `decrypt_secret` (format `NBV1`, kunci dari `APP_SECRET`) |
| `backend/app/services/storage_repository_service.py` | pembuatan, Unlock, dan rotasi password repositori |

---

# BAGIAN A. Asal Kunci dan Struktur Objek S3

## A.1 Teks yang dinilai (draf subbab 3.3.4)

> S3Service membaca master_key_encrypted dari tabel storage_repositories untuk repositori aktif. APP_SECRET dari konfigurasi server digunakan untuk membuka nilai tersebut dan memperoleh master_password. Modul payload_crypto.py menormalkan bahan kunci menjadi K_master sepanjang 16 byte. Untuk bahan kunci berupa frasa sandi, K_master dibentuk dari 16 byte pertama hasil SHA-256 atas frasa tersebut. Bahan kunci heksadesimal 32 karakter dinormalkan dengan dekode menjadi 16 byte. Pada pengujian modul secara terisolasi, bahan kunci diperoleh dari BACKUP_MASTER_KEY. Pembentukan kunci berlangsung di server, di luar bucket penyimpanan.
>
> Setiap proses enkripsi membangkitkan salt 16 byte dan IV 12 byte dengan generator bilangan acak kriptografis. Salt dan K_master diproses memakai PBKDF2-HMAC-SHA256 sebanyak 100.000 iterasi dengan keluaran 16 byte. Hasilnya menjadi K_file, yaitu kunci 128 bit yang digunakan untuk file tersebut. IV menjadi nilai awal penghitung pada GCM. Objek baru memakai kunci dari master_password repositori. repo_manifest.enc digunakan sebagai penanda inisialisasi dan untuk memeriksa Master Password saat Unlock. Jalur pembacaan arsip historis dapat menggunakan manifest lama sesuai format arsip yang dikenali.
>
> K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100000, 16)
>
> Tanda ‖ berarti penggabungan byte. Salt dan IV disimpan bersama objek agar NetBackup dapat membentuk kembali kunci file dan nilai penghitung saat dekripsi. K_master dan K_file digunakan pada server selama pemrosesan. Aplikasi ini menggunakan AAD = None, sehingga tidak ada data tambahan yang diberikan ke fungsi autentikasi. Panjang ciphertext sama dengan panjang hasil kompresi. Ukuran paket S3 adalah ukuran tersebut ditambah 44 byte.

**Kesimpulan:** teks pada dasarnya benar dan sesuai kode. Satu klaim terlalu sempit (jalur historis), satu klaim kurang lengkap (normalisasi hex), dan ada informasi penting yang belum tertulis (jalur plaintext lama dan rotasi password).

## A.2 Rantai kunci menurut kode

```
APP_SECRET (.env)
   │  decrypt_secret()  → PBKDF2-HMAC-SHA256 100.000 putaran + AES-128-GCM (NBV1)
   ▼
master_password  ← dari storage_repositories.master_key_encrypted
   │  _resolve_master_key()
   ▼
K_master (16 byte)
   │  PBKDF2-HMAC-SHA256(K_master, Salt, 100000, 16)
   ▼
K_file (16 byte, unik per berkas)
   │  AESGCM(K_file).encrypt(IV, P_comp, None)
   ▼
Salt(16) ‖ IV(12) ‖ Ciphertext(M) ‖ Tag(16)   →  Ceph RGW
```

## A.3 Klaim yang terbukti benar

| Klaim | Bukti di kode |
|---|---|
| `S3Service` membaca `master_key_encrypted` repositori aktif | `s3_service.py:193` (upload), `s3_service.py:327` (unduh) |
| `APP_SECRET` membuka nilai itu menjadi `master_password` | `decrypt_secret(repo.master_key_encrypted)` di `s3_service.py:209`; `decrypt_secret` memakai `settings.app_secret` (`vault_crypto.py:99`) |
| Bahan kunci berupa frasa sandi: K_master = 16 byte pertama SHA-256 | `payload_crypto.py:75` |
| Hex 32 karakter didekode menjadi 16 byte | `payload_crypto.py:65-67` |
| `BACKUP_MASTER_KEY` hanya untuk pengujian terisolasi | `settings.backup_master_key` hanya dipakai di `benchmark_crypto_test.py` dan sebagai fallback saat key kosong |
| Salt 16 B dan IV 12 B dari `os.urandom` | `payload_crypto.py:122` dan `:124` |
| K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100000, 16) | `payload_crypto.py:81-90` (`derive_file_key`) |
| AAD = None, tag 16 byte di akhir, overhead 44 byte | `payload_crypto.py:128` dan `:200` |
| Susunan paket: Salt byte 0–15, IV 16–27, ciphertext, tag | `ENVELOPE_HEADER_SIZE = 28` |
| Kunci dibentuk di server, tidak ada di bucket | Kunci tidak pernah ditulis ke S3 |

## A.4 Koreksi dan penambahan

### 1. Normalisasi bahan kunci belum lengkap

`_resolve_master_key` (`payload_crypto.py:41-77`) memiliki empat jalur:

| Bahan kunci | Hasil K_master |
|---|---|
| bytes tepat 16 byte | dipakai langsung |
| bytes dengan panjang lain | `SHA-256(bytes)[0..15]` |
| string hex 32 karakter | `bytes.fromhex(k)` (16 byte) |
| string hex 64 karakter | `bytes.fromhex(k)[0..15]` |
| string lain (frasa sandi) | `SHA-256(UTF-8(k))[0..15]` |

`master_password` adalah teks bebas, sehingga **jalur yang hampir selalu terpakai adalah jalur frasa sandi (SHA-256)**. Jalur hex hanya terpakai bila password kebetulan berupa 32 karakter heksadesimal valid. Pada naskah, jalur frasa sandi ditulis sebagai jalur utama dan jalur hex sebagai kasus khusus.

### 2. Jalur pembacaan arsip historis kurang tepat

Urutan dekripsi pada `s3_service.py:341-355`:

1. **Jalur utama:** `decrypt_payload_aes128(raw, master_password)`.
2. **Jalur cadangan:** jika gagal (`IntegrityVerificationError` atau `DecryptionError`), sistem mencoba DEK yang tertanam di `repo_manifest.enc` lewat `get_encryption_dek`.
3. **Jalur plaintext lama:** jika masih gagal, objek dikembalikan apa adanya hanya bila `_is_positively_identified_legacy(s3_key, raw)` bernilai benar (arsip sebelum enkripsi diterapkan).
4. **Selain itu:** ditolak (*fail-closed*) dengan `S3ServiceError`.

Kalimat "dapat menggunakan manifest lama sesuai format arsip yang dikenali" kurang tepat. Yang digunakan pada jalur 2 adalah **DEK yang tertanam di manifest**, dan jalur 3 (plaintext lama) belum disebut.

### 3. Peran `repo_manifest.enc` lebih luas

`verify_and_read_repo_manifest(manifest_bytes, master_password)` dipakai saat pembuatan repositori (`storage_repository_service.py:200`), Unlock (`:300`), dan rotasi password (`:913`). Pada rotasi password, `master_key_encrypted` diganti dengan password baru (`:957`), sedangkan objek lama tetap dapat dibaca lewat jalur DEK manifest. Hubungan manifest dengan arsip historis dengan demikian lebih luas daripada kalimat pada draf.

### 4. Konsistensi redaksi

"Salt digabungkan dengan K_master" sebaiknya ditulis "K_master digabungkan dengan salt", sesuai urutan konkatenasi `K_master ‖ Salt` pada rumus.

## A.5 Redaksi usulan

Paragraf pertama:

> S3Service membaca `master_key_encrypted` dari tabel `storage_repositories` untuk repositori aktif. Nilai tersebut dibuka dengan `APP_SECRET` sehingga diperoleh `master_password`. Modul `payload_crypto.py` menormalkan bahan kunci menjadi K_master sepanjang 16 byte: bahan berupa frasa sandi diambil dari 16 byte pertama hasil SHA-256, sedangkan bahan heksadesimal 32 karakter didekode langsung menjadi 16 byte. Pada pengujian modul terisolasi, bahan kunci berasal dari `BACKUP_MASTER_KEY`.

Pengganti paragraf jalur historis:

> Pembacaan objek menggunakan `master_password` repositori. Jika dekripsi gagal, sistem mencoba DEK yang tersimpan dalam `repo_manifest.enc` untuk arsip lama. Objek yang berformat teks biasa hanya dikembalikan bila teridentifikasi sebagai arsip sebelum enkripsi diterapkan. Selain itu, pembacaan ditolak.

## A.6 Inkonsistensi pada dokumen dan kode lain

| Lokasi | Isi yang tidak sesuai kode produksi |
|---|---|
| `payload_crypto.py` baris 8 dan 97 (docstring) | K_master disebut dimuat dari `settings.backup_master_key (.env)`; pada produksi berasal dari `master_password` |
| `enkripsi-backup-s3.md` diagram sekuens Alur 1 (langkah 4–5) | Worker disebut membuka `repo_manifest.enc` untuk mengambil DEK sebagai K_master; kode produksi memakai `master_password` dari DB |
| `enkripsi-backup-s3.md` tabel Titik 3 | Menyebut `Master Key / DEK` |
| `rumus-perhitungan-enkripsi-s3.md` bagian 4.1 | Menyebut sumber "DEK repositori atau `.env`" |

Jika naskah mengutip dokumen-dokumen ini, penguji dapat menemukan dua versi sumber kunci. Dokumen tersebut sebaiknya diselaraskan.

---

# BAGIAN B. Proses Enkripsi AES-128-GCM pada Backup

## B.1 Urutan proses pada kode

Fungsi `encrypt_payload_aes128` (`payload_crypto.py:88-148`) dipanggil dari `S3Service.put_config_object` (`s3_service.py:216`).

| No | Langkah | Baris kode |
|---|---|---|
| 1 | Normalisasi bahan kunci menjadi `K_master` 16 byte | `_resolve_master_key`, baris 108 |
| 2 | `P_comp = zlib.compress(raw_bytes, level=6)` | baris 121 (variabel `compressed_bytes`) |
| 3 | `Salt = os.urandom(16)` | baris 122 |
| 4 | `K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100000, 16)` | baris 128 |
| 5 | `IV = os.urandom(12)` | baris 124 |
| 6 | `AESGCM(K_file).encrypt(IV, P_comp, None)` menghasilkan `Ciphertext ‖ Tag` | baris 126–128 |
| 7 | Catat `SEC_PAYLOAD_ENCRYPT_SUCCESS` | baris 130 |
| 8 | Kembalikan `Salt ‖ IV ‖ Ciphertext ‖ Tag` | baris 138 |

Hanya langkah 6 yang merupakan AES-GCM. Langkah 1 sampai 5 adalah persiapan masukan, dan langkah 8 hanya menyusun format paket.

## B.2 Masukan dan keluaran AES-GCM

| Masukan | Nilai | Asal |
|---|---|---|
| Kunci | `K_file` (16 B) | `PBKDF2-HMAC-SHA256(K_master, Salt, 100000, 16)` |
| IV | 12 B acak | `os.urandom(12)` |
| Plaintext | `P_comp`, M byte, dipecah menjadi blok P₁ … P_N berukuran 16 byte | hasil `zlib.compress` |
| AAD | kosong (`None`) | argumen ketiga |

| Keluaran | Panjang |
|---|---|
| Ciphertext C | M byte, sama dengan `P_comp` |
| Tag T | 16 byte |

Jumlah blok data adalah `N = ⌈M / 16⌉`. Pustaka mengembalikan `C ‖ T` dalam satu nilai, lalu fungsi aplikasi menambahkan `Salt ‖ IV` di depannya.

## B.3 Pertanyaan: mengapa gambar memuat `P_comp` dan `nonce`?

Pertanyaan: pada proses ini hanya ada K_file, Salt, IV, dan Ciphertext, mengapa gambar memuat `P_comp` dan `nonce`?

**`P_comp` adalah masukan wajib.** Ciphertext adalah keluaran enkripsi, bukan masukan. Enkripsi membutuhkan data yang dienkripsi (plaintext). Pada sistem ini plaintext GCM bukan `raw_bytes`, melainkan hasil kompresi zlib. Itu sebabnya gambar menulis `P_comp` dan `P₁ … P_N`. Pada `payload_crypto.py:128`, argumen kedua `encrypt` adalah `compressed_bytes`, dan docstring (baris 98) menamainya `P_comp`.

**Salt bukan masukan GCM.** Salt hanya masuk ke derivasi `K_file` (langkah 4) dan disimpan di paket agar `K_file` dapat dibentuk ulang saat dekripsi. Gambar benar tidak menampilkan salt di dalam kotak subproses.

**`nonce` tidak tertulis di gambar.** Teks masukan gambar adalah "K_file (16 B), IV (12 B), P_comp, AAD = None". Kata *nonce* hanya muncul sebagai nama parameter pustaka `cryptography`: `AESGCM.encrypt(nonce, data, associated_data)`. Nonce dan IV adalah nilai yang sama. NIST SP 800-38D menyebutnya IV, dan `payload_crypto.py` menamainya `iv`. Jika naskah menyebut keduanya, tulis "IV (disebut *nonce* pada dokumentasi pustaka)" agar tidak terbaca sebagai dua nilai berbeda.

## B.4 Penilaian terhadap draf subbab 3.3.5

### Teks yang dinilai

> Gambar 3.4 mengikuti fungsi encrypt_payload_aes128 sejak pemeriksaan bahan kunci hingga pembentukan paket yang siap diunggah.
>
> Fungsi menerima dua masukan, yaitu bahan kunci dan byte asli konfigurasi (raw_bytes). Dalam alur aplikasi, S3Service membuka master_key_encrypted dengan APP_SECRET untuk memperoleh master_password. Dalam pengujian modul secara terisolasi, bahan kunci berasal dari BACKUP_MASTER_KEY. Bahan kunci dinormalkan menjadi K_master sepanjang 16 byte sesuai Subbab 3.3.4. Jika bahan kunci kosong atau tidak dapat digunakan, fungsi menghentikan proses dengan EncryptionError sebelum memproses file.
>
> Setelah bahan kunci valid, fungsi mengompresi raw_bytes menggunakan zlib.compress(raw_bytes, level=6). Hasilnya disebut P_comp. Fungsi membangkitkan salt acak 16 byte dan menghitung K_file menggunakan PBKDF2-HMAC-SHA256 dari K_master dan salt dengan 100.000 iterasi dan keluaran 16 byte. Fungsi kemudian membangkitkan IV acak 12 byte dan menyerahkan P_comp secara utuh ke AESGCM(K_file).encrypt(IV, P_comp, None). Argumen None menunjukkan bahwa aplikasi tidak menyertakan data autentikasi tambahan atau AAD.
>
> Kotak subproses pada Gambar 3.4 menjelaskan operasi GCM menurut Dworkin (2007). Dengan IV 12 byte, Counter 0 atau J₀ dibentuk dari gabungan IV dan 0x00000001. Operasi inc₃₂ menambah nilai pada 32 bit paling kanan untuk membentuk Counter 1 hingga Counter N. AES-128 mengenkripsi setiap penghitung tersebut dengan K_file. Hasil enkripsi Counter i kemudian di-XOR dengan blok Pᵢ dari P_comp untuk menghasilkan blok ciphertext Cᵢ. Untuk blok terakhir yang lebih pendek dari 16 byte, operasi XOR menggunakan aliran kunci sepanjang sisa data. Gambar menampilkan empat blok pertama dan pola yang sama berlanjut hingga blok ke-N.
>
> Jalur GHASH pada gambar membentuk subkunci H dari hasil enkripsi blok nol 128 bit. GHASH memproses blok ciphertext secara berantai menggunakan operasi XOR dan perkalian dengan H. Jika blok terakhir parsial, nol ditambahkan hanya untuk perhitungan GHASH. Blok terakhir dalam perhitungan GHASH memuat panjang AAD dan ciphertext dalam bit. Pada gambar, blok ini ditulis sebagai 0 ‖ len(C) karena panjang AAD adalah nol. Hasil GHASH di-XOR dengan hasil enkripsi Counter 0 untuk memperoleh tag GCM 16 byte. Seluruh operasi di dalam kotak subproses dikerjakan oleh pustaka AESGCM.
>
> Fungsi aplikasi menggabungkan salt 16 byte, IV 12 byte, ciphertext, dan tag 16 byte menjadi paket biner S3. Panjang ciphertext sama dengan panjang P_comp, sehingga salt, IV, dan tag menambah ukuran tetap 44 byte. Fungsi mencatat SEC_PAYLOAD_ENCRYPT_SUCCESS dan menyerahkan paket kepada S3Service untuk diunggah ke Ceph RGW.

### Hasil penilaian: sudah benar

| Butir | Status |
|---|---|
| Bahan kunci kosong → `EncryptionError` | Benar. `_resolve_master_key` menimbulkan `SecurityError`, lalu fungsi membungkusnya menjadi `EncryptionError` dan mencatat `SEC_PAYLOAD_ENCRYPT_FAILED` (`payload_crypto.py:109-118`) |
| Counter 0 = IV ‖ 0x00000001, `inc₃₂`, XOR per blok | Sesuai NIST SP 800-38D. Counter 0 hanya dipakai untuk tag, blok data dimulai dari Counter 1 |
| Blok terakhir parsial: keystream dipotong; GHASH memakai nol pelengkap | Benar |
| Blok panjang `0 ‖ len(C)` karena AAD nol | Benar |
| Ciphertext sama panjang dengan `P_comp`, overhead 44 byte | Benar |
| Seluruh operasi subproses dikerjakan pustaka `AESGCM` | Benar |

### Hal yang sebaiknya ditambahkan

1. **Pemecahan `P_comp`:** satu kalimat "P_comp dipecah menjadi blok P₁ … P_N berukuran 16 byte".
2. **Jalur gagal:** kegagalan di dalam blok `try` (`payload_crypto.py:139-148`) juga mencatat `SEC_PAYLOAD_ENCRYPT_FAILED` dan menimbulkan `EncryptionError`. Draf hanya menyebut kegagalan bahan kunci.
3. **Hubungan K_file dan IV:** `K_file` berbeda untuk setiap file karena salt acak, dan IV juga acak. Pasangan (kunci, IV) dengan demikian tidak berulang antar-file. Ini alasan keamanan pemakaian IV acak 96 bit dan cocok untuk tujuan topik Security.
4. **Subkunci H:** tulis "H = AES-128 dengan K_file atas blok nol 128 bit", agar kuncinya jelas.
5. **Keluaran pustaka:** `AESGCM.encrypt` mengembalikan `Ciphertext ‖ Tag` dalam satu nilai. Fungsi aplikasi menambahkan `Salt ‖ IV` di depannya.
6. **Catatan penamaan:** sebutkan bahwa IV dikenal sebagai *nonce* pada dokumentasi pustaka (butir B.3).

### Penyesuaian pada gambar

- Beri keterangan "IV = nonce pada pustaka" pada kotak masukan.
- Tambahkan di luar kotak subproses langkah sebelumnya (kompresi, salt, K_file), jika belum ada, agar asal `P_comp` dan `K_file` terlihat.

## B.5 Rumus yang digunakan

Notasi: `‖` penggabungan byte, `⊕` XOR, `•` perkalian di GF(2¹²⁸).

**a. Kunci file (di luar GCM)**

```
K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100000, 16)
```

PBKDF2-HMAC-SHA256 mengulang HMAC-SHA256 sebanyak 100.000 iterasi dan menghasilkan keluaran sepanjang 16 byte (`dkLen = 16`) yang dipakai sebagai kunci AES-128. Salt yang berubah menghasilkan `K_file` yang berbeda dari `K_master` yang sama, dan pengulangan 100.000 iterasi memperlambat setiap percobaan menebak `master_password`.

**b. Counter awal**

```
J₀ = IV ‖ 0x00000001        (96 + 32 = 128 bit)
```

**c. Counter data**

```
inc₃₂(X) = MSB₉₆(X) ‖ ((int(LSB₃₂(X)) + 1) mod 2³²)
CBᵢ      = inc₃₂ⁱ(J₀),   i = 1 … N,   N = ⌈M / 16⌉
```

**d. Ciphertext (mode Counter)**

```
Cᵢ = Pᵢ ⊕ E_K(CBᵢ),                  i = 1 … N−1
Cₙ = Pₙ ⊕ MSB_b(E_K(CBₙ)),           blok terakhir b byte (b ≤ 16)
```

**e. Subkunci GHASH**

```
H = E_K(0¹²⁸)
```

**f. GHASH (AAD kosong)**

```
X  = C ‖ 0ᵘ ‖ [0]₆₄ ‖ [|C| dalam bit]₆₄
Y₀ = 0¹²⁸
Yᵢ = (Yᵢ₋₁ ⊕ Xᵢ) • H,     i = 1 … m,   m = N + 1
R(x) = x¹²⁸ + x⁷ + x² + x + 1   (polinomial reduksi)
```

**g. Tag**

```
T = GHASH_H(C) ⊕ E_K(J₀)            (16 byte)
```

**h. Ukuran paket**

```
|Paket| = 16 + 12 + M + 16 = M + 44 byte
```

## B.6 Penjelasan rinci tiap langkah

### 1. Counter 0

`Counter 0 = J₀ = IV ‖ 0x00000001`, panjang 128 bit.

- 12 byte pertama adalah IV, 4 byte terakhir adalah penghitung 32 bit bernilai 1.
- Counter 0 **tidak dipakai untuk mengenkripsi data**. Hasil enkripsinya, `E_K(J₀)`, hanya dipakai pada langkah akhir untuk membentuk tag.
- IV acak dan berbeda tiap file, sehingga `J₀` juga berbeda tiap file.

### 2. Counter 1 sampai Counter N (`inc₃₂`)

- Fungsi `inc₃₂` hanya menambah 1 pada 32 bit paling kanan. 96 bit IV tidak berubah.
- Nilai penghitung data dimulai dari 2: Counter 1 = `IV ‖ 0x00000002`, Counter 2 = `IV ‖ 0x00000003`, dan seterusnya.
- Nilai 1 sudah dipakai Counter 0, sehingga **tidak ada nilai counter yang dipakai ganda** antara pengacakan data dan penutupan tag.
- Setiap blok punya counter sendiri, sehingga blok-blok ini dapat dihitung tanpa menunggu blok sebelumnya.

### 3. Kotak E_K: AES-128 dengan K_file

`E_K` adalah fungsi AES-128 yang **hanya menjalankan arah enkripsi**. Masukannya satu blok 128 bit, kuncinya `K_file`, keluarannya satu blok 128 bit.

- **Ekspansi kunci** (sekali per K_file): kunci 16 byte diperluas menjadi 11 kunci putaran (*round key*) berukuran 16 byte.
- **State:** 16 byte masukan disusun sebagai matriks 4×4 byte.

| Tahap | Operasi |
|---|---|
| Awal | `AddRoundKey` dengan round key 0 |
| Putaran 1–9 | `SubBytes` → `ShiftRows` → `MixColumns` → `AddRoundKey` |
| Putaran 10 | `SubBytes` → `ShiftRows` → `AddRoundKey` (tanpa `MixColumns`) |

| Operasi | Fungsi |
|---|---|
| `SubBytes` | Setiap byte diganti lewat tabel S-box (invers di GF(2⁸) dan transformasi affine). Menghasilkan sifat non-linear. |
| `ShiftRows` | Baris ke-r digeser ke kiri r byte. Menyebarkan byte antar-kolom. |
| `MixColumns` | Setiap kolom dikalikan matriks tetap di GF(2⁸) dengan polinomial `x⁸ + x⁴ + x³ + x + 1`. Menyebarkan pengaruh satu byte ke seluruh kolom. |
| `AddRoundKey` | State di-XOR dengan round key putaran tersebut. Memasukkan kunci ke proses. |

Dalam satu enkripsi file, `E_K` dipanggil sebanyak **N + 2** kali:

- 1 kali untuk `H = E_K(0¹²⁸)`.
- 1 kali untuk `E_K(J₀)`.
- N kali untuk `E_K(CB₁) … E_K(CB_N)`.

Keluaran `E_K(CBᵢ)` berupa 16 byte yang tampak acak (keystream). Pada dekripsi pun yang dipakai tetap `E_K` arah enkripsi, tanpa fungsi AES invers.

### 4. XOR dengan P menghasilkan ciphertext

- XOR dilakukan bit demi bit antara 16 byte `Pᵢ` dan 16 byte keystream.
- Blok terakhir yang lebih pendek hanya di-XOR dengan b byte pertama keystream. Karena itu **tidak ada padding** dan `|C| = M`.
- XOR bersifat simetris: `Cᵢ ⊕ E_K(CBᵢ) = Pᵢ`. Dekripsi memakai keystream yang sama.
- Jika kunci atau IV berbeda, keystream berbeda sehingga plaintext tidak dapat dipulihkan.

### 5. Subkunci H

`H = E_K(0¹²⁸)`. Blok 16 byte bernilai nol dienkripsi dengan `K_file`. Hasilnya menjadi pengali tetap pada GHASH dan hanya bergantung pada `K_file`.

### 6. GHASH: rantai mult_H di GF(2¹²⁸)

**Masukan** (AAD kosong, tidak ada blok AAD):

- `0ᵘ` adalah nol pelengkap agar C menjadi kelipatan 128 bit. Nol ini hanya ada dalam perhitungan GHASH dan tidak disimpan ke paket.
- `[0]₆₄ ‖ [|C|]₆₄` adalah blok panjang (`0 ‖ len(C)` pada gambar). 64 bit pertama adalah panjang AAD (0 bit).
- Jumlah blok `m = N + 1`.

**Rantai perhitungan:** pada gambar, Y₁ = C₁•H; hasil di-XOR dengan C₂ lalu dikali H menjadi Y₂; dan seterusnya. Blok panjang ikut di-XOR sebelum perkalian terakhir.

**Perkalian `•`:**

- Setiap blok 128 bit dipandang sebagai polinomial berderajat paling tinggi 127 dengan koefisien 0 atau 1.
- Dua polinomial dikalikan, lalu hasilnya direduksi modulo `R(x)`.
- GCM memakai urutan bit khusus: bit paling kiri adalah koefisien x⁰.
- Perkalian berantai ini membuat perubahan satu bit pada blok mana pun mengubah seluruh nilai `Yₘ`.

### 7. Tag

`T = GHASH_H(C) ⊕ E_K(J₀)`, 16 byte penuh.

- Hasil `Yₘ` di-XOR dengan `E_K(J₀)` dari langkah 1.
- Pihak tanpa `K_file` tidak dapat menghitung `E_K(J₀)` dan `H`, sehingga tidak dapat membuat tag yang valid.
- Saat dekripsi, tag dihitung ulang dan dibandingkan dengan tag tersimpan. Jika berbeda, `AESGCM.decrypt` menimbulkan `InvalidTag` dan tidak ada plaintext yang dikembalikan.

### 8. Hasil akhir

```
Paket S3 = Salt(16) ‖ IV(12) ‖ C(M) ‖ T(16),    ukuran = M + 44 byte
```

Salt dan IV disimpan bersama paket karena keduanya diperlukan untuk membentuk ulang `K_file` dan `J₀`. Salt tidak ikut masuk ke operasi GCM, hanya dipakai untuk menurunkan `K_file`.

## B.7 Alur aliran data enkripsi AES-GCM (dari Counter 1 hingga paket S3)

Bagian ini menelusuri setiap nilai antara pada Gambar 3.4: dibuat dari apa, dipakai di mana, dan disimpan atau dibuang. Dua jalur berjalan dari masukan yang sama: **jalur kerahasiaan** (counter → E_K → XOR → ciphertext) dan **jalur autentikasi** (ciphertext → GHASH → tag).

### B.7.1 Nilai yang tersedia sebelum blok pertama diproses

| Nilai | Dibentuk dari | Dipakai pada | Nasib |
|---|---|---|---|
| `K_file` | `PBKDF2-HMAC-SHA256(K_master, Salt, 100000, 16)` | semua panggilan `E_K` | variabel lokal, tidak ditulis ke S3 maupun DB |
| `J₀` (Counter 0) | `IV ‖ 0x00000001` | menghasilkan `E_K(J₀)` dan menjadi dasar `inc₃₂` | dihitung sekali |
| `E_K(J₀)` | `E_K` atas `J₀` | hanya langkah akhir (tag) | **ditahan** sampai langkah terakhir |
| `H` | `E_K(0¹²⁸)` | semua perkalian `mult_H` | **ditahan** sampai GHASH selesai |
| `P₁ … P_N` | `P_comp` dipecah per 16 byte | XOR pada jalur kerahasiaan | tidak ikut GHASH |

`E_K(J₀)` tidak masuk ke jalur data. Nilai ini menunggu di sisi kiri gambar (garis panjang berlabel "E_K(Counter 0)") dan baru dipakai pada XOR terakhir.

### B.7.2 Penelusuran blok 1: apa yang terjadi setelah Counter 1

Berikut perjalanan satu blok. Blok-blok lain mengikuti pola yang sama dengan indeks berbeda.

| Langkah | Operasi | Masukan | Keluaran | Dikirim ke |
|---|---|---|---|---|
| 1 | `inc₃₂(J₀)` | `J₀` | `CB₁ = IV ‖ 0x00000002` | kotak `E_K` blok 1, dan masukan `inc₃₂` berikutnya |
| 2 | `E_K(CB₁)` | `CB₁`, `K_file` | keystream `S₁` (16 byte) | satu-satunya tujuan: XOR dengan P₁ |
| 3 | `P₁ ⊕ S₁` | `P₁`, `S₁` | **`C₁`** (16 byte) | tiga tujuan (lihat langkah 4) |
| 4a | penempatan | `C₁` | posisi ke-1 pada `C = C₁ ‖ C₂ ‖ … ‖ C_N` | keluaran ciphertext |
| 4b | pengumpanan ke GHASH | `C₁` sebagai `X₁` | `Y₁ = (Y₀ ⊕ C₁) • H = C₁ • H` | langkah 5 |
| 5 | penerusan rantai | `Y₁` | `Y₁` | di-XOR dengan `C₂` pada blok 2 |

Hal yang perlu diperhatikan:

- **Counter 1 sendiri tidak disimpan.** `CB₁` hanya menjadi masukan `E_K` blok 1 dan masukan `inc₃₂` untuk membentuk `CB₂`. Nilainya dapat dibentuk ulang dari IV, sehingga tidak ada kebutuhan menyimpannya.
- **Keystream `S₁` dibuang setelah XOR.** Nilai ini tidak masuk ke paket S3 dan tidak masuk ke GHASH. Yang keluar dari XOR hanya `C₁`.
- **`P₁` tidak masuk ke GHASH.** GHASH hanya memproses ciphertext. Plaintext tidak pernah menjadi masukan autentikasi.
- **`C₁` dipakai dua kali, pada dua jalur:** sebagai bagian ciphertext akhir (jalur kerahasiaan) dan sebagai masukan GHASH (jalur autentikasi).

### B.7.3 Blok 2 dan seterusnya

Untuk blok i, langkah yang sama berulang:

```
CBᵢ = inc₃₂(CBᵢ₋₁)
Sᵢ  = E_K(CBᵢ)
Cᵢ  = Pᵢ ⊕ Sᵢ
Yᵢ  = (Yᵢ₋₁ ⊕ Cᵢ) • H
```

Perbedaan sifat kedua jalur:

| Jalur | Ketergantungan antar-blok | Konsekuensi |
|---|---|---|
| Kerahasiaan (`CBᵢ → E_K → ⊕ Pᵢ → Cᵢ`) | Tidak ada. Tiap blok hanya membutuhkan `CBᵢ` | Blok dapat dihitung terpisah |
| Autentikasi (`Yᵢ`) | Berantai. `Yᵢ` membutuhkan `Yᵢ₋₁` dan `Cᵢ` | Harus berurutan dari blok 1 ke blok N |

Pada gambar, ini terlihat sebagai baris atas (Counter 1…4 berdiri sendiri-sendiri) dan baris GHASH (rantai `mult_H` bersambung kiri ke kanan).

### B.7.4 Blok terakhir (blok parsial)

Untuk blok N yang panjangnya b byte (b < 16):

1. `S_N = E_K(CB_N)` tetap menghasilkan 16 byte, tetapi hanya **b byte pertama** yang dipakai.
2. `C_N = P_N ⊕ MSB_b(S_N)` berukuran b byte. Inilah yang ditambahkan ke `C`.
3. Untuk GHASH, `C_N` dilengkapi `16 − b` byte nol agar menjadi satu blok 16 byte. **Nol ini hanya ada di perhitungan GHASH.** Nol tidak masuk ke `C` dan tidak tersimpan, sehingga `|C| = M`.
4. `Y_N = (Y_{N−1} ⊕ C_N‖0ᵘ) • H`.

### B.7.5 Blok panjang dan pembentukan tag

Setelah semua blok ciphertext diproses:

| Langkah | Operasi | Hasil |
|---|---|---|
| 1 | Susun blok panjang `L = [len(AAD)]₆₄ ‖ [len(C)]₆₄` | `0 ‖ len(C)` karena AAD kosong; panjang dalam bit |
| 2 | `Y_{N+1} = (Y_N ⊕ L) • H` | nilai GHASH akhir |
| 3 | Ambil `E_K(J₀)` yang ditahan sejak awal | 16 byte |
| 4 | `T = Y_{N+1} ⊕ E_K(J₀)` | **tag 16 byte** |

Pada langkah ini seluruh nilai antara (`Y₁ … Y_{N+1}`, `H`, `E_K(J₀)`, semua `Sᵢ`) sudah tidak dibutuhkan. Dua nilai yang dihasilkan enkripsi adalah `C` dan `T`.

### B.7.6 Dari keluaran GCM ke paket S3

| Tahap | Pelaku | Isi | Lokasi kode |
|---|---|---|---|
| 1 | pustaka `AESGCM.encrypt` | mengembalikan satu nilai bertipe bytes: `C ‖ T` (M + 16 byte) | `payload_crypto.py:128` (`ciphertext_and_tag`) |
| 2 | `encrypt_payload_aes128` | mencatat `SEC_PAYLOAD_ENCRYPT_SUCCESS` | `payload_crypto.py:130-136` |
| 3 | `encrypt_payload_aes128` | merangkai `salt + iv + ciphertext_and_tag` (M + 44 byte) dan mengembalikannya | `payload_crypto.py:138` |
| 4 | `S3Service.put_config_object` | menyimpan hasil ke `payload_to_upload` | `s3_service.py:216` |
| 5 | `S3Service.put_config_object` | `put_object(Bucket, Key=s3_key, Body=payload_to_upload, ...)` | `s3_service.py:222-227` |
| 6 | `S3Service.put_config_object` | mengembalikan `s3_bucket`, `s3_key`, `etag`, `size_bytes = len(payload_to_upload)` | `s3_service.py:229-234` |

Setelah itu, `BackupExecutionService` menjalankan tahap VERIFYING: mengunduh ulang objek, mendekripsi, dan membandingkan hash dengan `object_sha256`. Nilai `size_bytes` yang tercatat adalah ukuran paket terenkripsi (M + 44), bukan ukuran konfigurasi asli.

### B.7.7 Ringkasan nasib setiap nilai

| Nilai | Disimpan ke S3 | Disimpan ke DB | Keterangan |
|---|---|---|---|
| `Salt` (16 B) | Ya (byte 0–15) | Tidak | diperlukan untuk membentuk ulang `K_file` |
| `IV` (12 B) | Ya (byte 16–27) | Tidak | diperlukan untuk membentuk ulang `J₀` |
| `C` (M B) | Ya | Tidak | |
| `T` (16 B) | Ya (16 byte terakhir) | Tidak | |
| `K_master`, `K_file` | Tidak | Tidak | hanya variabel lokal di server |
| `master_password` | Tidak | Ya, terenkripsi NBV1 di `master_key_encrypted` | dibuka dengan `APP_SECRET` |
| `P_comp`, `P₁…P_N` | Tidak | Tidak | `object_sha256` dan `content_sha256` dihitung dari teks sebelum kompresi, bukan dari `P_comp` |
| `CBᵢ`, `Sᵢ`, `H`, `E_K(J₀)`, `Yᵢ` | Tidak | Tidak | nilai antara; tidak ditulis ke S3, DB, maupun log |

### B.7.8 Hubungan dengan dekripsi (untuk kejelasan alur)

Pada dekripsi, aliran yang sama dihitung ulang dari paket: salt dan IV dibaca dari byte 0–27, `K_file` dibentuk ulang, lalu GHASH dihitung atas `C` untuk memperoleh `T'`. Nilai `T'` dibandingkan dengan tag tersimpan. **Hanya bila sama**, keystream `E_K(CBᵢ)` di-XOR dengan `Cᵢ` untuk memulihkan `Pᵢ`. Jika berbeda, pustaka menimbulkan `InvalidTag` dan tidak mengembalikan plaintext (`payload_crypto.py:196-212`).

## B.8 Kesesuaian gambar dengan rumus

Gambar sesuai rumus (b) sampai (g): Counter 0 → E_K untuk tag; Counter 1…N → E_K → XOR dengan P → C; rantai `mult_H` Y₁…Y₄; blok panjang; XOR dengan E_K(Counter 0) menghasilkan Tag.

## B.9 Contoh angka dari sampel pengujian

Data dari `rumus-perhitungan-enkripsi-s3.md` (`benchmark_crypto_test.py`): konfigurasi 2.964 byte, M = 439 byte setelah zlib.

| Besaran | Nilai |
|---|---|
| Jumlah blok data N = ⌈439/16⌉ | 28 blok (27 blok penuh + 1 blok 7 byte) |
| Counter data | Counter 1 = `IV ‖ 00000002` … Counter 28 = `IV ‖ 0000001D` |
| Panggilan E_K (N + 2) | 30 kali, masing-masing 10 putaran |
| Nol pelengkap GHASH | 9 byte (16 − 7) |
| Blok GHASH m = N + 1 | 29 blok, sehingga 29 perkalian di GF(2¹²⁸) |
| Panjang ciphertext dalam bit | 439 × 8 = 3.512 = `0xDB8` |
| Blok panjang | `0000000000000000 0000000000000DB8` |
| Ukuran paket | 439 + 44 = 483 byte |
| Penghematan terhadap 2.964 byte | (1 − 483/2.964) × 100% = 83,70% |

## B.10 Redaksi siap pakai untuk subbab 3.3.5 (penjelasan operasi GCM)

> Pada operasi AES-GCM, nilai awal penghitung dibentuk dari IV 12 byte yang digabung dengan 32 bit bernilai 1, sehingga diperoleh Counter 0 (J₀) sepanjang 128 bit. Fungsi inc₃₂ menambah 32 bit paling kanan sebesar satu untuk setiap blok sehingga terbentuk Counter 1 sampai Counter N. Nilai penghitung data dimulai dari dua karena nilai satu telah dipakai Counter 0. Setiap penghitung dimasukkan ke fungsi E_K, yaitu enkripsi blok AES-128 dengan K_file melalui sepuluh putaran. Putaran satu sampai sembilan terdiri atas SubBytes, ShiftRows, MixColumns, dan AddRoundKey, sedangkan putaran kesepuluh tidak memuat MixColumns. Keluaran E_K(Counter i) di-XOR dengan blok Pᵢ dari P_comp untuk membentuk ciphertext Cᵢ. Pada blok terakhir yang lebih pendek dari 16 byte, XOR memakai bagian awal keluaran E_K sepanjang sisa data sehingga tidak diperlukan padding.
>
> Subkunci H diperoleh dari E_K atas blok nol 128 bit. GHASH memproses blok ciphertext secara berantai, dengan Yᵢ = (Yᵢ₋₁ ⊕ Xᵢ) • H, di mana perkalian dilakukan di GF(2¹²⁸) dengan polinomial reduksi x¹²⁸ + x⁷ + x² + x + 1. Blok terakhir yang diproses memuat panjang AAD dan panjang ciphertext dalam bit. Karena AAD kosong, blok ini ditulis 0 ‖ len(C). Hasil GHASH di-XOR dengan E_K(Counter 0) sehingga diperoleh tag GCM 16 byte.

---

# BAGIAN C. Proses Dekripsi AES-128-GCM pada Restore

Dekripsi dijalankan pada dua kegiatan yang memakai fungsi yang sama:

- **Verifikasi pasca-upload** pada proses backup (tahap VERIFYING, `backup_execution_service.py:819`).
- **Unduh snapshot (restore)** oleh pengguna (`api/snapshots.py:230`).

Keduanya memanggil `S3Service.get_config_object`, yang memanggil `decrypt_payload_aes128` (`payload_crypto.py:151-243`).

## C.1 Gambaran umum dalam satu alur

```
Objek dari Ceph RGW (Salt ‖ IV ‖ C ‖ T)
   │
   ▼
[1] Cek panjang paket ≥ 44 byte
   │
   ▼
[2] Pecah paket: Salt, IV, (C ‖ T)
   │
   ▼
[3] Bentuk ulang K_file = PBKDF2-HMAC-SHA256(K_master, Salt, 100000, 16)
   │
   ▼
[4] AESGCM.decrypt  ── di dalam pustaka, dua tahap berurutan ──┐
   │   4a. Hitung T' = GHASH_H(C) ⊕ E_K(J₀)                    │
   │   4b. Bandingkan T' dengan T                              │
   │        ├─ berbeda → InvalidTag → IntegrityVerificationError (BERHENTI)
   │        └─ sama    → 4c. Pulihkan P_comp: Pᵢ = Cᵢ ⊕ E_K(CBᵢ)
   ▼
[5] zlib.decompress(P_comp) → raw_bytes
   │
   ▼
[6] Aplikasi: SHA-256(raw_bytes) dibandingkan dengan object_sha256 di DB (Gerbang 2)
   │
   ▼
Konfigurasi asli dikirim ke pengguna
```

Dua gerbang pemeriksaan:

| Gerbang | Lokasi | Yang diperiksa | Jika gagal |
|---|---|---|---|
| Gerbang 1 | di dalam `AESGCM.decrypt` | tag GCM 16 byte | `InvalidTag` → `IntegrityVerificationError`, tidak ada plaintext yang dikembalikan |
| Gerbang 2 | `api/snapshots.py:273` | SHA-256 hasil dekompresi terhadap `object_sha256` | HTTP 500 `OBJECT_CHECKSUM_MISMATCH` |

## C.2 Masukan dan keluaran

| Masukan | Nilai | Asal |
|---|---|---|
| `data` | paket S3 utuh (M + 44 byte) | `get_object` dari Ceph RGW (`s3_service.py:323`) |
| bahan kunci | `master_password` | `decrypt_secret(repo.master_key_encrypted)` dengan `APP_SECRET` (`s3_service.py:335`) |

| Keluaran | Keterangan |
|---|---|
| `raw_bytes` | teks konfigurasi asli, sebelum kompresi |
| atau exception | `IntegrityVerificationError` atau `DecryptionError` |

## C.3 Urutan proses pada kode

| No | Langkah | Baris `payload_crypto.py` |
|---|---|---|
| 1 | Normalisasi bahan kunci menjadi `K_master`; gagal → `SEC_PAYLOAD_DECRYPT_FAILED`, `DecryptionError` | 163–175 |
| 2 | Periksa `len(data) ≥ 44`; kurang → `SEC_PAYLOAD_DECRYPT_FAILED`, `DecryptionError` | 177–188 |
| 3 | `salt = data[0:16]`, `iv = data[16:28]`, `ciphertext_and_tag = data[28:]` | 190–192 |
| 4 | `k_file = PBKDF2-HMAC-SHA256(K_master, salt, 100000, 16)` | 199 |
| 5 | `AESGCM(k_file).decrypt(iv, ciphertext_and_tag, None)` | 196–200 |
| 5a | `InvalidTag` → catat `SEC_PAYLOAD_INTEGRITY_FAILED`, lempar `IntegrityVerificationError` | 201–212 |
| 5b | exception lain → catat `SEC_PAYLOAD_DECRYPT_FAILED`, lempar `DecryptionError` | 213–222 |
| 6 | `zlib.decompress(compressed)`; berhasil → catat `SEC_PAYLOAD_DECRYPT_SUCCESS` | 225–233 |
| 6a | dekompresi gagal → catat `SEC_PAYLOAD_DECRYPT_FAILED`, lempar `DecryptionError` | 234–243 |

Verifikasi tag dan pemulihan plaintext adalah **satu panggilan** (`AESGCM.decrypt`, langkah 5). Keduanya tidak dapat dicatat sebagai dua langkah terpisah di aplikasi. Urutan di dalam panggilan itu dijelaskan pada C.5.

## C.4 Memecah paket dan membentuk ulang kunci

Paket S3 disusun saat enkripsi sebagai `Salt ‖ IV ‖ C ‖ T`. Saat dekripsi, byte dibaca dari posisi tetap:

| Bagian | Posisi | Panjang | Dipakai untuk |
|---|---|---|---|
| Salt | byte 0–15 | 16 byte | membentuk ulang `K_file` |
| IV | byte 16–27 | 12 byte | membentuk `J₀` dan `CBᵢ` |
| Ciphertext C | byte 28 sampai sebelum 16 byte terakhir | M byte | masukan GHASH dan XOR |
| Tag T | 16 byte terakhir | 16 byte | pembanding `T'` |

Panjang `C` tidak tersimpan di paket. Panjang `C` diperoleh dari `|paket| − 44`. Pustaka memisahkan 16 byte terakhir sebagai tag.

Pembentukan ulang kunci:

```
K_master = _resolve_master_key(master_password)        (identik dengan saat enkripsi)
K_file   = PBKDF2-HMAC-SHA256(K_master, Salt, 100000, 16)             (Salt dibaca dari paket)
```

`K_file` yang dihasilkan sama dengan saat enkripsi hanya bila `master_password` dan Salt sama. Itu sebabnya Salt disimpan di paket, sedangkan `K_master` tidak.

## C.5 Isi `AESGCM.decrypt` langkah demi langkah

Panggilan `decrypt(IV, C ‖ T, None)` bekerja dalam dua tahap: **menghitung ulang tag lalu memeriksanya**, kemudian **memulihkan plaintext hanya bila tag cocok**.

### Tahap 1. Menyiapkan nilai yang sama dengan enkripsi

```
J₀ = IV ‖ 0x00000001
H  = E_K(0¹²⁸)
```

`E_K` adalah AES-128 arah enkripsi dengan `K_file`, 10 putaran, seperti pada B.6 butir 3. Fungsi AES invers tidak dipakai pada GCM.

### Tahap 2. Menghitung ulang tag `T'` dari ciphertext

Ciphertext yang dibaca dari paket diproses oleh GHASH, persis seperti saat enkripsi:

```
X  = C ‖ 0ᵘ ‖ [0]₆₄ ‖ [|C| dalam bit]₆₄
Y₀ = 0¹²⁸
Yᵢ = (Yᵢ₋₁ ⊕ Xᵢ) • H,        i = 1 … N + 1
T' = Y_{N+1} ⊕ E_K(J₀)
```

Pada tahap ini plaintext belum dihitung. Yang diproses hanya `C`, `H`, dan `E_K(J₀)`.

### Tahap 3. Membandingkan `T'` dengan `T`

| Hasil | Tindakan pustaka |
|---|---|
| `T' = T` | lanjut ke tahap 4 |
| `T' ≠ T` | menimbulkan `InvalidTag`, **tahap 4 tidak dijalankan**, tidak ada plaintext yang dikembalikan |

Satu bit saja yang berbeda pada Salt, IV, C, atau T, atau kunci yang salah, membuat `T'` berbeda dari `T`.

### Tahap 4. Memulihkan plaintext (hanya jika tag cocok)

```
CB₁ = inc₃₂(J₀)   (= IV ‖ 0x00000002)
CBᵢ = inc₃₂(CBᵢ₋₁)
Sᵢ  = E_K(CBᵢ)
Pᵢ  = Cᵢ ⊕ Sᵢ,                     i = 1 … N−1
P_N = C_N ⊕ MSB_b(S_N)              (blok terakhir b byte)
P_comp = P₁ ‖ P₂ ‖ … ‖ P_N
```

Keystream `Sᵢ` identik dengan keystream saat enkripsi karena `K_file`, IV, dan nomor blok sama. XOR kedua kali dengan nilai yang sama mengembalikan nilai awal: `(Pᵢ ⊕ Sᵢ) ⊕ Sᵢ = Pᵢ`.

## C.6 Penelusuran aliran data dekripsi

### C.6.1 Nilai awal

| Nilai | Dibentuk dari | Dipakai pada |
|---|---|---|
| `Salt`, `IV`, `C`, `T` | dipecah dari paket S3 | langkah berikutnya |
| `K_file` | `PBKDF2-HMAC-SHA256(K_master, Salt, 100000, 16)` | semua panggilan `E_K` |
| `J₀` | `IV ‖ 0x00000001` | `E_K(J₀)` dan dasar `inc₃₂` |
| `H` | `E_K(0¹²⁸)` | semua perkalian `mult_H` |
| `E_K(J₀)` | `E_K` atas `J₀` | hanya pembentukan `T'` |

### C.6.2 Jalur autentikasi lebih dulu: nasib ciphertext blok 1

| Langkah | Operasi | Keluaran | Dikirim ke |
|---|---|---|---|
| 1 | `C₁` dibaca dari paket | `C₁` | GHASH dan (kemudian) XOR |
| 2 | `Y₁ = (Y₀ ⊕ C₁) • H` | `Y₁` | di-XOR dengan `C₂` pada blok 2 |
| 3 | rantai berlanjut sampai `C_N` dan blok panjang | `Y_{N+1}` | XOR dengan `E_K(J₀)` |
| 4 | `T' = Y_{N+1} ⊕ E_K(J₀)` | `T'` | pembanding dengan `T` |
| 5 | `T' = T ?` | ya/tidak | tidak: berhenti; ya: jalur kerahasiaan |

Selama langkah 1–5, **belum ada satu blok plaintext pun yang dihitung**.

### C.6.3 Jalur kerahasiaan: nasib counter dan ciphertext blok 1 setelah tag cocok

| Langkah | Operasi | Masukan | Keluaran | Dikirim ke |
|---|---|---|---|---|
| 1 | `inc₃₂(J₀)` | `J₀` | `CB₁ = IV ‖ 0x00000002` | `E_K` blok 1 |
| 2 | `E_K(CB₁)` | `CB₁`, `K_file` | keystream `S₁` | XOR dengan `C₁` |
| 3 | `C₁ ⊕ S₁` | `C₁`, `S₁` | **`P₁`** (16 byte) | posisi ke-1 pada `P_comp` |
| 4 | blok 2 dan seterusnya | `C₂ … C_N` | `P₂ … P_N` | bagian `P_comp` berikutnya |

`S₁` dibuang setelah XOR. Blok terakhir hanya memakai b byte pertama keystream, sehingga `P_N` berukuran b byte dan `|P_comp| = M`.

### C.6.4 Perbedaan alur enkripsi dan dekripsi

| Aspek | Enkripsi | Dekripsi |
|---|---|---|
| Masukan data pada XOR | `Pᵢ` (plaintext terkompresi) | `Cᵢ` (ciphertext dari paket) |
| Keluaran XOR | `Cᵢ` | `Pᵢ` |
| Masukan GHASH | `Cᵢ` hasil XOR | `Cᵢ` dari paket |
| Urutan | XOR dan GHASH dapat berjalan berdampingan; tag dibentuk di akhir | **tag diperiksa dahulu**, XOR hanya bila tag cocok |
| Nilai tag | `T` dihasilkan | `T'` dihitung lalu dibandingkan dengan `T` |
| Fungsi AES | `E_K` arah enkripsi | `E_K` arah enkripsi (sama) |
| Jumlah panggilan `E_K` | N + 2 | N + 2 pada tag cocok; pada tag tidak cocok hanya `H` dan `E_K(J₀)` |

### C.6.5 Nasib setiap nilai pada dekripsi

| Nilai | Dikembalikan ke aplikasi | Keterangan |
|---|---|---|
| `P_comp` | Tidak langsung | dipakai oleh `zlib.decompress` di dalam `decrypt_payload_aes128` |
| `raw_bytes` (hasil dekompresi) | Ya | dikembalikan ke `S3Service.get_config_object` |
| `K_file`, `H`, `Sᵢ`, `Yᵢ`, `T'` | Tidak | nilai antara di dalam fungsi dan pustaka |
| `Salt`, `IV`, `T` | Tidak | hanya dibaca dari paket |

## C.7 Dekompresi zlib

Setelah `P_comp` diperoleh, `zlib.decompress(P_comp)` mengembalikan teks konfigurasi asli:

```
P_comp = Header zlib (2 B) ‖ Stream DEFLATE ‖ Adler-32 (4 B)
raw_bytes = zlib.decompress(P_comp)
```

- zlib memeriksa checksum Adler-32 internal saat dekompresi. Jika tidak cocok, `zlib.decompress` menimbulkan exception.
- Dekompresi berhasil: aplikasi mencatat `SEC_PAYLOAD_DECRYPT_SUCCESS`. **Log sukses dekripsi dicatat setelah dekompresi, bukan setelah tag cocok.**
- Dekompresi gagal: `SEC_PAYLOAD_DECRYPT_FAILED` dan `DecryptionError` (`payload_crypto.py:234-243`).
- Pada alur normal, kegagalan dekompresi setelah tag cocok tidak terjadi, karena tag yang cocok menunjukkan `P_comp` sama dengan yang dienkripsi. Pemeriksaan ini adalah lapisan tambahan.

## C.7a Cabang kegagalan pada fungsi dekripsi

| Kondisi | Pencatatan (`security` logger) | Exception |
|---|---|---|
| Bahan kunci kosong atau tidak valid | `SEC_PAYLOAD_DECRYPT_FAILED` | `DecryptionError` |
| Paket kosong atau < 44 byte | `SEC_PAYLOAD_DECRYPT_FAILED` | `DecryptionError` |
| Tag tidak cocok (kunci salah, Salt/IV/C/T diubah) | `SEC_PAYLOAD_INTEGRITY_FAILED` | `IntegrityVerificationError` |
| Exception lain dari `AESGCM.decrypt` | `SEC_PAYLOAD_DECRYPT_FAILED` | `DecryptionError` |
| Dekompresi zlib gagal | `SEC_PAYLOAD_DECRYPT_FAILED` | `DecryptionError` |
| Semua berhasil | `SEC_PAYLOAD_DECRYPT_SUCCESS` | (mengembalikan `raw_bytes`) |

Pencatatan di atas berada pada lapis 1 (logger keamanan Python). Pencatatan ke tabel `system_audit_logs` dilakukan oleh pemanggil (lihat C.8).

## C.8 Dari fungsi dekripsi ke pengguna

### C.8.1 `S3Service.get_config_object` (`s3_service.py:322-372`)

| Urutan | Tindakan | Kondisi lanjut |
|---|---|---|
| 1 | `get_object` dari Ceph RGW | berhasil |
| 2 | `decrypt_secret(master_key_encrypted)` memakai `APP_SECRET` | berhasil; gagal → `S3ServiceError` |
| 3 | `decrypt_payload_aes128(raw, master_password)` | berhasil → kembalikan `raw_bytes` |
| 4 | jika langkah 3 gagal: coba DEK dari `repo_manifest.enc` bila berbeda dari `master_password` | berhasil → kembalikan `raw_bytes` |
| 5 | jika masih gagal: kembalikan objek apa adanya hanya bila teridentifikasi sebagai plaintext lama | selain itu `S3ServiceError` ("Payload decryption or integrity verification failed …") |

### C.8.2 Endpoint unduh snapshot (`api/snapshots.py`)

| Urutan | Pemeriksaan atau tindakan | Hasil jika gagal |
|---|---|---|
| 1 | repositori aktif ada | HTTP 503 `STORAGE_DISCONNECTED` |
| 2 | repositori snapshot sama dengan repositori aktif | HTTP 409 `REPOSITORY_MISMATCH` |
| 3 | snapshot masih disimpan (`is_retained`) | HTTP 410 |
| 4 | `get_config_object(obj.s3_key)` (unduh, verifikasi tag, dekripsi, dekompresi) | gagal kripto → audit `CRYPTO_HMAC_INTEGRITY_TAMPER` (CRITICAL), HTTP 500 `INTEGRITY_VERIFICATION_FAILED`; gagal S3 lain → HTTP 502 `S3_OBJECT_UNAVAILABLE` |
| 5 | Gerbang 2: `SHA-256(data) = object_sha256` | tidak sama → `logger.error` dan HTTP 500 `OBJECT_CHECKSUM_MISMATCH` |
| 6 | catat audit `RESTORE_DOWNLOAD_SUCCESS` | |
| 7 | kirim berkas dengan header `X-Content-SHA256` | |

Catatan keadaan kode saat ini:

- **Kegagalan Gerbang 2** (langkah 5) hanya dicatat dengan `logger.error` dan tidak menulis baris `system_audit_logs`; tidak ada notifikasi yang dikirim pada seluruh cabang kegagalan restore.
- **Pemetaan pesan kesalahan:** pesan `S3ServiceError` pada jalur utama berbunyi "Payload decryption or integrity verification failed …", yang memuat frasa "integrity verification failed". Endpoint memeriksa frasa tersebut lebih dahulu (`api/snapshots.py:234`), sehingga kegagalan dekripsi non-tag (misalnya paket terlalu pendek atau dekompresi gagal) kemungkinan besar juga tercatat sebagai `CRYPTO_HMAC_INTEGRITY_TAMPER`, bukan `PAYLOAD_DECRYPTION_FAILED` (`:251`). Hal ini berasal dari pembacaan kode dan belum diuji. Jika naskah membedakan kedua event, perlu diverifikasi dengan pengujian.

### C.8.3 Dekripsi pada verifikasi backup

Pada tahap VERIFYING (`backup_execution_service.py:815-850`), `get_config_object` dipanggil untuk objek yang baru diunggah. Hash hasil dekripsi dibandingkan dengan `object_sha256`; ketidakcocokan menghasilkan `INTEGRITY_VERIFICATION_FAILED`. Pada jalur backup, kegagalan diteruskan ke `_fail_job`, yang mencatat audit log dan mengirim notifikasi.

## C.9 Mengapa data yang diubah atau kunci yang salah ditolak

| Perubahan | Akibat pada perhitungan | Hasil |
|---|---|---|
| `master_password` salah | `K_master` salah → `K_file` salah → `H` dan `E_K(J₀)` salah → `T' ≠ T` | `InvalidTag` |
| Salt diubah (1 bit) | `K_file` berbeda | `InvalidTag` |
| IV diubah (1 bit) | `J₀` berbeda → `E_K(J₀)` berbeda | `InvalidTag` |
| Ciphertext diubah (1 bit) | `Yᵢ` berbeda sepanjang rantai GHASH | `InvalidTag` |
| Tag diubah (1 bit) | `T` yang dibandingkan berbeda | `InvalidTag` |
| Paket terpotong < 44 byte | tidak lolos pemeriksaan panjang | `DecryptionError` |

Karena GHASH berantai dan dikalikan dengan `H`, perubahan satu bit pada blok mana pun mengubah `T'` secara menyeluruh. Pengujian otomatis `test_point3_payload_crypto_roundtrip` (`tests/unit/test_crypto_standalone.py`) menguji penolakan untuk kunci salah dan perubahan 1 bit pada Salt, IV, ciphertext, dan tag.

## C.10 Contoh angka dari sampel pengujian

Paket sampel 483 byte (M = 439 byte, konfigurasi asli 2.964 byte):

| Besaran | Nilai |
|---|---|
| Salt | byte 0–15 |
| IV | byte 16–27 |
| Ciphertext C | byte 28–466 (439 byte) |
| Tag T | byte 467–482 (16 byte) |
| Jumlah blok N = ⌈439/16⌉ | 28 blok (27 penuh + 1 blok 7 byte) |
| Blok masukan GHASH m = N + 1 | 29 blok (blok terakhir C diberi 9 byte nol pelengkap, ditambah satu blok panjang) |
| Blok panjang | `0000000000000000 0000000000000DB8` (3.512 bit) |
| Panggilan `E_K` bila tag cocok | 30 (1 untuk H, 1 untuk `E_K(J₀)`, 28 untuk `S₁ … S₂₈`) |
| Panggilan `E_K` bila tag tidak cocok | 2 (hanya H dan `E_K(J₀)`) |
| `P_comp` hasil pemulihan | 439 byte |
| `raw_bytes` setelah `zlib.decompress` | 2.964 byte |

## C.11 Redaksi siap pakai untuk subbab dekripsi

> Dekripsi dijalankan oleh fungsi decrypt_payload_aes128 ketika NetBackup membaca objek dari Ceph RGW, baik pada verifikasi pasca-upload maupun pada unduh snapshot. Fungsi memeriksa bahwa panjang paket tidak kurang dari 44 byte, lalu memecah paket menjadi salt pada byte 0–15, IV pada byte 16–27, serta ciphertext dan tag pada byte 28 hingga akhir. K_file dibentuk ulang dari K_master dan salt dengan rumus yang sama seperti pada enkripsi.
>
> Pustaka AESGCM memproses paket dalam dua tahap. Pada tahap pertama, pustaka membentuk Counter 0 dari IV, menghitung subkunci H, menjalankan GHASH atas ciphertext, dan meng-XOR hasilnya dengan E_K(Counter 0) untuk memperoleh tag T'. Nilai T' dibandingkan dengan tag yang tersimpan di paket. Jika berbeda, pustaka menimbulkan InvalidTag, aplikasi mencatat SEC_PAYLOAD_INTEGRITY_FAILED dan menolak paket tanpa mengembalikan plaintext. Pada tahap kedua, yang hanya dijalankan bila tag cocok, setiap Counter 1 sampai Counter N dienkripsi dengan E_K dan hasilnya di-XOR dengan blok ciphertext Cᵢ untuk memulihkan blok Pᵢ dari P_comp.
>
> Fungsi kemudian mendekompresi P_comp dengan zlib.decompress dan mencatat SEC_PAYLOAD_DECRYPT_SUCCESS. Pada unduh snapshot, aplikasi menghitung SHA-256 atas hasil dekompresi dan membandingkannya dengan object_sha256 pada basis data. Ketidaksesuaian menghentikan pengiriman berkas dengan respons OBJECT_CHECKSUM_MISMATCH.

---

# Catatan Tindak Lanjut

Berkas berikut belum diubah dan masih memuat sumber kunci yang lama (butir A.6):

- `backend/app/crypto/payload_crypto.py` (docstring baris 8 dan 97)
- `docs/03-design/enkripsi-backup-s3.md` (diagram sekuens Alur 1, tabel Titik 3)
- `docs/03-design/rumus-perhitungan-enkripsi-s3.md` (bagian 4.1)
