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

    for line in formatted_text.split("\n"):
        # Start new chunk at page boundaries when approaching limit
        if (
            len(current_chunk) > (max_tokens * 3.5)
            and line.startswith("[")
            and ":1]" in line
        ):
            chunks.append(current_chunk)
            current_chunk = line + "\n"
        else:
            current_chunk += line + "\n"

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
    agent, token_callback = create_summarizer_agent()
    chunks = chunk_if_needed(formatted_text)

    if len(chunks) == 1:
        # Single pass - most common case
        result = await agent.ainvoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": f"Summarize this deposition transcript according to your instructions:\n\n{formatted_text}",
                    }
                ]
            },
            config={"callbacks": [token_callback]},
        )
        # With ProviderStrategy, structured output is in result["structured_response"]
        return result["structured_response"]

    else:
        # Multi-chunk processing - merge results
        all_summaries = []

        for i, chunk in enumerate(chunks):
            result = await agent.ainvoke(
                {
                    "messages": [
                        {
                            "role": "user",
                            "content": f"Analyze this section of a deposition (part {i + 1}/{len(chunks)}):\n\n{chunk}",
                        }
                    ]
                },
                config={"callbacks": [token_callback]},
            )
            # With ProviderStrategy, structured output is in result["structured_response"]
            analysis = result["structured_response"]
            all_summaries.extend(analysis.summaries)

        # Return merged analysis
        return DepositionAnalysis(
            summaries=all_summaries, total_rows=len(all_summaries)
        )
