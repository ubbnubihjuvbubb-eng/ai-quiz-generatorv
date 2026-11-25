# AI Quiz Generator for Teachers

Aplikasi web Python + Streamlit untuk membuat soal pilihan ganda dari materi PDF/TXT menggunakan LLM API yang kompatibel dengan OpenAI.

## Fitur
- Upload PDF atau TXT, atau tempel teks materi.
- Pengaturan tingkat/kelas, level Taksonomi Bloom C1–C6, dan jumlah soal.
- Output JSON tervalidasi dengan Pydantic.
- Setiap soal memiliki 4 opsi, 1 jawaban benar, penjelasan, dan label Bloom.
- Ekspor JSON, GIFT, dan Moodle XML.
- Template CSV untuk penilaian dua guru dan ringkasan persentase penerimaan.

## Persiapan Windows
1. Install Python 3.10 atau lebih baru dan VS Code.
2. Ekstrak ZIP proyek.
3. Buka folder `ai_quiz_generator` di VS Code.
4. Buka Terminal > New Terminal.
5. Jalankan:

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Jika perintah `python` tidak dikenali, coba `py` sebagai pengganti `python`.

## Menjalankan aplikasi
Setelah `streamlit run app.py`, buka alamat lokal yang muncul di terminal (biasanya http://localhost:8501).

Masukkan API key pada panel kiri. Aplikasi menggunakan API yang kompatibel dengan OpenAI. Contoh default base URL diarahkan ke Groq; periksa dokumentasi penyedia API untuk model dan kebijakan terbaru. API key bersifat rahasia dan jangan dimasukkan ke GitHub.

Alternatif: salin `.env.example` menjadi `.env`, lalu isi `LLM_API_KEY`, `LLM_BASE_URL`, dan `LLM_MODEL`. File `.env` sudah diabaikan oleh Git.

## Alur evaluasi dosen
1. Generate sekurang-kurangnya 50 soal (bisa dibuat dalam beberapa batch).
2. Unduh template penilaian CSV.
3. Minta minimal dua guru menilai setiap soal dengan `Terima` atau `Tolak` pada kolom masing-masing.
4. Unggah CSV untuk melihat persentase soal yang diterima.
5. Simpan bukti pengujian dan dokumentasikan hasilnya dalam laporan.

## Catatan
- PDF hasil scan/foto mungkin tidak bisa diekstrak karena aplikasi ini belum memakai OCR.
- AI dapat menghasilkan kekeliruan. Periksa semua soal dan kunci jawaban sebelum digunakan.
- Beberapa penyedia API mungkin tidak mendukung `response_format` JSON. Jika terjadi error, gunakan model/penyedia yang mendukung JSON mode.
- Untuk publikasi, gunakan Streamlit Community Cloud atau hosting Python lain. Atur API key sebagai secret/environment variable, bukan di kode.
