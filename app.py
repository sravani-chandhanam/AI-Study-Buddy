import streamlit as st
import os
from PyPDF2 import PdfReader
from dotenv import load_dotenv
from openai import OpenAI
import re

# Load API key
load_dotenv()

# OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

st.set_page_config(page_title="AI Study Buddy", layout="centered")
st.title("📚 AI-Powered Study Buddy")

st.write("Upload your study PDF and use AI to summarize, generate MCQs, and ask questions.")

# ---------------- SESSION MEMORY ----------------
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = []

uploaded_file = st.file_uploader("Upload PDF", type=["pdf"])

def extract_text(pdf):
    reader = PdfReader(pdf)
    text = ""
    for page in reader.pages:
        if page.extract_text():
            text += page.extract_text()
    return text

# ---------------- SYSTEM PROMPT ----------------
system_prompt = """
You are an AI Study Assistant.
Use ONLY meaningful, readable study-related content from the document.
Ignore noise, symbols, and unreadable text.
Be clear, brief, and student-friendly.
Do NOT guess.
"""

if uploaded_file:
    document_text = extract_text(uploaded_file)

    if len(document_text) > 12000:
        st.warning("⚠️ Large document detected. Responses may take longer.")

    if not document_text.strip():
        st.error("No readable text found in the PDF.")
    else:
        st.success("✅ PDF loaded successfully!")

        # ================= SUMMARY =================
        if st.button("📄 Summarize Document"):
            with st.spinner("Summarizing document..."):
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": f"Summarize this document clearly for a student:\n{document_text}"}
                    ],
                    temperature=0.2
                )

                st.subheader("📌 Document Summary")
                st.write(response.choices[0].message.content)

        # ================= MCQ GENERATOR =================
        if st.button("📝 Generate MCQs"):
            with st.spinner("Generating MCQs..."):
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": f"""
Generate 5 multiple-choice questions.
Each question must follow this format strictly:

Q1. Question text
A. option
B. option
C. option
D. option
Answer: A/B/C/D

DOCUMENT:
{document_text}
"""}
                    ],
                    temperature=0.3
                )

                st.subheader("📌 Generated MCQs")
                st.write(response.choices[0].message.content)

        # ================= QUIZ MODE (NEW) =================
        if st.button("🎯 Start Quiz"):
            with st.spinner("Preparing quiz..."):
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": f"""
Create 5 quiz questions from the document.
Format exactly as:

Q1. Question
A. option
B. option
C. option
D. option
Answer: A/B/C/D

DOCUMENT:
{document_text}
"""}
                    ],
                    temperature=0.3
                )

                quiz_text = response.choices[0].message.content
                questions = quiz_text.split("Q")[1:]

                st.session_state.quiz_data = []

                for q in questions:
                    opts = re.findall(r"[A-D]\. .*", q)
                    ans = re.search(r"Answer:\s*([A-D])", q)
                    st.session_state.quiz_data.append({
                        "question": "Q" + q.split("\n")[0],
                        "options": opts,
                        "answer": ans.group(1) if ans else ""
                    })

        # ================= QUIZ DISPLAY =================
        if st.session_state.quiz_data:
            st.subheader("🧠 Quiz Time!")
            score = 0

            for idx, q in enumerate(st.session_state.quiz_data):
                st.markdown(f"**{q['question']}**")
                user_ans = st.radio(
                    f"Choose answer for Q{idx+1}",
                    q["options"],
                    key=f"quiz_{idx}"
                )

                if user_ans.startswith(q["answer"]):
                    score += 1

            if st.button("✅ Submit Quiz"):
                st.success(f"🎉 Your Score: {score} / {len(st.session_state.quiz_data)}")

        # ================= QUESTION ANSWERING =================
        question = st.text_input("Ask a question about this document")

        if question:
            with st.spinner("Thinking..."):
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": f"DOCUMENT:\n{document_text}\n\nQUESTION:\n{question}"}
                    ],
                    temperature=0.2
                )

                answer = response.choices[0].message.content
                st.session_state.chat_history.append((question, answer))

                st.subheader("📌 Answer")
                st.write(answer)

        # ================= CHAT HISTORY =================
        if st.session_state.chat_history:
            st.subheader("🕘 Previous Questions")
            for q, a in st.session_state.chat_history[::-1]:
                st.markdown(f"**Q:** {q}")
                st.markdown(f"**A:** {a}")
                st.markdown("---")