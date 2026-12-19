from typing import List
from pydantic import BaseModel, Field
from sentence_transformers import SentenceTransformer, CrossEncoder, util
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

# Load Tier 1 & Tier 2 models once at startup
bi_encoder = SentenceTransformer("all-MiniLM-L6-v2")
cross_encoder = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

# Tier 3 LLM Rubric Scorer
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    temperature=0.0
)

class CriterionScore(BaseModel):
    criterion: str
    max_marks: int
    awarded_marks: int = Field(description="Marks awarded between 0 and max_marks")
    feedback: str = Field(description="Brief justification for the marks awarded")

class GradingResult(BaseModel):
    tier1_bi_encoder_score: float = Field(description="Cosine similarity (0 to 1)")
    tier2_cross_encoder_score: float = Field(description="Raw cross-encoder logit score")
    total_awarded: int
    total_max: int
    breakdown: List[CriterionScore]
    overall_feedback: str

rubric_prompt = ChatPromptTemplate.from_messages([
    ("system", """You are a strict, fair academic grader.
Grade the student's answer strictly against the provided rubric criteria and reference answer.
For each criterion, award an integer between 0 and max_marks, and give a concise reason.
Return the structured grading result."""),
    ("human", """Question: {question}
Reference Answer: {reference_answer}
Rubric:
{rubric_text}

Student Answer: {student_answer}""")
])

grader_chain = rubric_prompt | llm.with_structured_output(GradingResult)

def grade_short_answer(
    question: str,
    reference_answer: str,
    student_answer: str,
    rubric: List[dict]
) -> dict:
    # Tier 1: Bi-Encoder cosine similarity
    emb_ref = bi_encoder.encode(reference_answer, convert_to_tensor=True)
    emb_stu = bi_encoder.encode(student_answer, convert_to_tensor=True)
    bi_score = float(util.cos_sim(emb_ref, emb_stu).item())

    # Tier 2: Cross-Encoder relevance score
    cross_score = float(cross_encoder.predict([(reference_answer, student_answer)])[0])

    # Tier 3: LLM Rubric Scorer
    rubric_text = "\n".join(
        [f"- {r['criterion']} (Max {r['max_marks']} marks)" for r in rubric]
    )
    llm_result = grader_chain.invoke({
        "question": question,
        "reference_answer": reference_answer,
        "rubric_text": rubric_text,
        "student_answer": student_answer
    })

    result_dict = llm_result.model_dump()
    result_dict["tier1_bi_encoder_score"] = round(bi_score, 4)
    result_dict["tier2_cross_encoder_score"] = round(cross_score, 4)
    return result_dict