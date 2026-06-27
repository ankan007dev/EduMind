import os
import json
from pydantic import BaseModel, Field
from PyPDF2 import PdfReader
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client()

class LessonPlan(BaseModel):
    topic: str
    summary: str
    key_points: list[str]
    quiz_questions: list[dict] = Field(
        description="Structured assessment array matching target multi-type generation requirements."
    )

def extract_text_from_pdf(pdf_path: str) -> str:
    text = ""
    try:
        reader = PdfReader(pdf_path)
        for page in reader.pages:
            content = page.extract_text()
            if content: text += content + "\n"
    except Exception as e:
        print(f"Error reading PDF: {e}")
    return text

def generate_educational_content(raw_text: str, mcq_count: int, short_count: int) -> LessonPlan:
    """Generates precise curriculum plans handling exact instructor-specified MCQ and SAQ counts."""
    if not raw_text.strip():
        raw_text = "Foundational engineering principles and industrial technical paradigms."

    distribution_prompt = f"Generate a customized examination sheet containing exactly {mcq_count} multiple-choice format questions (MCQ) AND exactly {short_count} text-based short answer format questions (Short)."

    prompt = f"""
    You are an expert curriculum designer. Analyze the following text and generate a structured evaluation sheet:
    1. A topic title.
    2. A comprehensive summary.
    3. 4-5 key bullet points.
    4. Questions matching this target distribution metric: {distribution_prompt}
    
    Data Schema Rules:
    - Elements with 'type': 'MCQ' MUST have 4 option strings. 'correct_answer' must match one choice exactly. (Worth 1 mark).
    - Elements with 'type': 'Short' MUST have 'options': []. 'correct_answer' must contain explicit 2-mark evaluation guidelines. (Worth 2 marks).
    
    Source Material:
    \"\"\"{raw_text[:8000]}\"\"\"
    """
    
    native_schema = types.Schema(
        type=types.Type.OBJECT,
        properties={
            "topic": types.Schema(type=types.Type.STRING),
            "summary": types.Schema(type=types.Type.STRING),
            "key_points": types.Schema(type=types.Type.ARRAY, items=types.Schema(type=types.Type.STRING)),
            "quiz_questions": types.Schema(
                type=types.Type.ARRAY,
                items=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "type": types.Schema(type=types.Type.STRING, description="'MCQ' or 'Short'"),
                        "question": types.Schema(type=types.Type.STRING),
                        "options": types.Schema(type=types.Type.ARRAY, items=types.Schema(type=types.Type.STRING)),
                        "correct_answer": types.Schema(type=types.Type.STRING),
                    },
                    required=["type", "question", "options", "correct_answer"]
                )
            )
        },
        required=["topic", "summary", "key_points", "quiz_questions"]
    )
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=native_schema,
            temperature=0.3
        ),
    )
    return LessonPlan.model_validate_json(response.text)

def grade_short_answer(question: str, criteria: str, student_answer: str) -> dict:
    class GradeResult(BaseModel):
        score: int = Field(description="Score awarded: must be 0, 1, or 2.")
        feedback: str = Field(description="A concise 1-2 sentence explanation.")

    prompt = f"""
    You are an academic evaluator scoring a brief explanation worth 2 marks.
    Question: {question}
    Criteria: {criteria}
    Student Answer: "{student_answer}"
    """
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=GradeResult,
            temperature=0.1
        ),
    )
    return json.loads(response.text)