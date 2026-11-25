import os
import json
import re
import csv
import io
import html
from typing import List, Literal

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError, field_validator
from pypdf import PdfReader

load_dotenv()
def get_api_key():
    try:
        return st.secrets.get("GEMINI_API_KEY", os.getenv("LLM_API_KEY", ""))
    except Exception:
        return os.getenv("LLM_API_KEY", "")

BLOOM_LEVELS = {
    "C1 – Mengingat": "Mengingat fakta, istilah, atau informasi secara langsung.",
    "C2 – Memahami": "Menjelaskan makna, merangkum, atau menafsirkan konsep.",
    "C3 – Menerapkan": "Menggunakan konsep atau prosedur pada situasi tertentu.",
    "C4 – Menganalisis": "Menguraikan informasi dan menemukan hubungan atau pola.",
    "C5 – Mengevaluasi": "Menilai pilihan atau argumen berdasarkan kriteria.",
    "C6 – Mencipta": "Merancang atau menyusun solusi/ide baru berdasarkan materi.",
}

class QuizQuestion(BaseModel):
    question: str = Field(min_length=8)
    options: List[str] = Field(min_length=4, max_length=4)
    answer: Literal["A", "B", "C", "D"]
    explanation: str = Field(min_length=5)
    bloom_level: str

    @field_validator("options")
    @classmethod
    def four_unique_options(cls, value):
        if len(value) != 4 or len({x.strip().lower() for x in value}) != 4:
            raise ValueError("Harus ada tepat 4 pilihan jawaban yang berbeda.")
        return value

class QuizResult(BaseModel):
    questions: List[QuizQuestion]

def extract_text(uploaded_file):
    if uploaded_file.name.lower().endswith(".pdf"):
        reader = PdfReader(uploaded_file)
        pages = [(page.extract_text() or "") for page in reader.pages]
        return "\n".join(pages).strip()
    return uploaded_file.getvalue().decode("utf-8", errors="ignore").strip()

def make_prompt(material, grade, bloom, count):
    bloom_desc = BLOOM_LEVELS[bloom]
    return f"""
Buat tepat {count} soal pilihan ganda dalam Bahasa Indonesia berdasarkan materi berikut.
Tingkat/kelas: {grade}
Level Taksonomi Bloom: {bloom} — {bloom_desc}

Aturan:
- Gunakan hanya informasi yang didukung materi. Jangan mengarang fakta.
- Setiap soal punya tepat 4 opsi berbeda (A, B, C, D).
- Hanya satu jawaban yang benar.
- Isi answer hanya dengan huruf A, B, C, atau D.
- Berikan penjelasan singkat mengapa jawaban benar.
- Isi bloom_level dengan label persis: {bloom}.
- Hindari soal ambigu, opsi "semua benar", dan opsi "semua salah".
- Keluarkan JSON saja dengan struktur:
{{"questions":[{{"question":"...","options":["...","...","...","..."],"answer":"A","explanation":"...","bloom_level":"{bloom}"}}]}}

MATERI:
{material[:24000]}
"""

def call_model(material, grade, bloom, count, api_key, base_url, model):
    client = OpenAI(api_key=api_key, base_url=base_url or None)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "Kamu adalah asisten guru yang menyusun soal evaluasi secara akurat. Keluarkan JSON valid saja."},
            {"role": "user", "content": make_prompt(material, grade, bloom, count)},
        ],
        temperature=0.2,
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content or ""
    data = json.loads(content)
    result = QuizResult.model_validate(data)
    if len(result.questions) != count:
        raise ValueError(f"AI menghasilkan {len(result.questions)} soal, seharusnya {count}. Coba generate ulang.")
    for q in result.questions:
        if q.bloom_level != bloom:
            raise ValueError("Level Bloom pada salah satu soal tidak sesuai pilihan.")
    return result.questions

def gift_export(questions):
    letters = ["A", "B", "C", "D"]
    out = []
    for i, q in enumerate(questions, 1):
        lines = [f"::Soal {i}:: {q.question} {{",]
        for letter, option in zip(letters, q.options):
            prefix = "=" if letter == q.answer else "~"
            lines.append(f"  {prefix}{option}")
        lines.append("}")
        lines.append(f"// Penjelasan: {q.explanation}")
        out.append("\n".join(lines))
    return "\n\n".join(out)

def moodle_xml_export(questions):
    parts = ['<?xml version="1.0" encoding="UTF-8"?>', '<quiz>']
    for i, q in enumerate(questions, 1):
        parts.append('<question type="multichoice">')
        parts.append(f'<name><text>{html.escape(f"Soal {i}")}</text></name>')
        parts.append(f'<questiontext format="html"><text><![CDATA[{html.escape(q.question)}]]></text></questiontext>')
        parts.append('<single>true</single><shuffleanswers>true</shuffleanswers><answernumbering>ABCD</answernumbering>')
        parts.append(f'<generalfeedback format="html"><text><![CDATA[{html.escape(q.explanation)}]]></text></generalfeedback>')
        for letter, option in zip(["A", "B", "C", "D"], q.options):
            fraction = "100" if letter == q.answer else "0"
            parts.append(f'<answer fraction="{fraction}" format="html"><text><![CDATA[{html.escape(option)}]]></text><feedback><text></text></feedback></answer>')
        parts.append('</question>')
    parts.append('</quiz>')
    return "\n".join(parts)

def review_template_csv(questions):
    s = io.StringIO()
    writer = csv.writer(s)
    writer.writerow(["nomor", "pertanyaan", "jawaban_ai", "penilaian_guru_1", "penilaian_guru_2", "catatan"])
    for i, q in enumerate(questions, 1):
        writer.writerow([i, q.question, q.answer, "", "", ""])
    return s.getvalue()

def review_summary(uploaded):
    text_data = uploaded.getvalue().decode("utf-8-sig", errors="ignore")
    rows = list(csv.DictReader(io.StringIO(text_data)))
    if not rows:
        return None
    reviewed = 0
    accepted = 0
    for row in rows:
        votes = [row.get("penilaian_guru_1", "").strip().lower(), row.get("penilaian_guru_2", "").strip().lower()]
        votes = [v for v in votes if v]
        if votes:
            reviewed += 1
            if all(v in ("terima", "diterima", "accept", "accepted", "ya") for v in votes):
                accepted += 1
    return {"total": len(rows), "reviewed": reviewed, "accepted": accepted,
            "percent": round(accepted / reviewed * 100, 1) if reviewed else 0}

st.title("📝 AI Quiz Generator for Teachers")
st.caption("Buat soal pilihan ganda dari materi PDF atau teks, lalu ekspor ke GIFT atau Moodle XML.")

with st.sidebar:
    st.header("Pengaturan AI")
    api_key = st.text_input("API Key", value=get_api_key(), type="password",
                            help="Masukkan API key penyedia LLM. Kunci hanya digunakan saat sesi ini berjalan.")
    base_url = st.text_input("Base URL API", value=os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1"))
    model = st.text_input("Nama model", value=os.getenv("LLM_MODEL", "llama-3.3-70b-versatile"))
    st.caption("Gunakan penyedia API yang kompatibel dengan format OpenAI. Jangan bagikan API key kepada siapa pun.")

left, right = st.columns([1, 1])
with left:
    st.subheader("1. Masukkan materi")
    uploaded = st.file_uploader("Upload materi PDF atau TXT", type=["pdf", "txt"])
    manual_text = st.text_area("Atau tempel teks materi di sini", height=180,
                               placeholder="Tempel isi materi pelajaran...")
with right:
    st.subheader("2. Atur soal")
    grade = st.selectbox("Tingkat/kelas", ["SD", "SMP", "SMA/SMK", "Perguruan Tinggi", "Umum"])
    bloom = st.selectbox("Level Taksonomi Bloom", list(BLOOM_LEVELS.keys()), index=1)
    count = st.number_input("Jumlah soal", min_value=1, max_value=30, value=5, step=1)
    st.caption(BLOOM_LEVELS[bloom])

material = ""
if uploaded:
    try:
        material = extract_text(uploaded)
    except Exception as e:
        st.error(f"Gagal membaca file: {e}")
if manual_text.strip():
    material = (material + "\n\n" + manual_text).strip()

if uploaded and uploaded.name.lower().endswith(".pdf") and not material:
    st.warning("PDF tidak memiliki teks yang dapat dibaca. Jika PDF berupa hasil scan/foto, ubah ke PDF teks atau tempelkan teksnya.")

if st.button("✨ Generate Soal dengan AI", type="primary", use_container_width=True):
    if not material:
        st.error("Masukkan materi PDF atau teks terlebih dahulu.")
    elif not api_key:
        st.error("Masukkan API key pada panel Pengaturan AI.")
    else:
        with st.spinner("AI sedang menyusun dan memvalidasi soal..."):
            try:
                st.session_state["questions"] = call_model(material, grade, bloom, int(count), api_key, base_url, model)
                st.success(f"Berhasil membuat {len(st.session_state['questions'])} soal.")
            except (json.JSONDecodeError, ValidationError, ValueError) as e:
                st.error(f"Hasil AI belum lolos validasi: {e}")
            except Exception as e:
                st.error(f"Gagal menghubungi AI: {e}")

questions = st.session_state.get("questions", [])
if questions:
    st.divider()
    st.subheader("3. Hasil soal")
    for i, q in enumerate(questions, 1):
        with st.expander(f"Soal {i} — {q.bloom_level}", expanded=(i == 1)):
            st.markdown(f"**{q.question}**")
            for letter, option in zip(["A", "B", "C", "D"], q.options):
                marker = "✅" if letter == q.answer else "　"
                st.write(f"{marker} **{letter}.** {option}")
            st.info(f"**Kunci:** {q.answer}  \n**Penjelasan:** {q.explanation}")

    json_data = json.dumps({"questions": [q.model_dump() for q in questions]}, ensure_ascii=False, indent=2)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.download_button("⬇️ Unduh JSON", json_data, "quiz_questions.json", "application/json", use_container_width=True)
    with c2:
        st.download_button("⬇️ Unduh GIFT", gift_export(questions), "quiz_questions.gift", "text/plain", use_container_width=True)
    with c3:
        st.download_button("⬇️ Unduh Moodle XML", moodle_xml_export(questions), "quiz_questions.xml", "application/xml", use_container_width=True)

    st.download_button("📋 Unduh template penilaian 2 guru (CSV)",
                       review_template_csv(questions), "template_review_guru.csv", "text/csv")

st.divider()
st.subheader("4. Evaluasi oleh guru")
st.write("Unduh template CSV di atas, minta minimal 2 guru menilai setiap soal, lalu isi kolom penilaian dengan 'Terima' atau 'Tolak'. Setelah itu unggah kembali.")
review_file = st.file_uploader("Upload CSV hasil penilaian guru", type=["csv"], key="review_csv")
if review_file:
    summary = review_summary(review_file)
    if summary:
        m1, m2, m3 = st.columns(3)
        m1.metric("Jumlah soal", summary["total"])
        m2.metric("Soal direview", summary["reviewed"])
        m3.metric("Diterima dari yang direview", f'{summary["percent"]}%')
        st.caption(f'{summary["accepted"]} soal diterima penuh dari {summary["reviewed"]} soal yang memiliki penilaian. Untuk memenuhi target proyek, pastikan minimal 50 soal dinilai oleh 2 guru.')
    else:
        st.warning("CSV kosong atau formatnya tidak sesuai template.")

st.caption("Catatan: hasil AI tetap perlu diperiksa guru. Aplikasi ini adalah starter project untuk memenuhi alur utama tugas; kualitas soal bergantung pada materi dan model AI yang dipakai.")
