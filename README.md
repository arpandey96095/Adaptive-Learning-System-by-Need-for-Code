backend file structure

backend/
├── app/
│   ├── __init__.py
│   ├── main.py                # FastAPI entrypoint & endpoints
│   ├── schemas.py             # Pydantic models (Bloom's, MCQs, Rubrics)
│   └── services/
│       ├── __init__.py
│       ├── ingestion.py       # PDF/PPTX/TXT parsing + chunking
│       └── qg_service.py      # LangChain question & distractor generator
├── uploads/                   # Temporary storage for uploaded course files
├── .env                       # API keys
└── requirements.txt



frontend file structure

[ Browser / User (React @ http://localhost:5173) ]
        │
        ├──► Global State: studentId ("arpan_01"), docId, tab, profile, questions
        │
        ├──► 1. Upload Tab
        │       └─► Select PDF/PPTX/TXT
        │       └─► POST /upload (FormData) ──► returns doc_id, total_chunks, preview
        │       └─► Updates docId & unlocks "Continue to Practice Quiz →"
        │
        ├──► 2. Practice Quiz Tab
        │       ├─► Configure: doc_id, chunk_index, difficulty (Auto/Easy/Medium/Hard), MCQs, Short Answer
        │       ├─► POST /generate-questions (JSON) ──► returns { questions: [...] }
        │       ├─► Filter Array by question_type:
        │       │     ├── "mcq" ──────────► Client-side instant grading (green/red + explanation)
        │       │     └── "short_answer" ─► Textarea input ──► POST /grade-answer (JSON)
        │       │                               └─► Renders 3-Tier Breakdown:
        │       │                                     • Rubric Score (awarded / max)
        │       │                                     • Tier 1: Bi-Encoder score
        │       │                                     • Tier 2: Cross-Encoder score
        │       │                                     • Criterion-by-criterion feedback
        │       └─► Auto-triggers GET /student-profile/{student_id} to sync progress
        │
        └──► 3. Progress Tab (Dashboard)
                └─► GET /student-profile/{student_id}
                └─► Renders KPIs (Total Attempts, Overall Accuracy, Recommended Difficulty)
                └─► Renders Progress Bars: Mastery by Topic & Mastery by Bloom Level



Create a google api key, then add into .env file, then do the rest
