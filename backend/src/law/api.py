"""FastAPI application for deposition summarization."""

import os
import tempfile

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .extractor import DepositionExtractor
from .formatter import JSONFormatter
from .summarizer import summarize_deposition

app = FastAPI(
    title="Deposition Summarizer API",
    description="Convert deposition PDFs into structured JSON summaries",
    version="0.1.0",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.post("/api/summarize-deposition")
async def summarize_deposition_endpoint(file: UploadFile = File(...)):
    """Upload a PDF deposition, get back structured JSON summary table.

    Args:
        file: PDF file upload

    Returns:
        {
            "summaries": [
                {
                    "page_line": "4:7-4:12",
                    "summary": "Officer Bonadurer states his name and confirms...",
                    "subject": "Preliminary Questions",
                    "is_significant_objection": false
                },
                {
                    "page_line": "8:5-10:20",
                    "summary": "Detailed incident timeline spanning multiple pages...",
                    "subject": "Incident Description",
                    "is_significant_objection": false
                },
                ...
            ],
            "total_rows": 42
        }

    Raises:
        HTTPException: If PDF processing or summarization fails
    """
    # Validate file type
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="File must be a PDF")

    pdf_path = None

    try:
        # Step 1: Save uploaded PDF temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            pdf_path = tmp_file.name

        # Step 2: Extract text with line numbers using existing pipeline
        try:
            with DepositionExtractor(pdf_path) as extractor:
                extracted_data = extractor.to_dict(extract_line_numbers=True)
        except Exception as e:
            raise HTTPException(
                status_code=400, detail=f"Failed to extract text from PDF: {str(e)}"
            )

        # Step 3: Format for LLM (creates [page:line] text)
        formatted_text = JSONFormatter.format_for_llm(
            extracted_data,
            numbered_only=True,
            skip_before_examination=True,
            skip_after_certificate=True,
        )

        if not formatted_text.strip():
            raise HTTPException(
                status_code=422, detail="No examination content found in deposition"
            )

        # Step 4: Run LangGraph agent
        try:
            analysis = await summarize_deposition(formatted_text)
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Summarization failed: {str(e)}"
            )

        # Step 5: Convert to frontend-friendly format
        table_data = [
            {
                "page_line": f"{row.page_line_range.start_page}:{row.page_line_range.start_line}-{row.page_line_range.end_page}:{row.page_line_range.end_line}",
                "summary": row.summary,
                "subject": row.subject,
            }
            for row in analysis.summaries
        ]

        return {"summaries": table_data, "total_rows": len(table_data)}

    finally:
        # Cleanup temp file
        if pdf_path and os.path.exists(pdf_path):
            os.unlink(pdf_path)
