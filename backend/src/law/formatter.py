"""JSON output formatter for deposition transcript extraction."""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional


class JSONFormatter:
    """Format extracted deposition data as JSON."""

    @staticmethod
    def format_extraction(
        data: Dict[str, Any], pretty: bool = True, indent: int = 2
    ) -> str:
        """Format extraction data as JSON string.

        Args:
            data: Dictionary containing extracted data
            pretty: Whether to pretty-print the JSON
            indent: Number of spaces for indentation (if pretty=True)

        Returns:
            JSON string
        """
        if pretty:
            return json.dumps(data, indent=indent, ensure_ascii=False)
        else:
            return json.dumps(data, ensure_ascii=False)

    @staticmethod
    def save_to_file(
        data: Dict[str, Any],
        output_path: str | Path,
        pretty: bool = True,
        indent: int = 2,
    ) -> None:
        """Save extraction data to a JSON file.

        Args:
            data: Dictionary containing extracted data
            output_path: Path where the JSON file should be saved
            pretty: Whether to pretty-print the JSON
            indent: Number of spaces for indentation (if pretty=True)
        """
        output_path = Path(output_path)

        # Create parent directory if it doesn't exist
        output_path.parent.mkdir(parents=True, exist_ok=True)

        json_str = JSONFormatter.format_extraction(data, pretty=pretty, indent=indent)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(json_str)

    @staticmethod
    def create_output_filename(
        pdf_path: str | Path,
        output_dir: Optional[str | Path] = None,
        suffix: str = "_extracted",
    ) -> Path:
        """Create an output filename based on the input PDF filename.

        Args:
            pdf_path: Path to the input PDF file
            output_dir: Directory for output file (default: same as input)
            suffix: Suffix to add before .json extension

        Returns:
            Path object for the output file
        """
        pdf_path = Path(pdf_path)
        base_name = pdf_path.stem  # Filename without extension

        if output_dir:
            output_dir = Path(output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
        else:
            output_dir = pdf_path.parent

        return output_dir / f"{base_name}{suffix}.json"

    @staticmethod
    def _is_certificate_section_start(text: str, context_lines: List[str]) -> bool:
        """Detect the start of court reporter certificate section.

        The certificate section contains certification language, signature witness
        language, and CSR/Notary information.

        Args:
            text: Current line text
            context_lines: Previous 5-10 lines for context

        Returns:
            True if this marks the start of certificate section
        """
        text_upper = text.upper().strip()

        # Strong indicators that appear at certificate start
        strong_patterns = [
            r"STATE OF .+\s*\)",
            r"CERTIFICATE OF (SHORTHAND REPORTER|NOTARY)",
            r"I,\s+\w+.*,\s+THE OFFICER BEFORE WHOM",
            r"THE WITHIN AND FOREGOING DEPOSITION",
        ]

        for pattern in strong_patterns:
            if re.search(pattern, text_upper):
                return True

        # Medium indicators - check if surrounded by other certificate language
        medium_patterns = [
            r"WITNESS MY OFFICIAL SIGNATURE",
            r"IN WITNESS WHEREOF",
            r"NOTARY PUBLIC IN AND FOR",
        ]

        # Check if we see certification language in recent lines
        if context_lines:
            recent_text = " ".join(context_lines[-10:]).upper()

            if any(re.search(p, text_upper) for p in medium_patterns):
                # Confirm with context - look for STATE OF or CERTIFICATE
                if re.search(r"STATE OF|CERTIFICATE|NOTARY|UNDERSIGNED", recent_text):
                    return True

        return False

    @staticmethod
    def format_for_llm(
        data: Dict[str, Any],
        numbered_only: bool = True,
        skip_before_examination: bool = True,
        skip_after_certificate: bool = True,
    ) -> str:
        """Format extracted deposition data for LLM processing.

        Converts extracted data with line numbers into citation-ready format:
        [page:line] text

        This format allows LLMs to provide precise citations when answering
        questions about the deposition.

        Args:
            data: Dictionary from DepositionExtractor.to_dict() with
                  extract_line_numbers=True
            numbered_only: If True, only include lines with line numbers (default: True)
            skip_before_examination: If True, skip all content before "EXAMINATION"
                                    appears (default: True)
            skip_after_certificate: If True, skip all content after court reporter
                                   certificate section starts (default: True)

        Returns:
            String with each line formatted as [page:line] text
        """
        formatted_lines = []
        examination_started = not skip_before_examination
        certificate_started = False
        context_lines = []  # Keep last 10 lines for context

        pages = data.get("pages", [])

        for page in pages:
            page_num = page.get("document_page_number") or page.get("pdf_page_number")
            lines = page.get("lines", [])

            for line in lines:
                line_number = line.get("line_number")
                text = line.get("text", "").strip()

                if not text:
                    continue

                # Check if certificate section has started
                if skip_after_certificate and not certificate_started:
                    if JSONFormatter._is_certificate_section_start(text, context_lines):
                        certificate_started = True
                        break  # Stop processing this page and all subsequent pages

                # Check if examination has started
                if not examination_started:
                    # Look for "E X A M I N A T I O N" or standalone "EXAMINATION" in all caps
                    text_upper = text.upper().strip()
                    if (
                        "E X A M I N A T I O N" in text_upper
                        or text_upper == "EXAMINATION"
                        or text_upper.startswith("EXAMINATION BY")
                        or text_upper.startswith("DIRECT EXAMINATION")
                        or text_upper.startswith("CROSS EXAMINATION")
                    ):
                        examination_started = True
                        # Include this line in output
                    else:
                        continue  # Skip this line

                if line_number is not None:
                    # Numbered line: [page:line] text
                    citation = f"[{page_num}:{line_number}]"
                    formatted_lines.append(f"{citation} {text}")
                elif not numbered_only:
                    # Unnumbered line (header, etc.): [page] text
                    citation = f"[{page_num}]"
                    formatted_lines.append(f"{citation} {text}")

                # Update context for certificate detection
                context_lines.append(text)
                if len(context_lines) > 10:
                    context_lines.pop(0)

            # If certificate started, stop processing all pages
            if certificate_started:
                break

        return "\n".join(formatted_lines)

    @staticmethod
    def save_llm_format(
        data: Dict[str, Any],
        output_path: str | Path,
    ) -> None:
        """Save extraction data in LLM-ready format to a text file.

        Args:
            data: Dictionary from DepositionExtractor.to_dict() with
                  extract_line_numbers=True
            output_path: Path where the text file should be saved
        """
        output_path = Path(output_path)

        # Create parent directory if it doesn't exist
        output_path.parent.mkdir(parents=True, exist_ok=True)

        llm_text = JSONFormatter.format_for_llm(data)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(llm_text)
