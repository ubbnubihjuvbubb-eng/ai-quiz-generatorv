# AI Quiz Generator for Teachers

An AI-powered web application built with **Streamlit** and the **Google Gemini API** to help educators automatically generate curriculum-aligned multiple-choice questions from PDF and TXT teaching materials.

## Live Links
* **Live Web Application:** [AI Quiz Generator on Streamlit](https://ai-quiz-generatorv-k5jihmdfmm3dnkoysypvbb.streamlit.app/)
* **Video Demonstration:** [Watch on YouTube](https://youtu.be/-icmf19RLbw)

## Key Features
* **Document Ingestion:** Extracts text directly from uploaded `.pdf` and `.txt` files.
* **Pedagogical Controls:** Supports grade/class level targeting and **Bloom's Taxonomy cognitive levels (C1–C6)**.
* **Structured Output Validation:** Enforces strict JSON schema validation to ensure reliable question stems, options, answer keys, and explanations.
* **LMS Export:** One-click export to **GIFT** and **Moodle XML** formats for seamless import into Moodle and other LMS platforms.

## Tech Stack
* **Frontend & Web Framework:** Python, Streamlit
* **LLM & Structured Output:** Google Gemini API, Pydantic
* **Document Processing:** PyPDF / PDFPlumber

## Local Installation & Setup
1. Clone this repository:
   ```bash
   git clone [https://github.com/ubbnubihjuvbubb-eng/ai-quiz-generatorv.git](https://github.com/ubbnubihjuvbubb-eng/ai-quiz-generatorv.git)
   cd ai-quiz-generatorv/ai_quiz_generator
