import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from app.schemas import QuestionSet

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    temperature=0.3
)

structured_llm = llm.with_structured_output(QuestionSet)

prompt = ChatPromptTemplate.from_messages([
    ("system", (
        "You are an expert university assessment designer. Generate practice questions "
        "strictly grounded in the provided course excerpt.\n"
        "Rules:\n"
        "1. Label every question with its exact Bloom's Taxonomy level and Difficulty.\n"
        "2. For 'mcq', generate 1 clearly correct answer and 3 plausible distractors based on common misconceptions.\n"
        "3. For 'short_answer', provide a concise ideal model answer and a rubric breakdown summing to 5 marks.\n"
        "4. Vary difficulty and Bloom's levels across the set."
    )),
    ("human", (
        "Course Content:\n{context}\n\n"
        "Generate exactly {num_mcqs} MCQ(s) and {num_short} short-answer question(s). "
        "Focus on difficulty target: {target_difficulty}."
    ))
])

qg_chain = prompt | structured_llm

def generate_questions(context: str, num_mcqs: int = 2, num_short: int = 1, target_difficulty: str = "Medium") -> QuestionSet:
    return qg_chain.invoke({
        "context": context,
        "num_mcqs": num_mcqs,
        "num_short": num_short,
        "target_difficulty": target_difficulty
    })