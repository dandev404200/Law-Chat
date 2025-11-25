# Deposition Summarizer Design

**Date:** 2025-11-18  
**Approach:** Single-agent LangGraph with structured output  
**Input:** Formatted deposition text with `[page:line]` citations  
**Output:** JSON table for frontend rendering

---

## 1. Architecture Overview

### Approach
Single-agent architecture using LangGraph with structured output (based on LanggraphTrial1Helper.md)

### Why This Approach
- Example transcript (2,038 lines, ~20K tokens) fits comfortably in modern LLM context windows
- Structured output guarantees JSON format for frontend
- Simpler than multi-agent routing - one API call, immediate response
- Easier to debug and maintain than Command-based state machines

### High-Level Flow
```
PDF → extractor.py → formatter.py → [page:line] text → LangGraph Agent → Structured JSON → FastAPI → Frontend
```

### Core Components
1. **Pydantic schemas** - Define the exact JSON structure
2. **LangGraph agent** - Single agent with structured output enabled
3. **FastAPI endpoint** - Receives extracted text, returns JSON table
4. **System prompt** - Instructs the LLM on legal summarization rules

### Key Design Decision
Using Pydantic's structured output with `ProviderStrategy` to guarantee the LLM returns valid JSON matching the table schema, eliminating parsing errors.

---

## 2. Data Schema & Models

### Pydantic Models

```python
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

### Key Schema Features
- `page_line_references` as a list supports both single-line exchanges and multi-page testimony spans
- `is_significant_objection` flag lets you filter or highlight important procedural moments
- `subject` is free-form string for LLM-generated categories
- Breaking long exchanges into sub-topics happens naturally via the system prompt instruction

---

## 3. System Prompt & LLM Instructions

### System Prompt

```python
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
```

### Prompt Strategy
- Explicit rules prevent common LLM mistakes (like skipping page references)
- "Break long exchanges" instruction triggers the sub-topic behavior
- "Adaptive granularity" gives the LLM permission to create variable row counts
- Objection filtering is rule-based (include if significant)

---

## 4. LangGraph Agent Implementation

### Agent Creation

```python
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langchain.agents.structured_output import ProviderStrategy

# Initialize model
model = ChatOpenAI(
    model="gpt-4o",  # or "gpt-4o-mini" for cost savings
    temperature=0.1  # Low temp for consistent legal analysis
)

# Create agent with structured output
deposition_summarizer = create_agent(
    model=model,
    tools=[],  # No tools needed - pure text analysis
    responseFormat=ProviderStrategy(DepositionAnalysis),
    systemPrompt=DEPOSITION_SUMMARIZER_PROMPT
)
```

### Design Choices
- **gpt-4o**: Best balance of accuracy and cost for legal work. Can switch to gpt-4o-mini if budget-constrained.
- **temperature=0.1**: Low but not zero - maintains consistency while allowing slight natural variation in category naming.
- **No tools**: This is pure text analysis, no external data needed.
- **ProviderStrategy**: Uses the model's native structured output (JSON mode), more reliable than regex parsing.

### Agent Invocation

```python
async def summarize_deposition(formatted_text: str) -> DepositionAnalysis:
    """Run the agent on formatted [page:line] text."""
    
    result = await deposition_summarizer.ainvoke({
        "messages": [{
            "role": "user",
            "content": f"Analyze this deposition transcript and extract key testimony:\n\n{formatted_text}"
        }]
    })
    
    # Structured output is guaranteed to match DepositionAnalysis schema
    return result.structuredResponse
```

---

## 5. FastAPI Endpoint Integration

### Complete Endpoint

```python
from fastapi import FastAPI, UploadFile, HTTPException
from pathlib import Path
import tempfile

app = FastAPI()

@app.post("/api/summarize-deposition")
async def summarize_deposition_endpoint(file: UploadFile):
    """
    Upload a PDF deposition, get back structured JSON summary table.
    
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
    """
    
    try:
        # Step 1: Save uploaded PDF temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            pdf_path = tmp_file.name
        
        # Step 2: Extract text with line numbers using existing pipeline
        with DepositionExtractor(pdf_path) as extractor:
            extracted_data = extractor.to_dict(extract_line_numbers=True)
        
        # Step 3: Format for LLM (creates [page:line] text)
        formatted_text = JSONFormatter.format_for_llm(
            extracted_data,
            numbered_only=True,
            skip_before_examination=True,
            skip_after_certificate=True
        )
        
        # Step 4: Run LangGraph agent
        analysis = await summarize_deposition(formatted_text)
        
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
        
        # Cleanup temp file
        Path(pdf_path).unlink()
        
        return {
            "summaries": table_data,
            "total_rows": len(table_data)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Summarization failed: {str(e)}")
```

### Endpoint Features
- Accepts PDF uploads directly
- Uses existing `extractor.py` and `formatter.py` pipeline
- Returns JSON ready for frontend table rendering
- Includes error handling for production use
- Cleans up temporary files

### Frontend Output Format

```json
{
  "summaries": [
    {
      "page_line": "[4:7], [4:8]",
      "summary": "Officer Bonadurer introduces himself...",
      "subject": "Preliminary Questions",
      "is_significant_objection": false
    }
  ],
  "total_rows": 42
}
```

---

## 6. Handling Edge Cases & Error Scenarios

### Token Limit Handling

Even though the example fits in context, some depositions might exceed limits:

```python
def chunk_if_needed(formatted_text: str, max_tokens: int = 100000) -> list[str]:
    """Split document into chunks if it exceeds token limit."""
    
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
    """Run agent with automatic chunking for long documents."""
    
    chunks = chunk_if_needed(formatted_text)
    
    if len(chunks) == 1:
        # Single pass - most common case
        result = await deposition_summarizer.ainvoke({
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
            result = await deposition_summarizer.ainvoke({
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

### Other Edge Cases

| Scenario | Handling |
|----------|----------|
| **Malformed PDF** | Extractor fails → Return 400 error with clear message |
| **No examination section found** | Formatter returns empty text → Return 422 error "No examination content found" |
| **LLM timeout** | Agent exceeds 120s → Retry once, then fail with 504 error |
| **Empty summaries** | LLM returns 0 rows → Log warning, return empty table (valid for procedural-only depositions) |

---

## 7. Testing Strategy & Success Metrics

### Testing Approach

**1. Unit tests** - Test Pydantic schema validation:
```python
def test_summary_row_validation():
    # Valid row
    row = SummaryRow(
        page_line_references=[LocationReference(page=4, line=7)],
        summary="Test summary",
        subject="Test Subject"
    )
    assert row.is_significant_objection == False  # Default value
```

**2. Integration tests** - Test with example transcript:
```python
async def test_bonadurer_deposition():
    with open("ronald_bonadurer_deposition_transcript_extracted.txt") as f:
        text = f.read()
    
    analysis = await summarize_deposition(text)
    
    assert analysis.total_rows > 0
    assert all(len(row.page_line_references) > 0 for row in analysis.summaries)
    assert all(row.summary.strip() != "" for row in analysis.summaries)
```

**3. Manual review** - Compare LLM output against legal expertise on 3-5 sample depositions

### Success Metrics

- **Completeness**: No major testimony omitted (spot-check 10 random pages)
- **Accuracy**: Page/line references match the actual content
- **Granularity**: Long exchanges properly broken into sub-topics
- **Category quality**: Subject labels are meaningful and consistent within a document
- **Performance**: < 30 seconds for typical deposition (2K lines)

### Monitoring in Production

- Log summary row counts (track average per page to detect anomalies)
- Track API latency (alert if > 60s)
- Log zero-summary responses (could indicate extraction failures)

---

## Summary

This design uses a **single-agent LangGraph approach** with structured output to convert deposition transcripts into JSON summary tables. It leverages your existing extraction pipeline (`extractor.py`, `formatter.py`) and adds an intelligent LLM layer that:

- Adaptively creates variable-length summaries based on testimony complexity
- Breaks long exchanges into logical sub-topics
- Filters routine objections while preserving significant procedural issues
- Generates natural subject categories
- Preserves precise `[page:line]` references for legal citation

The architecture is simple, testable, and production-ready for depositions that fit in LLM context windows (~100K tokens), with automatic chunking support for longer documents.
