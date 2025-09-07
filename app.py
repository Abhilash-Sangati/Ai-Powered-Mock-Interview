import os
import tempfile
import numpy as np
import streamlit as st
import fitz  # PyMuPDF
import docx
import google.generativeai as genai
from gtts import gTTS
from dotenv import load_dotenv
import io
import speech_recognition as sr

# Audio Recorder
from st_audiorec import st_audiorec

# ========= Load API key =========
load_dotenv()
genai.configure(api_key=os.getenv("API_KEY"))
model = genai.GenerativeModel("gemini-1.5-flash")

# ========= STEP 1: Extract resume text =========
def extract_text_from_pdf(file_path):
    text = ""
    pdf = fitz.open(file_path)
    for page in pdf:
        text += page.get_text()
    return text

def extract_text_from_docx(file_path):
    doc = docx.Document(file_path)
    return "\n".join([para.text for para in doc.paragraphs])

def extract_resume(uploaded_file):
    if uploaded_file.name.endswith(".pdf"):
        with open("temp.pdf", "wb") as f:
            f.write(uploaded_file.read())
        return extract_text_from_pdf("temp.pdf")
    elif uploaded_file.name.endswith(".docx"):
        with open("temp.docx", "wb") as f:
            f.write(uploaded_file.read())
        return extract_text_from_docx("temp.docx")
    else:
        st.error("Unsupported file type. Please upload PDF or DOCX.")
        return ""

# ========= STEP 2: Generate Questions with Gemini =========
def generate_questions(resume_text, num_questions=5):
    prompt = f"""
    You are a technical interviewer. 
    Based on the following resume, generate {num_questions} technical interview questions.

    Resume:
    {resume_text}

    Format the response so that EACH question is separated by "|||".
    """
    response = model.generate_content(prompt)
    raw_text = response.text.strip()
    questions = [q.strip() for q in raw_text.split("|||") if q.strip()]
    return questions

# ========= Evaluate answers (multi-metric) =========
def evaluate_answers(questions, user_answers):
    results = []
    for q, ans in user_answers.items():
        if not ans.strip():
            results.append((q, ans, 0, 0, 0, 0))
            continue

        prompt = f"""
        Evaluate the following interview answer on four aspects:
        1. Vocabulary (clarity and richness)
        2. Technical Knowledge (keywords, correctness)
        3. Structure & Way of Answering (organized response)
        4. Overall Relevance

        Question: {q}
        Answer: {ans}

        Give a score out of 10 for each category in the format:
        VOCAB: X, TECH: Y, STRUCTURE: Z, RELEVANCE: W
        """
        response = model.generate_content(prompt).text.strip()
        # Simple parsing
        try:
            parts = {p.split(":")[0].strip().upper(): int(p.split(":")[1].strip()) for p in response.split(",")}
            vocab = parts.get("VOCAB", 0)
            tech = parts.get("TECH", 0)
            struct = parts.get("STRUCTURE", 0)
            rel = parts.get("RELEVANCE", 0)
        except:
            vocab = tech = struct = rel = 0

        results.append((q, ans, vocab, tech, struct, rel))
    return results

# ========= MAIN APP =========
def main():
    st.title("🎤 AI-Powered Mock Interview")
    st.write("Upload your resume and answer AI-generated interview questions one by one using your microphone.")

    uploaded_file = st.file_uploader("Upload Resume (PDF/DOCX)", type=["pdf", "docx"])

    if uploaded_file:
        resume_text = extract_resume(uploaded_file)

        if st.button("Generate Interview Questions"):
            if resume_text:
                st.session_state["questions"] = generate_questions(resume_text, num_questions=5)
                st.session_state["current_q"] = 0
                st.session_state["answers"] = {}
                st.session_state["finished"] = False

    if "questions" in st.session_state and st.session_state["questions"]:
        q_index = st.session_state["current_q"]
        questions = st.session_state["questions"]

        if q_index < len(questions):
            question = questions[q_index]

            st.subheader(f"Question {q_index + 1}")
            st.write(f"**{question}**")

            # ==== TTS: Read Question Automatically ====
            tts = gTTS(text=question, lang="en")
            tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
            tts.save(tmp_file.name)
            st.audio(tmp_file.name, format="audio/mp3", start_time=0)

            # ==== Record Answer ====
            st.write("🎙️ Record your answer below and stop when finished:")
            wav_audio = st_audiorec()

            text_answer = ""
            if wav_audio is not None:
                recognizer = sr.Recognizer()
                with sr.AudioFile(io.BytesIO(wav_audio)) as source:
                    audio = recognizer.record(source)
                    try:
                        text_answer = recognizer.recognize_google(audio)
                        st.success(f"✅ Transcribed Answer: {text_answer}")
                    except sr.UnknownValueError:
                        st.error("Could not understand audio.")
                    except sr.RequestError:
                        st.error("API error during speech recognition.")

            if text_answer:
                st.session_state["answers"][question] = text_answer

            # Buttons
            if q_index < len(questions) - 1:
                if st.button("Next ➡️"):
                    st.session_state["current_q"] += 1
                    st.rerun()
            else:
                if st.button("Finish ✅"):
                    st.session_state["finished"] = True
                    st.rerun()

        # ===== Show Summary after Finish =====
        if st.session_state.get("finished", False):
            st.success("✅ Interview Completed! Here’s your summary:")

            results = evaluate_answers(st.session_state["questions"], st.session_state["answers"])

            for q, a, vocab, tech, struct, rel in results:
                st.markdown(f"**Q:** {q}")
                st.markdown(f"**A:** {a if a else 'No answer provided'}")
                st.progress(vocab / 10.0, text=f"📝 Vocabulary: {vocab}/10")
                st.progress(tech / 10.0, text=f"💻 Technical Knowledge: {tech}/10")
                st.progress(struct / 10.0, text=f"📑 Structure: {struct}/10")
                st.progress(rel / 10.0, text=f"🎯 Relevance: {rel}/10")
                st.markdown("---")

            total_q = len(results)
            overall = np.mean([np.mean([vocab, tech, struct, rel]) for _, _, vocab, tech, struct, rel in results])
            st.info(f"🏆 Overall Score: {overall:.1f} / 10 across {total_q} questions")

# ========= MAIN =========
if __name__ == "__main__":
    main()
