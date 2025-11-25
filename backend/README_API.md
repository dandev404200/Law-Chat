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
      "page_line": "4:7-4:8",
      "summary": "Officer Bonadurer introduces himself and spells his last name.",
      "subject": "Preliminary Questions",
      "is_significant_objection": false
    },
    {
      "page_line": "5:15-5:20",
      "summary": "Witness confirms understanding of oath and ability to provide truthful testimony.",
      "subject": "Oath and Ground Rules",
      "is_significant_objection": false
    },
    {
      "page_line": "8:5-10:12",
      "summary": "Detailed testimony about the incident, spanning multiple pages covering the timeline of events and witness observations.",
      "subject": "Incident Timeline",
      "is_significant_objection": false
    }
  ],
  "total_rows": 3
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
