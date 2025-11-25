"""LangGraph agent for deposition summarization."""

import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.structured_output import ProviderStrategy
from langchain_core.callbacks.base import BaseCallbackHandler
from langchain_openai import ChatOpenAI

from .schemas import DepositionAnalysis

# Load environment variables from .env file
load_dotenv()


class TokenUsageCallback(BaseCallbackHandler):
    """Callback handler to log token usage."""

    def on_llm_end(self, response, **kwargs):
        """Called when LLM finishes running - logs token usage."""
        if response.llm_output and "token_usage" in response.llm_output:
            usage = response.llm_output["token_usage"]
            print("\n📊 Token Usage:")
            print(f"   Input tokens:  {usage.get('prompt_tokens', 'N/A')}")
            print(f"   Output tokens: {usage.get('completion_tokens', 'N/A')}")
            print(f"   Total tokens:  {usage.get('total_tokens', 'N/A')}\n")


DEPOSITION_SUMMARIZER_PROMPT = """You are an expert legal analyst specializing in deposition transcript summarization. You will analyze a deposition transcript and extract key testimony into a structured JSON format.

Your task is to create a structured summary that legal professionals can use to quickly locate and understand important testimony.

## Sequential & Boundary Logic

You are a linear processor, not a thematic synthesizer. You must adhere to the following strict boundary rules:

**Strict Chronology**: You must process the transcript line-by-line from start to finish. NEVER reorder testimony to group topics.

**Boundary Rigidity**:
- Page/Line ranges must be Mutually Exclusive. (e.g., If Row 1 ends at 12:25, Row 2 CANNOT start at 12:20).
- Page/Line ranges must be Collectively Exhaustive. There should be no gaps between summary blocks unless the content is explicitly excluded (e.g., lengthy procedural pauses).

**Fragmentation over Consolidation**:
- If the witness discusses Topic A (page 11-12), switches to Topic B (page 13), and returns to Topic A (page 14), you must generate three separate rows (Topic A, then Topic B, then Topic A).
- DO NOT merge the two Topic A sections into a single entry spanning p11-14.

**The "Next Line" Rule**: The start of a new summary block should generally correspond to the very next line of testimony after the previous block ends.

## Content Guidelines

**Include these types of content:**
- Substantive witness answers and testimony
- Admissions or statements of fact
- Contradictions or inconsistencies in testimony
- Factual testimony relevant to the case

**Exclude these types of content:**
- Attorney sidebars and off-record discussions
- Routine procedural objections (e.g., "Object to form", "Object to foundation")
- Administrative exchanges (scheduling, breaks, etc.) unless legally significant

## Granularity Requirements

- **Adaptive approach**: Create as many summary rows as needed based on testimony complexity
- **Sparse sections**: Use fewer rows for brief or less detailed testimony
- **Detailed sections**: Use more rows for complex or lengthy testimony
- **Long exchanges**: When testimony on a single topic spans 30+ lines, split it into logical sub-sections with descriptive names (e.g., "Incident Timeline - Arrival at scene", "Incident Timeline - Initial contact", "Incident Timeline - Use of force")

## Page and Line References

Each summary must specify the exact range it covers:
- **Same page example**: page 5, line 15 to page 5, line 20 (covers lines 15-20 on page 5)
- **Multi-page example**: page 5, line 15 to page 7, line 10 (starts at page 5 line 15, ends at page 7 line 10)

## Output Format

 Provide your final output as raw JSON (no markdown code fences or backticks). The JSON should be an array of objects, where each object represents one summary row with these required fields:

- `page_line_range`: Object containing `start_page`, `start_line`, `end_page`, `end_line`
- `summary`: 2-4 sentence summary of the key testimony in this section
- `subject`: Natural category name that describes the content

Example structure (generic content only):
[
  {
    "page_line_range": {
      "start_page": 1,
      "start_line": 5,
      "end_page": 2,
      "end_line": 10
    },
    "summary": "Brief description of the key testimony or facts established in this section. Additional relevant details or context. Any important admissions or statements made.",
    "subject": "Descriptive Category Name"
  }
]

Remember: Output only the raw JSON array. DO NOT put ```json``` or any other markdown formatting."""


def create_summarizer_agent():
    """Create the LangGraph agent with structured output.

    Returns:
        Tuple of (configured LangGraph agent, debug callback handler)

    Raises:
        ValueError: If OPENAI_API_KEY environment variable is not set
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY environment variable is required. "
            "Set it in your environment or .env file."
        )

    # Initialize model (reads OPENAI_API_KEY from environment automatically)
    model = ChatOpenAI(
        model="gpt-5-mini",
        temperature=0.1,  # Low temp for consistent legal analysis
    )

    # Create token usage callback handler
    token_callback = TokenUsageCallback()

    # Create agent with structured output using ProviderStrategy
    agent = create_agent(
        model=model,
        tools=[],  # No tools needed - pure text analysis
        system_prompt=DEPOSITION_SUMMARIZER_PROMPT,
        response_format=ProviderStrategy(DepositionAnalysis),
    )

    return agent, token_callback
