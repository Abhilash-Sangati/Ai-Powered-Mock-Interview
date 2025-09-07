import fitz  # PyMuPDF for PDF extraction
import docx
import google.generativeai as genai
import pyttsx3  # for text-to-speech

# ========== STEP 1: Extract resume text ==========
def extract_text_from_pdf(file_path):
    text = ""
    pdf = fitz.open(file_path)
    for page in pdf:
        text += page.get_text()
    return text

def extract_text_from_docx(file_path):
    doc = docx.Document(file_path)
    return "\n".join([para.text for para in doc.paragraphs])

def extract_resume(file_path):
    if file_path.endswith(".pdf"):
        return extract_text_from_pdf(file_path)
    elif file_path.endswith(".docx"):
        return extract_text_from_docx(file_path)
    else:
        raise ValueError("Unsupported file type. Use PDF or DOCX.")

# ========== STEP 2: Generate Questions with Gemini ==========
def generate_questions(resume_text, num_questions=5):
    prompt = f"""
    You are a technical interviewer. 
    Based on the following resume, generate {num_questions} technical interview questions.
    Resume:
    {resume_text}
    
    Format response as numbered questions only.
    """
    response = model.generate_content(prompt)
    return response.text.strip()

# ========== STEP 3: Speak and Ask Questions ==========
def speak_text(text):
    engine = pyttsx3.init()
    engine.setProperty("rate", 160)  # speed of speech
    engine.setProperty("volume", 1.0)  # max volume
    engine.say(text)
    engine.runAndWait()

def conduct_interview(questions):
    answers = {}
    print("\n===== Mock Interview =====\n")
    for i, q in enumerate(questions.split("\n"), 1):
        print(f"Q{i}: {q}")
        speak_text(q)  # 👈 Reads question aloud
        ans = input("Your Answer: ")
        answers[q] = ans
        print()
    return answers

# ========== MAIN ==========
if __name__ == "__main__":
    # 1. Configure Gemini API
    genai.configure(api_key="AIzaSyBGe5pHUgQAlMY6cEAtvnUoalDW7-hHw2s")
    model = genai.GenerativeModel("gemini-1.5-flash")

    # 2. Extract resume text
    resume_file = "resume.pdf"   # <-- change to your file
    resume_text = extract_resume(resume_file)

    # 3. Generate interview questions
    questions = generate_questions(resume_text, num_questions=5)

    # 4. Conduct interview with voice
    user_answers = conduct_interview(questions)

    # 5. Print summary
    print("\n===== Interview Summary =====\n")
    for q, a in user_answers.items():
        print(f"Q: {q}\nA: {a}\n")
