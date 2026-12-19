import fitz  # PyMuPDF
from pptx import Presentation
from langchain_text_splitters import RecursiveCharacterTextSplitter

def extract_text_from_file(file_path: str, filename: str) -> str:
    ext = filename.lower().split(".")[-1]
    text_parts = []

    if ext == "pdf":
        with fitz.open(file_path) as doc:
            for page in doc:
                text_parts.append(page.get_text("text"))
    elif ext == "pptx":
        prs = Presentation(file_path)
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    text_parts.append(shape.text.strip())
    elif ext == "txt":
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text_parts.append(f.read())
    else:
        raise ValueError(f"Unsupported file type: .{ext}. Upload PDF, PPTX, or TXT.")

    return "\n\n".join(text_parts)

def chunk_text(text: str, chunk_size: int = 1200, chunk_overlap: int = 200) -> list[str]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    return splitter.split_text(text)