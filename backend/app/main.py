import os
import shutil
from typing import List, Optional
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.services.ingestion import extract_text_from_file, chunk_text
from app.services.qg_service import generate_questions
from app.services.grader_service import grade_short_answer
from app.services.db_service import (
    init_db,
    save_document,
    get_document_chunks,
    save_attempt,
    get_student_profile,
)
from app.schemas import QuestionSet

app = FastAPI(title="Adaptive Learning & Grading API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Tighten for production
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Initialize SQLite tables on startup
init_db()

class GenerateRequest(BaseModel):
    doc_id: str
    chunk_index: int = 0
    num_mcqs: int = 2
    num_short: int = 1
    target_difficulty: Optional[str] = None  # Auto-selected if omitted and student_id provided
    student_id: Optional[str] = None

class RubricItem(BaseModel):
    criterion: str
    max_marks: int

class GradeRequest(BaseModel):
    question: str
    reference_answer: str
    student_answer: str
    rubric: List[RubricItem]
    student_id: str = "default_student"
    doc_id: Optional[str] = None
    topic: str = "General"
    bloom_level: str = "Understand"
    difficulty: str = "Medium"

@app.post("/upload")
async def upload_resource(file: UploadFile = File(...)):
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        raw_text = extract_text_from_file(file_path, file.filename)
        chunks = chunk_text(raw_text)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    save_document(file.filename, chunks)
    return {
        "doc_id": file.filename,
        "total_chunks": len(chunks),
        "preview": chunks[0][:250] + "..." if chunks else ""
    }

@app.post("/generate-questions", response_model=QuestionSet)
def create_questions(req: GenerateRequest):
    chunks = get_document_chunks(req.doc_id)
    if not chunks:
        raise HTTPException(status_code=404, detail="Document not found. Upload it first.")
    if req.chunk_index >= len(chunks):
        raise HTTPException(status_code=400, detail=f"chunk_index out of range (max {len(chunks) - 1}).")

    # Adaptive difficulty: use student profile if target_difficulty isn't forced
    difficulty = req.target_difficulty
    if not difficulty:
        if req.student_id:
            profile = get_student_profile(req.student_id)
            difficulty = profile["recommended_difficulty"]
        else:
            difficulty = "Medium"

    return generate_questions(
        context=chunks[req.chunk_index],
        num_mcqs=req.num_mcqs,
        num_short=req.num_short,
        target_difficulty=difficulty
    )

@app.post("/grade-answer")
def grade_answer(req: GradeRequest):
    result = grade_short_answer(
        question=req.question,
        reference_answer=req.reference_answer,
        student_answer=req.student_answer,
        rubric=[r.model_dump() for r in req.rubric]
    )

    save_attempt(
        student_id=req.student_id,
        doc_id=req.doc_id,
        topic=req.topic,
        bloom_level=req.bloom_level,
        difficulty=req.difficulty,
        question=req.question,
        student_answer=req.student_answer,
        score_awarded=result["total_awarded"],
        score_max=result["total_max"],
        tier1_score=result["tier1_bi_encoder_score"],
        tier2_score=result["tier2_cross_encoder_score"],
        overall_feedback=result["overall_feedback"]
    )

    return result

@app.get("/student-profile/{student_id}")
def read_student_profile(student_id: str):
    return get_student_profile(student_id)