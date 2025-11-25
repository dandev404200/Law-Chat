"""Pydantic schemas for deposition summarization."""

from pydantic import BaseModel, Field


class PageLineRange(BaseModel):
    """A range of pages and lines covered by a summary."""

    start_page: int = Field(description="Starting page number")
    start_line: int = Field(description="Starting line number")
    end_page: int = Field(description="Ending page number")
    end_line: int = Field(description="Ending line number")


class SummaryRow(BaseModel):
    """One row in the summary table."""

    page_line_range: PageLineRange = Field(
        description="Page and line range covered by this summary (e.g., page 5 line 15 to page 5 line 20, or page 5 line 15 to page 7 line 10)"
    )
    summary: str = Field(
        description="Concise summary of the testimony or exchange (2-4 sentences). Break long exchanges into logical sub-topics."
    )
    subject: str = Field(
        description="LLM-generated category describing the topic (e.g., 'Background & Employment', 'Incident Timeline - Arrival', 'Use of Force Description')"
    )


class DepositionAnalysis(BaseModel):
    """Complete structured output from the agent."""

    summaries: list[SummaryRow] = Field(
        description="All summary rows extracted from the deposition. Number of rows varies based on testimony complexity."
    )
    total_rows: int = Field(description="Count of summary rows")
