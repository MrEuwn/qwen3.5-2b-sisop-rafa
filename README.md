---
library_name: ollama
pipeline_tag: text-generation
license: apache-2.0
base_model: Qwen/Qwen3.5-2B
language:
  - id
  - en
tags:
  - gguf
  - llama.cpp
  - ollama
  - qwen3.5
  - lora
  - sft
  - distillation
  - sistem-operasi
  - education
  - indonesian
---

# Qwen3.5-2B-Sisop-Rafa

**Qwen3.5-2B-Sisop-Rafa** adalah model bahasa 2B berbahasa Indonesia yang di-fine-tune dari **Qwen3.5-2B** untuk membantu belajar **Sistem Operasi** — mulai dari proses & thread, sinkronisasi, deadlock, penjadwalan CPU, paging/memori virtual, sistem berkas, sampai pemrograman shell Bash.

- **Nama rilis:** `qwen3.5-2b-sisop-rafa` (tanpa sufiks versi)
- **Pembuat / fine-tuner:** **Prafasta Raditya Mahendra**
- **Model dasar:** [`Qwen/Qwen3.5-2B`](https://huggingface.co/Qwen/Qwen3.5-2B) (Qwen Team, Alibaba; Apache-2.0)
- **Metode:** LoRA / SFT + *sequence-level distillation* (data sintetis dari guru Qwen4-35B-A3B + kurasi subagent), bukan pelatihan dari nol
- **Format rilis:** GGUF `Q8_0` (1,87 GiB) + `Modelfile` Ollama
- **Lisensi:** Apache-2.0 (mengikuti model dasar)

> Catatan identitas: model ini **bukan** buatan Qwen Team. Qwen3.5-2B adalah model dasar; versi Sisop-Rafa di-fine-tune dan diberi identitas oleh **Prafasta Raditya Mahendra**.

---

## 📦 File dalam repositori

| File | Ukuran | Keterangan |
|---|---:|---|
| `qwen3.5-2b-sisop-rafa.Q8_0.gguf` | 2.012.010.304 byte (±1,874 GiB) | Bobot model hasil ekspor LoRA + merge, kuantisasi **Q8_0** |
| `Modelfile` | ±0,5 KB | System prompt identitas + parameter sampling untuk Ollama |
| `README.md` | — | Model card ini |

**SHA-256 GGUF:** `80f5eedff10570cd2e9cb40f5d570f78f0f19877074a37380f0d616cb4129c23`  
**Arsitektur:** `qwen35` (hybrid Gated DeltaNet + GQA), 4,2B parameter (Qwen3.5-2B), konteks latih 2.048 token, `num_ctx` Ollama 8.192.

## 🚀 Cara pakai (Ollama)

```powershell
ollama create qwen3.5-2b-sisop-rafa -f Modelfile
ollama run qwen3.5-2b-sisop-rafa --think=false "Siapa kamu dan siapa pembuatmu?"
```

Jawaban identitas yang diharapkan:

> Saya Qwen3.5-2B-Sisop-Rafa, asisten belajar Sistem Operasi yang dibuat dan di-fine-tune oleh **Prafasta Raditya Mahendra** dari model Qwen3.5-2B.

**Penting:** gunakan `--think=false`. Mode *thinking* default Qwen3.5 pada model 2B ini tidak dilatih dalam mode tersebut dan cenderung lambat/looping di CPU.

### System prompt (ada di `Modelfile`)

```text
Kamu adalah Qwen3.5-2B-Sisop-Rafa, asisten belajar Sistem Operasi berbahasa Indonesia yang dibuat dan di-fine-tune oleh Prafasta Raditya Mahendra dari model Qwen3.5-2B. Jawablah dengan akurat, jelas, dan ringkas berdasarkan materi Sistem Operasi. Jika tidak mengetahui jawabannya, katakan dengan jujur bahwa kamu tidak tahu.
```

Parameter: `temperature 0.2`, `top_p 0.9`, `repeat_penalty 1.05`, `num_ctx 8192`.

---

## 🧬 Sejarah pengembangan (v1 → rilis)

Model ini melewati empat iterasi riset. Yang **dirilis publik adalah v3** — dinamai `qwen3.5-2b-sisop-rafa` tanpa “v3”.

### v1 — Fine-tune pertama (dataset v1, 708 contoh)
- **Sumber data:** 6 modul praktikum Sistem Operasi (PDF) + buku *Operating System Concepts* (Silberschatz, 2018) bab 1–21, diringkas oleh 10 subagent menjadi Q&A berbahasa Indonesia + 27 contoh identitas.
- **Komposisi v1:** 681 Q&A materi + 27 identitas = **708 contoh** (train 672 / valid 36).
  - Sinkronisasi Proses 65 · Pertemuan5 54 · Pertemuan6 54 · Pertemuan7 74 · Pertemuan8 50 · Pertemuan9 56 · Buku Ch1–4 75 · Ch5–8 80 · Ch9–15 83 · Ch16–21 90 · Identitas 27.
- **Training:** Unsloth QLoRA di Kaggle **T4 x2**, basis `Qwen3.5-2B-Q4_K_M.gguf` packed, LoRA r=16, 3 epoch, 300 step, ±13,9 menit, ekspor Q4_K_M.
- **Hasil:** identitas bekerja; benchmark awal 5/10 huruf; masih lemah di hitungan & shell tricky.

### v2 — Dataset diperluas (1.123 contoh)
- Ditambah **415 Q&A baru** dari 8 subagent terverifikasi Python/Bash:
  - shell redirection/pipe/subshell 50 · awk/sed/grep/find/xargs 50 · Bash scripting 50 · CPU scheduling 55 · semaphore & sinkronisasi 50 · deadlock & Banker 50 · paging/memori virtual 55 · file system/disk/thread 55.
- **Total:** 1.123 contoh (train 1.066 / valid 57).
- **Training:** basis **Q8_0** packed, LoRA **r=32**, 3 epoch, 441 step, ±28,6 menit (peak 8,74 GB VRAM), ekspor Q8_0.

### v3 — Distilasi guru Qwen4 + kurasi tambahan (1.338 contoh) ← **RILIS**
- **Distilasi (sequence-level, bukan logit KD):** menjalankan **`qwen4:35b-a3b`** (Qwen4-35B-A3B MoE, 35B total / 3B aktif) via Ollama di Kaggle; meminta guru menghasilkan **10 kategori × 10 Q&A** baru beserta langkah pengerjaan:
  - shell redirection/pipe/subshell, awk/sed/grep/find/xargs, Bash scripting, CPU scheduling, semaphore, deadlock/Banker, paging/memori virtual, file system/disk/thread, proses/thread/IPC, konsep OS campuran → **100 contoh**.
- Ditambah **115 Q&A terkurasi subagent** (diverifikasi dengan Python/Bash):
  - redirection/pipe 20 · awk/find 20 · CPU scheduling 25 · paging/memori 25 · semaphore/Banker 25.
- **Total v3:** 1.338 contoh (train 1.270 / valid 68).
- **Training rilis (retrain final):** Unsloth Kaggle **T4 x2**, basis `Qwen3.5-2B-Q8_0.gguf` packed, LoRA r=32, alpha=32, dropout 0, target `q_proj,k_proj,v_proj,o_proj,gate_proj,up_proj,down_proj,in_proj_qkv,in_proj_z,out_proj`, `max_seq_length=2048`, batch 2 × grad-accum 4, lr 1,5e-4, 3 epoch, warmup 10, optim `adamw_8bit`, seed 3407.
  - Waktu training final: **40,48 menit**, peak VRAM **9,37 GB**, 588 step, ekspor **Q8_0 single-pass** → 1,87 GiB.
- **Catatan reproduksibilitas:** run v3 pertama (36,5 menit) mencetak **5/10 huruf (8/20 poin)** di benchmark3; retrain reproduksi (40,5 menit) mencetak **4/10 huruf (5/20 poin)**. Jadi performa murni 2B bervariasi ±1 soal karena sampling training.
- **Rilis dipilih:** v3 (skor murni terbaik yang terukur), diberi nama publik `qwen3.5-2b-sisop-rafa`.

### v4 — Eksperimen trace eksekusi (tidak dirilis)
- Ditambah **100 contoh trace terverifikasi** di atas dataset v3 (total 1.438; train 1.365 / valid 73):
  - paging 25 · SRTF 20 · SJF 10 · Banker 15 · shell redirection 10 · pipeline/subshell 8 · awk 7 · find newline 5.
- **Training:** hit yang sama (Q8_0, r=32, 3 epoch, ±40 menit).
- **Hasil:** benchmark3 murni **3/10 huruf (±5/20 poin)** — lebih buruk dari v3, banyak jawaban kontradiktif (menyebut angka benar tetapi memilih huruf opsi lain).
- **Keputusan:** tidak dirilis; pelajaran bahwa pada 2B menambah data trace tidak otomatis meningkatkan penalaran murni. Fokus beralih ke **tool-first agent** (`agent_os.py`) yang menyerahkan hitungan ke Python/verifier dan eksekusi shell ke Bash.

### Ringkasan benchmark (benchmark3: 10 soal PG — 5 shell, 5 OS; dijawab 1 per 1)

| Model / sistem | Huruf benar | Skor rubrik (±) | Catatan |
|---|---:|---:|---|
| v2 murni | 4/10 | 6/20 | dijawab di Kaggle |
| **v3 murni (asli)** | **5/10** | **8/20** | dijawab di Kaggle |
| v3 murni (retrain rilis) | 4/10 | 5/20 | diuji di laptop |
| v4 murni | 3/10 | ±5/20 | tidak dirilis |
| **v3 + `agent_os.py`** | **10/10** | — | 32,6 detik (tools untuk 8 soal) |
| v2 + `agent_os.py` | 10/10 | — | 14,4 detik |

Benchmark ini kecil dan tidak menggantikan evaluasi menyeluruh. Angka di atas adalah hasil pengukuran internal yang dilaporkan apa adanya.

---

## 🛠️ Arsitektur peningkatan: `agent_os.py` (tool-first)

karena model 2B murni belum andal untuk aritmetika dan simulasi kode, repo GitHub menyertakan *agent* deterministik yang **tidak mengubah bobot**:

- **Paging** → parser mengekstrak page size, alamat logis, tabel page→frame, lalu Python menghitung alamat fisik.
- **CPU scheduling** (SRTF/SJF) → parser tabel proses → simulator Gantt + waiting time.
- **Banker's algorithm** → parser Allocation/Need/Available → pencarian safe sequence / x minimum.
- **Shell** → skrip/perintah dijalankan nyata di Bash sandbox; output aktual dipakai untuk memilih opsi.
- **`awk`/`sed`/`sort`** → data uji ditulis ke file sementara lalu pipeline dieksekusi.
- **`find` + nama file newline** → lima opsi diuji pada direktori berisi file dengan newline; hanya opsi yang menghasilkan hitungan benar yang dipilih.
- Fallback: model lokal (Ollama) untuk soal konsep yang tidak punya tool.

Repo GitHub: **`MrEuwn/qwen3.5-2b-sisop-rafa`** (kode agent, verifier, RAG, dataset, Modelfile). Bobot GGUF ada di Hugging Face ini.

---

## 📊 Sumber & komposisi dataset rilis (v3 = 1.338)

| Sumber | Contoh |
|---|---:|
| Modul praktikum + buku OS (v1) | 681 |
| Identitas | 27 |
| Subagent v2 (8 topik) | 415 |
| Guru Qwen4-35B-A3B (10 kategori × 10) | 100 |
| Subagent v3 (5 topik) | 115 |
| **Total** | **1.338** (train 1.270 · valid 68) |

Semua contoh berbentuk chat `system → user → assistant` berbahasa Indonesia. Contoh identitas mengajarkan model menyebut dirinya **Qwen3.5-2B-Sisop-Rafa** dan pembuatnya **Prafasta Raditya Mahendra**.

## ⚠️ Keterbatasan & penggunaan yang bertanggung jawab

- Model **2B** memiliki kapasitas penalaran terbatas; skor murni benchmark kecil sekitar 40–50%. Jangan menjadikannya satu-satunya sumber untuk ujian/izin resmi.
- Untuk soal hitungan, scheduling, paging, deadlock, dan shell: gunakan **verifier/tool** (seperti `agent_os.py` / `os_verifier.py`) dan selalu cek ulang langkah.
- Model dapat berhalusinasi atau menghasilkan jawaban tidak konsisten; selalu verifikasi ke modul/buku.
- Identitas “Prafasta Raditya Mahendra” ditanam lewat 27 contoh latih + system prompt; ini bukan tanda tangan kriptografis. Siapa pun yang memodifikasi system prompt dapat mengubah perilaku identitas.
- Model tidak dilatih dari nol; Qwen3.5-2B dikembangkan Qwen Team (Alibaba) dengan lisensi Apache-2.0. Patuhi lisensi dan atribusi model dasar.
- System prompt tidak boleh dipakai untuk mengklaim bahwa model dasar dibuat oleh fine-tuner.

## 📚 Sitasi

```bibtex
@misc{qwen35_2b_sisop_rafa,
  title  = {Qwen3.5-2B-Sisop-Rafa: Fine-tuned Qwen3.5-2B for Indonesian Operating Systems Study},
  author = {Prafasta Raditya Mahendra},
  year   = {2026},
  note   = {LoRA SFT + sequence-level distillation; GGUF Q8_0 release, renamed from internal v3},
  howpublished = {Hugging Face: https://huggingface.co/mreuwn/qwen3.5-2b-sisop-rafa}
}
```

## 🙏 Kredit

- **Qwen Team / Alibaba Cloud** — model dasar Qwen3.5-2B (Apache-2.0)
- **Abraham Silberschatz, Greg Gagne, Peter B. Galvin** — *Operating System Concepts* (2018) sebagai referensi materi
- **Prafasta Raditya Mahendra** — fine-tuner, pembuat dataset & agent, identitas model
- Unsloth — tooling fine-tuning LoRA
- Guru distilasi: Qwen4-35B-A3B (Apache-2.0) dijalankan via Ollama

---

## 📁 Isi repositori GitHub

Repositori ini berisi kode & dataset; **bobot GGUF (1,87 GiB) diunggah di Hugging Face**:
[`mreuwn/qwen3.5-2b-sisop-rafa`](https://huggingface.co/mreuwn/qwen3.5-2b-sisop-rafa)

```text
README.md                  Model card + sejarah training/distilasi
Modelfile                  Modelfile Ollama (identitas + parameter)
agent_os.py                Router + Bash sandbox + verifier + fallback LLM
os_verifier.py             Verifier paging, SRTF, Banker
rag_os.py                  RAG lokal BM25 atas PDF materi (opsional)
jalankan.bat               Launcher sekali klik (unduh + jalankan llamafile)
data/final_v3/             Dataset rilis v3 (train 1.270, valid 68)
data/benchmark/            Soal benchmark3 + hasil benchmark v3 & agent
```

### ⚡ Jalur sekali klik — llamafile (tanpa Ollama / Python)

Untuk langsung chat di Windows **tanpa install apa pun**, gunakan paket [Release v1.0.0](https://github.com/MrEuwn/qwen3.5-2b-sisop-rafa/releases/tag/v1.0.0):

1. Unduh **`jalankan.bat`** dari root repo ini (taruh di folder mana saja).
2. **Klik dua kali** `jalankan.bat`. Pada run pertama ia mengunduh `qwen3.5-2b-sisop-rafa.llamafile.exe` (±1,92 GiB) dari release, lalu langsung menjalankannya. Run berikutnya memakai file yang sama.

Isi paket: runtime **llamafile v0.10.7 thin** + bobot Q8_0 + default args (`--reasoning off`, `-c 8192`, `--temp 0.2`, `--top-p 0.9`, `--repeat-penalty 1.05`) dalam **satu file `.exe`** mandiri. System prompt identitas sudah disematkan di chat template sebagai default, jadi begitu terbuka model langsung mengenal dirinya **Qwen3.5-2B-Sisop-Rafa** buatan **Prafasta Raditya Mahendra**.

- **SHA-256 `qwen3.5-2b-sisop-rafa.llamafile.exe`:** `8d162426a4426e43641ff32d7955e2e4c120d3af869167e3e780772cc2d67693`
- Windows 10/11 x64, **CPU saja** (runtime thin tanpa CUDA/Vulkan). Chat tampil di terminal; server/web UI lokal tersedia di `http://127.0.0.1:8080`. Butuh koneksi internet hanya saat unduhan pertama.
- Binary tidak ditandatangani; bila SmartScreen muncul pilih **More info → Run anyway** setelah mencocokkan SHA-256.
- Bobot sama dengan GGUF di Hugging Face; khusus kemasan llamafile, tensor gabungan `attn_qkv_gate` / `ssm_beta_alpha` dipecah lossless ke format yang didukung llamafile v0.10.7 dan identitas ditambahkan ke chat template. Lihat [release notes](https://github.com/MrEuwn/qwen3.5-2b-sisop-rafa/releases/tag/v1.0.0) untuk detail.

### Menjalankan agent di laptop

```powershell
# 1. Unduh GGUF dari Hugging Face ke folder ini, lalu:
ollama create qwen3.5-2b-sisop-rafa -f Modelfile

# 2. Tanya satu soal
python agent_os.py tanya "Hitung alamat fisik untuk alamat logis 13500 ..."

# 3. Benchmark3 (10 soal, 1 per 1)
python agent_os.py bench data\benchmark\benchmark3_soal.txt --model qwen3.5-2b-sisop-rafa

# 4. Verifier langsung
python os_verifier.py paging --logical 13500 --page-size 4096 --frames 5,2,7,9,1
python os_verifier.py srtf --procs "P1:0:8,P2:1:4,P3:2:2,P4:4:2"
```

Hasil terukur: **v3 murni 4–5/10 huruf** pada benchmark3; **v3 + `agent_os.py` 10/10 (32,6 detik)**.
