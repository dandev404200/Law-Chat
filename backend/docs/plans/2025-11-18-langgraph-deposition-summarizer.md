# LangGraph Deposition Summarizer Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a FastAPI endpoint that uses LangGraph with structured output to convert deposition transcripts into JSON summary tables for frontend rendering.

**Architecture:** Single-agent LangGraph system with Pydantic structured output. Agent receives `[page:line]` formatted text from existing extractor/formatter pipeline and returns JSON with adaptive summary rows, LLM-generated categories, and intelligent objection filtering.

**Tech Stack:** 
- FastAPI (web framework)
- LangGraph + LangChain (agent framework)
- OpenAI GPT-4o (LLM)
- Pydantic v2 (schema validation)
- Existing: PyMuPDF extraction pipeline

---

## Task 2: Create Pydantic Schemas

**Files:**
- Create: `src/law/schemas.py`

**Implementation:**

Create `src/law/schemas.py` with the following content:

```python
"""Pydantic schemas for deposition summarization."""

from pydantic import BaseModel, Field


class LocationReference(BaseModel):
    """A single [page:line] location in the transcript."""
    
    page: int = Field(description="Page number")
    line: int = Field(description="Line number on that page")


class SummaryRow(BaseModel):
    """One row in the summary table."""
    
    page_line_references: list[LocationReference] = Field(
        description="All [page:line] locations covered by this summary. For multi-line testimony, include all relevant references."
    )
    summary: str = Field(
        description="Concise summary of the testimony or exchange (2-4 sentences). Break long exchanges into logical sub-topics."
    )
    subject: str = Field(
        description="LLM-generated category describing the topic (e.g., 'Background & Employment', 'Incident Timeline - Arrival', 'Use of Force Description')"
    )
    is_significant_objection: bool = Field(
        default=False,
        description="True if this row summarizes a significant objection or procedural issue (not routine 'object to form')"
    )


class DepositionAnalysis(BaseModel):
    """Complete structured output from the agent."""
    
    summaries: list[SummaryRow] = Field(
        description="All summary rows extracted from the deposition. Number of rows varies based on testimony complexity."
    )
    total_rows: int = Field(
        description="Count of summary rows"
    )
```

**Verify:**

Run: `python -c "from src.law.schemas import LocationReference, SummaryRow, DepositionAnalysis; print('✓ Schemas imported successfully')"`

Expected output: `✓ Schemas imported successfully`

**Commit:**

```bash
git add src/law/schemas.py
git commit -m "feat: add Pydantic schemas for deposition analysis"
```

---

## Task 3: Create LangGraph Agent Module

**Files:**
- Create: `src/law/agent.py`
- Create: `.env.example`
- Modify: `.gitignore`

**Step 1: Create .env.example for API key documentation**

Create `.env.example`:

```
# OpenAI API Key for LangGraph agent
OPENAI_API_KEY=sk-your-api-key-here
```

**Step 2: Add .env to .gitignore**

Run: `echo ".env" >> .gitignore`

**Step 3: Create agent module**

Create `src/law/agent.py`:

```python
"""LangGraph agent for deposition summarization."""

import os
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langchain.agents.structured_output import ProviderStrategy
from .schemas import DepositionAnalysis


DEPOSITION_SUMMARIZER_PROMPT = """You are an expert legal analyst specializing in deposition transcript summarization.

Your task is to extract key testimony into a structured table with [page:line] references.

RULES:

1. **Adaptive granularity**: Create as many summary rows as needed based on testimony complexity. Sparse sections get fewer rows, detailed testimony gets more.

2. **Break long exchanges into sub-topics**: When testimony spans 30+ lines on a single topic, split into logical sub-sections (e.g., "Incident Timeline - Arrival at scene", "Incident Timeline - Initial contact", "Incident Timeline - Use of force").

3. **Include ALL relevant [page:line] references**: If a summary covers lines [5:10] through [5:45], include all those references.

4. **LLM-generated subject categories**: Create natural category names that reflect the content (e.g., "Background & Training", "Policy Violations Alleged", "Witness Credibility Issues").

5. **Filter objections intelligently**:
   - EXCLUDE routine objections ("Object to form", "Object to foundation")
   - INCLUDE significant objections that reveal legal strategy, admissibility issues, or witness evasion
   - Mark included objections with is_significant_objection=True

6. **Exclude irrelevant content**: Skip attorney sidebars, off-record discussions, and purely administrative exchanges unless legally significant.

7. **Preserve substantive Q&A**: Focus on witness answers, admissions, contradictions, and factual testimony.

OUTPUT FORMAT:
Return structured JSON with all summary rows. Each row must have:
- page_line_references: List of all [page:line] locations
- summary: 2-4 sentence summary
- subject: Natural category name
- is_significant_objection: True only for significant procedural issues
"""


def create_summarizer_agent():
    """Create the LangGraph agent with structured output.
    
    Returns:
        Configured LangGraph agent
        
    Raises:
        ValueError: If OPENAI_API_KEY environment variable is not set
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY environment variable is required. "
            "Set it in your environment or .env file."
        )
    
    # Initialize model
    model = ChatOpenAI(
        model="gpt-4o",
        temperature=0.1,  # Low temp for consistent legal analysis
        api_key=api_key
    )
    
    # Create agent with structured output
    agent = create_agent(
        model=model,
        tools=[],  # No tools needed - pure text analysis
        responseFormat=ProviderStrategy(DepositionAnalysis),
        systemPrompt=DEPOSITION_SUMMARIZER_PROMPT
    )
    
    return agent
```

**Verify:**

Run: `OPENAI_API_KEY=test-key python -c "from src.law.agent import create_summarizer_agent; agent = create_summarizer_agent(); print('✓ Agent created successfully')"`

Expected output: `✓ Agent created successfully`

**Commit:**

```bash
git add src/law/agent.py .env.example .gitignore
git commit -m "feat: add LangGraph agent with structured output"
```

---

## Task 4: Create Summarizer Service

**Files:**
- Create: `src/law/summarizer.py`

**Implementation:**

Create `src/law/summarizer.py`:

```python
"""Deposition summarization service with chunking support."""

from .agent import create_summarizer_agent
from .schemas import DepositionAnalysis


def chunk_if_needed(formatted_text: str, max_tokens: int = 100000) -> list[str]:
    """Split document into chunks if it exceeds token limit.
    
    Args:
        formatted_text: Text with [page:line] formatting
        max_tokens: Maximum tokens per chunk (default: 100K)
        
    Returns:
        List of text chunks (single item if no chunking needed)
    """
    # Rough estimate: 1 token ≈ 4 characters
    estimated_tokens = len(formatted_text) / 4
    
    if estimated_tokens <= max_tokens:
        return [formatted_text]  # No chunking needed
    
    # Split on page boundaries to maintain context
    chunks = []
    current_chunk = ""
    
    for line in formatted_text.split('\n'):
        # Start new chunk at page boundaries when approaching limit
        if len(current_chunk) > (max_tokens * 3.5) and line.startswith('[') and ':1]' in line:
            chunks.append(current_chunk)
            current_chunk = line + '\n'
        else:
            current_chunk += line + '\n'
    
    if current_chunk:
        chunks.append(current_chunk)
    
    return chunks


async def summarize_deposition(formatted_text: str) -> DepositionAnalysis:
    """Run agent with automatic chunking for long documents.
    
    Args:
        formatted_text: Deposition text with [page:line] formatting
        
    Returns:
        DepositionAnalysis with all summary rows
    """
    agent = create_summarizer_agent()
    chunks = chunk_if_needed(formatted_text)
    
    if len(chunks) == 1:
        # Single pass - most common case
        result = await agent.ainvoke({
            "messages": [{
                "role": "user",
                "content": f"Analyze this deposition transcript:\n\n{formatted_text}"
            }]
        })
        return result.structuredResponse
    
    else:
        # Multi-chunk processing - merge results
        all_summaries = []
        
        for i, chunk in enumerate(chunks):
            result = await agent.ainvoke({
                "messages": [{
                    "role": "user",
                    "content": f"Analyze this section of a deposition (part {i+1}/{len(chunks)}):\n\n{chunk}"
                }]
            })
            all_summaries.extend(result.structuredResponse.summaries)
        
        # Return merged analysis
        return DepositionAnalysis(
            summaries=all_summaries,
            total_rows=len(all_summaries)
        )
```

**Verify:**

Run: `python -c "from src.law.summarizer import chunk_if_needed; chunks = chunk_if_needed('[4:5] Test'); print(f'✓ Chunking works: {len(chunks)} chunk(s)')"`

Expected output: `✓ Chunking works: 1 chunk(s)`

**Commit:**

```bash
git add src/law/summarizer.py
git commit -m "feat: add summarizer service with chunking support"
```

---

## Task 5: Create FastAPI Application

**Files:**
- Create: `src/law/api.py`

**Implementation:**

Create `src/law/api.py`:

```python
"""FastAPI application for deposition summarization."""

from fastapi import FastAPI, UploadFile, HTTPException, File
from pathlib import Path
import tempfile
import os

from .extractor import DepositionExtractor
from .formatter import JSONFormatter
from .summarizer import summarize_deposition


app = FastAPI(
    title="Deposition Summarizer API",
    description="Convert deposition PDFs into structured JSON summaries",
    version="0.1.0"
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
                    "page_line": "[4:7], [4:8], [4:9]",
                    "summary": "Officer Bonadurer states his name and confirms...",
                    "subject": "Preliminary Questions",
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
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(
            status_code=400,
            detail="File must be a PDF"
        )
    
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
                status_code=400,
                detail=f"Failed to extract text from PDF: {str(e)}"
            )
        
        # Step 3: Format for LLM (creates [page:line] text)
        formatted_text = JSONFormatter.format_for_llm(
            extracted_data,
            numbered_only=True,
            skip_before_examination=True,
            skip_after_certificate=True
        )
        
        if not formatted_text.strip():
            raise HTTPException(
                status_code=422,
                detail="No examination content found in deposition"
            )
        
        # Step 4: Run LangGraph agent
        try:
            analysis = await summarize_deposition(formatted_text)
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Summarization failed: {str(e)}"
            )
        
        # Step 5: Convert to frontend-friendly format
        table_data = [
            {
                "page_line": ", ".join([f"[{ref.page}:{ref.line}]" for ref in row.page_line_references]),
                "summary": row.summary,
                "subject": row.subject,
                "is_significant_objection": row.is_significant_objection
            }
            for row in analysis.summaries
        ]
        
        return {
            "summaries": table_data,
            "total_rows": len(table_data)
        }
        
    finally:
        # Cleanup temp file
        if pdf_path and os.path.exists(pdf_path):
            os.unlink(pdf_path)
```

**Verify:**

Run: `python -c "from src.law.api import app; print(f'✓ FastAPI app created: {app.title}')"`

Expected output: `✓ FastAPI app created: Deposition Summarizer API`

**Commit:**

```bash
git add src/law/api.py
git commit -m "feat: add FastAPI endpoint for deposition summarization"
```

---

## Task 6: Create Run Script and Documentation

**Files:**
- Create: `run_api.py`
- Create: `README_API.md`

**Step 1: Create run script**

Create `run_api.py`:

```python
"""Run the FastAPI development server."""

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "src.law.api:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
```

**Step 2: Create API documentation**

Create `README_API.md`:

```markdown
# Deposition Summarizer API

FastAPI service that converts deposition PDF transcripts into structured JSON summaries using LangGraph.

## Setup

### 1. Install Dependencies

```bash
uv sync
```

### 2. Set OpenAI API Key

Create a `.env` file in the project root:

```bash
OPENAI_API_KEY=sk-your-api-key-here
```

Or export it in your shell:

```bash
export OPENAI_API_KEY=sk-your-api-key-here
```

### 3. Run the Server

```bash
python run_api.py
```

Server runs at: http://localhost:8000

API Documentation (Swagger): http://localhost:8000/docs

## API Endpoints

### Health Check

```bash
GET /health
```

**Response:**
```json
{
  "status": "healthy"
}
```

### Summarize Deposition

```bash
POST /api/summarize-deposition
```

**Request:**
- Content-Type: `multipart/form-data`
- Body: `file` (PDF file)

**Example with curl:**

```bash
curl -X POST "http://localhost:8000/api/summarize-deposition" \
  -F "file=@/path/to/deposition.pdf"
```

**Response:**

```json
{
  "summaries": [
    {
      "page_line": "[4:7], [4:8]",
      "summary": "Officer Bonadurer introduces himself and spells his last name.",
      "subject": "Preliminary Questions",
      "is_significant_objection": false
    },
    {
      "page_line": "[5:15], [5:16], [5:17]",
      "summary": "Witness confirms understanding of oath and ability to provide truthful testimony.",
      "subject": "Oath and Ground Rules",
      "is_significant_objection": false
    }
  ],
  "total_rows": 2
}
```

**Error Responses:**

- `400`: Invalid PDF or file format
- `422`: No examination content found in PDF
- `500`: Summarization or extraction failed

## Architecture

### Pipeline Flow

```
PDF Upload → extractor.py → formatter.py → [page:line] text → LangGraph Agent → JSON Summary
```

### Components

1. **DepositionExtractor** (`src/law/extractor.py`): Extracts text with line numbers from PDF
2. **JSONFormatter** (`src/law/formatter.py`): Formats extracted data as `[page:line]` text
3. **LangGraph Agent** (`src/law/agent.py`): GPT-4o agent with structured output
4. **Summarizer Service** (`src/law/summarizer.py`): Handles chunking and agent invocation
5. **FastAPI App** (`src/law/api.py`): HTTP endpoint

### Features

- **Adaptive granularity**: Creates variable number of summary rows based on testimony complexity
- **Sub-topic breaking**: Splits long testimony exchanges into logical sections
- **Intelligent objection filtering**: Excludes routine objections, includes significant ones
- **LLM-generated categories**: Natural subject classification
- **Automatic chunking**: Handles very long depositions (>100K tokens)

## Development

### Project Structure

```
src/law/
├── __init__.py
├── extractor.py      # PDF text extraction
├── formatter.py      # [page:line] formatting
├── schemas.py        # Pydantic models
├── agent.py          # LangGraph agent
├── summarizer.py     # Summarization service
└── api.py            # FastAPI app
```

### Environment Variables

- `OPENAI_API_KEY`: Required for LangGraph agent

### Tech Stack

- **FastAPI**: Web framework
- **LangGraph + LangChain**: Agent framework
- **OpenAI GPT-4o**: LLM for summarization
- **Pydantic v2**: Schema validation
- **PyMuPDF**: PDF extraction

## Cost Estimation

GPT-4o pricing (as of 2024):
- Input: ~$2.50 per 1M tokens
- Output: ~$10 per 1M tokens

Typical deposition (2K lines, ~20K tokens):
- Input cost: ~$0.05
- Output cost: ~$0.10 (assuming ~10K tokens output)
- **Total: ~$0.15 per deposition**

Very long deposition (10K lines, ~100K tokens):
- Input cost: ~$0.25
- Output cost: ~$0.50
- **Total: ~$0.75 per deposition**

## Monitoring

Key metrics to track in production:

- Summary row counts (average per page)
- API latency (alert if >60s)
- Zero-summary responses (extraction failures)
- LLM token usage
- Error rates by type (400, 422, 500)

## Manual Testing

### Start the server

```bash
python run_api.py
```

### Test health endpoint

```bash
curl http://localhost:8000/health
```

### Test summarization (with real PDF)

```bash
curl -X POST "http://localhost:8000/api/summarize-deposition" \
  -F "file=@data/input/ronald_bonadurer_deposition_transcript.pdf" \
  | jq .
```

### View API documentation

Open http://localhost:8000/docs in your browser to see interactive Swagger UI.
```

**Step 3: Test that server starts**

Run: `python run_api.py` (in background, Ctrl+C to stop after verification)

Expected: Server starts successfully on http://0.0.0.0:8000

**Commit:**

```bash
git add run_api.py README_API.md
git commit -m "docs: add API run script and documentation"
```

---

## Task 7: Final Verification

**Step 1: Verify all imports work**

Run: 
```bash
python -c "
from src.law.schemas import DepositionAnalysis
from src.law.agent import create_summarizer_agent
from src.law.summarizer import summarize_deposition
from src.law.api import app
print('✓ All modules import successfully')
"
```

Expected output: `✓ All modules import successfully`

**Step 2: Start server and test health endpoint**

Run server: `python run_api.py` (background)

Test: `curl http://localhost:8000/health`

Expected response: `{"status":"healthy"}`

Stop server: Ctrl+C

**Step 3: View API documentation**

Run server: `python run_api.py` (background)

Visit: http://localhost:8000/docs

Expected: Swagger UI shows two endpoints (/health and /api/summarize-deposition)

Stop server: Ctrl+C

**Step 4: Update main README with API reference**

If `README.md` exists, add:

```markdown
## API Service

For the FastAPI deposition summarization service, see [README_API.md](README_API.md).

Quick start:
```bash
# Set API key
export OPENAI_API_KEY=sk-your-key

# Run server
python run_api.py

# Visit API docs
open http://localhost:8000/docs
```

**Step 5: Final commit**

```bash
git add README.md
git commit -m "docs: add API reference to main README"
```

**Step 6: Create release tag**

```bash
git tag -a v0.2.0 -m "Add LangGraph deposition summarizer API"
git push origin v0.2.0
```

---

## Summary

You now have a complete LangGraph-based deposition summarizer with:

✅ Pydantic schemas for structured output (`src/law/schemas.py`)  
✅ LangGraph agent with GPT-4o (`src/law/agent.py`)  
✅ Summarizer service with chunking (`src/law/summarizer.py`)  
✅ FastAPI endpoint (`src/law/api.py`)  
✅ Integration with existing extraction pipeline  
✅ API documentation and run script

**Next Steps:**

1. Test with real depositions to evaluate summary quality
2. Tune the system prompt based on legal expert feedback
3. Add frontend integration
4. Set up monitoring and logging in production
5. Consider caching for repeated summarization requests

**Key Files:**

- `src/law/api.py` - Main FastAPI application
- `src/law/agent.py` - LangGraph agent configuration
- `src/law/summarizer.py` - Core summarization logic
- `run_api.py` - Development server
- `README_API.md` - Complete API documentation

**Usage:**

```bash
# Development server
python run_api.py

# Test with real PDF (requires OPENAI_API_KEY)
export OPENAI_API_KEY=sk-your-key-here
curl -X POST "http://localhost:8000/api/summarize-deposition" \
  -F "file=@data/input/ronald_bonadurer_deposition_transcript.pdf"
```

**File Summary:**

| File | Purpose | LOC |
|------|---------|-----|
| `src/law/schemas.py` | Pydantic models | ~40 |
| `src/law/agent.py` | LangGraph agent setup | ~70 |
| `src/law/summarizer.py` | Chunking & orchestration | ~60 |
| `src/law/api.py` | FastAPI endpoints | ~90 |
| `run_api.py` | Dev server | ~10 |
| **Total** | | **~270 LOC** |
