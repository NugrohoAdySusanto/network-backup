# Ringkasan Cara Kerja AES-128-GCM (Standar Global)

Dokumen ini merangkum cara kerja algoritma **AES-128-GCM (*Advanced Encryption Standard – Galois/Counter Mode*)** secara umum dengan bahasa yang mudah dipahami dan tanpa pengandaian, dilengkapi diagram alur standar serta sumber rujukan ilmiah resminya.

---

## 1. Apa Itu AES-128-GCM dan Bedanya dengan AES Biasa?

**AES-128** bukan algoritma yang bekerja sendirian tanpa mode operasi; setiap implementasi AES wajib memilih mode operasi (seperti **ECB**, **CBC**, **CTR**, atau **GCM**). Perbedaan **AES-128-GCM** dibanding mode AES biasa adalah:

| Aspek | AES Mode Lama (ECB / CBC) | AES-128-GCM (AEAD) |
| :--- | :--- | :--- |
| **Fungsi Keamanan** | Hanya mengacak data (*confidentiality*). | Mengacak data sekaligus memverifikasi keaslian data & kunci dalam satu proses (**AEAD** — *Authenticated Encryption with Associated Data*). |
| **Kebutuhan *Padding*** | Wajib menambah byte pengganjal (*padding* PKCS#7) agar pas kelipatan 16 byte. | **Tidak memerlukan *padding***; ukuran *Ciphertext* sama persis dengan ukuran data masukannya. |
| **Deteksi Manipulasi / Kunci Salah** | Tidak mendeteksi manipulasi isi secara otomatis; membutuhkan algoritma MAC terpisah (seperti HMAC-SHA256). | Menghasilkan **Auth Tag (16 byte)** bawaan untuk langsung menolak perubahan 1 bit maupun penggunaan kunci yang salah. |
| **Operasi saat Dekripsi** | Mode ECB/CBC membalik seluruh putaran AES (`InvSubBytes`, `InvShiftRows`, `InvMixColumns`). | Tetap menggunakan fungsi **enkripsi maju AES ($E_K$)** lalu operasi `XOR`, sehingga lebih sederhana dan cepat. |

---

## 2. Jumlah Kunci yang Digunakan (Enkripsi dan Dekripsi)

1. **Hanya Ada 1 Kunci Rahasia ($K$):**  
   AES-128-GCM adalah algoritma **kriptografi simetris**. Proses enkripsi (mengubah *Plaintext* menjadi *Ciphertext*) dan proses dekripsi (mengembalikan *Ciphertext* menjadi *Plaintext*) **menggunakan kunci $K$ yang sama persis** berukuran **128 bit (16 byte)**.
2. **Auth Tag Bukan Kunci Kedua:**  
   Nilai **Auth Tag (16 byte)** yang dihasilkan di akhir enkripsi **bukanlah kunci kedua**. Auth Tag adalah **hasil perhitungan matematis** dari *Ciphertext* dan kunci $K$ melalui fungsi **GHASH** yang dipakai saat dekripsi untuk memeriksa keaslian berkas serta kebenaran kunci.
3. **Sifat `IV` / *Nonce*:**  
   `IV` (*Initialization Vector*) atau *Nonce* adalah **12 byte (96 bit) nilai acak murni** yang dibangkitkan baru untuk setiap proses enkripsi. `IV` bukan kunci rahasia dan ikut disimpan bersama hasil enkripsi agar titik awal `Counter` saat dekripsi tetap sama.

---

## 3. Jumlah Blok `Counter`, 10 Putaran AES-128, dan Kapan `XOR` Dijalankan

* **Jumlah Blok `Counter` Mengikuti Panjang Data:**  
  Setiap **1 blok `Counter`** berukuran **16 byte**. Jumlah blok `Counter` tidak berhenti di angka 10, melainkan bergantung pada ukuran file masukan dengan rumus pembulatan ke atas:
  $$\text{Jumlah Blok Data} = \lceil \text{Ukuran Data (Byte)} \div 16 \rceil$$
  Blok `Counter 0` dipakai khusus untuk mengunci `Auth Tag`, sedangkan `Counter 1`, `Counter 2`, `Counter 3`, dan seterusnya dipakai untuk mengenkripsi tiap potongan 16 byte data.
* **10 Putaran Berlangsung di Dalam Kotak $E_K$:**  
  Angka **10 putaran** adalah jumlah putaran transformasi **AES-128** di dalam setiap kotak $E_K$ (`AddRoundKey` $\to$ 9 putaran `SubBytes`, `ShiftRows`, `MixColumns`, `AddRoundKey` $\to$ putaran ke-10 tanpa `MixColumns`).
* **Kapan Operasi `XOR` ($\oplus$) Dijalankan?**  
  Operasi `XOR` dengan `Plaintext` **hanya dijalankan pada hasil akhir setelah selesai putaran ke-10** dari masing-masing kotak $E_K$:
  * `Counter 1` $\to$ selesai 10 putaran di $E_K$ $\to$ hasilnya di-`XOR` ($\oplus$) dengan `Plaintext 1` $\to$ `Ciphertext 1`.
  * `Counter 2` $\to$ selesai 10 putaran di $E_K$ $\to$ hasilnya di-`XOR` ($\oplus$) dengan `Plaintext 2` $\to$ `Ciphertext 2`, dan berulang hingga seluruh blok selesai.

---

## 4. Diagram dan Flowchart Standar AES-GCM

*(Penjelasan setiap komponen pada diagram ditempatkan di **Bagian 5** secara terpisah.)*

### 4.1 Diagram Standar Enkripsi AES-GCM (Gambar 2)

![Diagram Standar Enkripsi AES-GCM](./assets/aes-gcm-standard.jpg)

### 4.2 Flowchart Mermaid Enkripsi AES-GCM (Mengikuti Struktur Gambar 2)

```mermaid
flowchart TD
    IV["iv"] --> C0["Counter 0"]
    C0 --> INCR1(["incr"])
    INCR1 --> C1["Counter 1"]
    INCR1 -.-> C2["Counter 2"]

    C0 --> EK0(["E_K"])
    C1 --> EK1(["E_K"])
    C2 --> EK2(["E_K"])

    P1["Plaintext 1"] --> XOR1(("+ XOR"))
    EK1 --> XOR1
    XOR1 --> CT1["Ciphertext 1"]

    P2["Plaintext 2"] --> XOR2(("+ XOR"))
    EK2 --> XOR2
    XOR2 --> CT2["Ciphertext 2"]

    AAD["Auth Data 1"] --> MH0(["mult_H"])
    MH0 --> XORA(("+ XOR"))
    CT1 --> XORA
    XORA --> MH1(["mult_H"])

    MH1 --> XORB(("+ XOR"))
    CT2 --> XORB
    XORB --> MH2(["mult_H"])

    LEN["len(A) || len(C)"] --> XORL(("+ XOR"))
    MH2 --> XORL
    XORL --> MH3(["mult_H"])

    EK0 --> XORT(("+ XOR"))
    MH3 --> XORT
    XORT --> TAG["Auth Tag"]

    classDef op fill:#7ec8e3,stroke:#1e293b,color:#0f172a;
    class EK0,EK1,EK2,INCR1,MH0,MH1,MH2,MH3 op;
```

### 4.3 Flowchart Mermaid Dekripsi AES-GCM (Verifikasi Tag dan Pemulihan Plaintext)

```mermaid
flowchart TD
    IV["iv"] --> C0["Counter 0"]
    C0 --> INCR1(["incr"])
    INCR1 --> C1["Counter 1"]
    INCR1 -.-> C2["Counter 2"]

    C0 --> EK0(["E_K"])

    AAD["Auth Data 1"] --> MH0(["mult_H"])
    MH0 --> XORA(("+ XOR"))
    CT1["Ciphertext 1"] --> XORA
    XORA --> MH1(["mult_H"])

    MH1 --> XORB(("+ XOR"))
    CT2["Ciphertext 2"] --> XORB
    XORB --> MH2(["mult_H"])

    LEN["len(A) || len(C)"] --> XORL(("+ XOR"))
    MH2 --> XORL
    XORL --> MH3(["mult_H"])

    EK0 --> XORT(("+ XOR"))
    MH3 --> XORT
    XORT --> TAGP["Computed Tag (T')"]

    TAGIN["Received Auth Tag (T)"] --> CHK{"T' == T ?"}
    TAGP --> CHK

    CHK -- "NO" --> FAIL["Reject / InvalidTag"]
    CHK -- "YES" --> EK1(["E_K"])
    CHK -- "YES" --> EK2(["E_K"])

    C1 --> EK1
    C2 --> EK2

    CT1 --> XOR1(("+ XOR"))
    EK1 --> XOR1
    XOR1 --> P1["Plaintext 1"]

    CT2 --> XOR2(("+ XOR"))
    EK2 --> XOR2
    XOR2 --> P2["Plaintext 2"]

    classDef op fill:#7ec8e3,stroke:#1e293b,color:#0f172a;
    class EK0,EK1,EK2,INCR1,MH0,MH1,MH2,MH3 op;
```

---

## 5. Penjelasan Bagian pada Flowchart Enkripsi dan Dekripsi AES-GCM

Bagian ini menjelaskan arti tiap kotak pada diagram **Bagian 4** secara berurutan:

1. **`iv` dan `Counter 0`:**  
   `iv` (nilai acak 12 byte) digabungkan dengan nomor urut awal (`0x00000001`) membentuk **`Counter 0`** (16 byte). `Counter 0` masuk ke kotak $E_K$ untuk menghasilkan $E_K(\text{Counter 0})$ yang menutup nilai akhir **`Auth Tag`**.
2. **`incr`, `Counter 1`, dan `Counter 2`:**  
   Fungsi **`incr`** menaikkan nomor urut counter +1 untuk tiap potongan data (`Counter 1`, `Counter 2`, dan seterusnya mengikuti panjang data per 16 byte).
3. **Kotak $E_K$ (Inti AES-128, 10 Putaran):**  
   Memproses setiap blok `Counter` dengan kunci rahasia $K$ melalui **10 putaran transformasi AES-128**. Yang masuk ke kotak $E_K$ adalah `Counter` (bukan `Plaintext`), dan keluarannya berupa deretan bit acak 128-bit (*keystream*).
4. **Simbol `+ XOR` ($\oplus$) di Jalur Atas:**
   * **Saat Enkripsi:** hasil akhir putaran ke-10 dari `Counter 1` dan `Counter 2` di-`XOR` dengan `Plaintext 1` dan `Plaintext 2` untuk menghasilkan `Ciphertext 1` dan `Ciphertext 2`.
   * **Saat Dekripsi:** setelah Tag terverifikasi cocok, `Ciphertext 1` dan `Ciphertext 2` di-`XOR` dengan keluaran $E_K(\text{Counter 1})$ dan $E_K(\text{Counter 2})$ yang sama untuk mengembalikan `Plaintext 1` dan `Plaintext 2` asli.
5. **`Auth Data 1` (*Additional Authenticated Data* / AAD):**  
   Data tambahan opsional yang tidak ikut dienkripsi menjadi `Ciphertext`, namun ikut dihitung ke dalam `Auth Tag` agar keasliannya tetap terlindungi.
6. **Kotak `mult_H` dan `len(A) || len(C)` (Fungsi GHASH):**  
   Mengalikan setiap blok AAD, `Ciphertext 1`, `Ciphertext 2`, dan blok panjang total `len(A) || len(C)` secara berantai di medan Galois $GF(2^{128})$ memakai konstanta kunci hash $H = E_K(0^{128})$.
7. **`Auth Tag` dan Pengecekan `T' == T ?` saat Dekripsi:**  
   Hasil akhir rangkaian `mult_H` di-`XOR` dengan $E_K(\text{Counter 0})$ membentuk **`Auth Tag` (16 byte)**. Pada proses dekripsi, sistem menghitung ulang `T'` dan mencocokkannya dengan `T` sebelum `Plaintext` dikeluarkan; ketika nilainya berbeda, sistem menolak dekripsi (`Reject / InvalidTag`).

---

## 6. Sumber Rujukan Penjelasan

Seluruh konsep, tata letak diagram, dan terminologi pada dokumen ini bersumber langsung dari standar resmi dan publikasi ilmiah berikut:

1. **Dworkin, M. J. (2007).** *Recommendation for Block Cipher Modes of Operation: Galois/Counter Mode (GCM) and GMAC* — **NIST Special Publication 800-38D**. National Institute of Standards and Technology (NIST).  
   DOI: [`10.6028/NIST.SP.800-38D`](https://doi.org/10.6028/NIST.SP.800-38D)  
   *(Sumber utama spesifikasi `iv`, `Counter 0`, `incr`, fungsi `GCTR`, fungsi `GHASH` / `mult_H`, `len(A) || len(C)`, serta mekanisme enkripsi `GCM-AE` dan dekripsi `GCM-AD`.)*
2. **McGrew, D. A., & Viega, J. (2004).** *The Security and Performance of the Galois/Counter Mode (GCM) of Operation*. Dalam *Progress in Cryptology – INDOCRYPT 2004*, Lecture Notes in Computer Science, Vol. 3348, hlm. 343–355. Springer.  
   DOI: [`10.1007/978-3-540-30556-9_27`](https://doi.org/10.1007/978-3-540-30556-9_27)  
   *(Sumber asli arsitektur dua-jalur AES-GCM dan alasan penggunaan fungsi AES maju saja pada enkripsi maupun dekripsi.)*
3. **National Institute of Standards and Technology (NIST). (2001).** *Advanced Encryption Standard (AES)* — **FIPS PUB 197**.  
   *(Sumber spesifikasi 10 putaran transformasi AES-128 di dalam tiap blok $E_K$.)*
4. **Diagram Standar Enkripsi AES-GCM (`aes-gcm-standard.jpg`).** Representasi visual alur resmi McGrew–Viega / NIST SP 800-38D (Gambar 2 pada referensi pengguna).
