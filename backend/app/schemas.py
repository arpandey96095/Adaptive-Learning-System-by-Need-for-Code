from typing import List, Literal, Optional
from pydantic import BaseModel, Field

BloomLevel = Literal["Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"]
DifficultyLevel = Literal["Easy", "Medium", "Hard"]

class RubricCriterion(BaseModel):
    criterion: str = Field(description="Specific concept or skill being evaluated")
    max_marks: int = Field(description="Marks allotted for this criterion")

class GeneratedQuestion(BaseModel):
    question: str
    question_type: Literal["mcq", "short_answer"]
    bloom_level: BloomLevel
    difficulty: DifficultyLevel
    topic: str = Field(description="Short topic tag from the chunk")
    # For MCQs
    options: Optional[List[str]] = Field(
        default=None,
        description="4 options (1 correct + 3 plausible distractors) if mcq, else null"
    )
    correct_answer: str = Field(
        description="Exact correct option text (for mcq) or ideal model answer (for short_answer)"
    )
    # For Short Answer Rubric Breakdown
    rubric: Optional[List[RubricCriterion]] = Field(
        default=None,
        description="Marks breakdown totaling 5 marks if short_answer, else null"
    )

class QuestionSet(BaseModel):
    questions: List[GeneratedQuestion]