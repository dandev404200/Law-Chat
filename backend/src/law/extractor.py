"""Core PDF extraction module for deposition transcripts using PyMuPDF."""

import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pymupdf


class DepositionExtractor:
    """Extract text content from deposition transcript PDFs using PyMuPDF.

    This class provides methods to extract full text content from legal deposition
    transcripts while preserving layout, page structure, and line information.
    """

    def __init__(self, pdf_path: str | Path):
        """Initialize the extractor with a PDF file path.

        Args:
            pdf_path: Path to the deposition transcript PDF file

        Raises:
            FileNotFoundError: If the PDF file doesn't exist
            ValueError: If the file is not a valid PDF
        """
        self.pdf_path = Path(pdf_path)
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        self.doc: Optional[pymupdf.Document] = None
        self._metadata: Optional[Dict[str, Any]] = None

    def __enter__(self):
        """Context manager entry."""
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

    def open(self) -> None:
        """Open the PDF document."""
        try:
            self.doc = pymupdf.open(self.pdf_path)
        except Exception as e:
            raise ValueError(f"Failed to open PDF: {e}")

    def close(self) -> None:
        """Close the PDF document."""
        if self.doc:
            self.doc.close()
            self.doc = None

    def extract_metadata(self) -> Dict[str, Any]:
        """Extract PDF metadata.

        Returns:
            Dictionary containing metadata information
        """
        if not self.doc:
            raise RuntimeError(
                "Document not opened. Call open() first or use context manager."
            )

        metadata = self.doc.metadata or {}

        self._metadata = {
            "filename": self.pdf_path.name,
            "filepath": str(self.pdf_path.absolute()),
            "page_count": len(self.doc),
            "title": metadata.get("title", ""),
            "author": metadata.get("author", ""),
            "subject": metadata.get("subject", ""),
            "creator": metadata.get("creator", ""),
            "producer": metadata.get("producer", ""),
            "creation_date": metadata.get("creationDate", ""),
            "modification_date": metadata.get("modDate", ""),
            "extraction_timestamp": datetime.now().isoformat(),
        }

        return self._metadata

    def extract_page_text(self, page_num: int, preserve_layout: bool = True) -> str:
        """Extract text from a specific page.

        Args:
            page_num: Page number (0-indexed)
            preserve_layout: Whether to preserve layout (spacing, alignment)

        Returns:
            Extracted text from the page
        """
        if not self.doc:
            raise RuntimeError(
                "Document not opened. Call open() first or use context manager."
            )

        if page_num < 0 or page_num >= len(self.doc):
            raise ValueError(
                f"Invalid page number: {page_num}. Document has {len(self.doc)} pages."
            )

        page = self.doc[page_num]

        # Extract text with layout preservation
        if preserve_layout:
            # Use "dict" format for detailed text extraction with positioning
            text_dict = page.get_text("dict")
            return self._format_text_from_dict(text_dict)
        else:
            # Simple text extraction
            return page.get_text()

    def _format_text_from_dict(self, text_dict: Dict) -> str:
        """Format text from PyMuPDF's dict output to preserve layout.

        Args:
            text_dict: Dictionary from page.get_text("dict")

        Returns:
            Formatted text string with preserved layout
        """
        lines = []

        for block in text_dict.get("blocks", []):
            # Skip image blocks
            if block.get("type") != 0:  # 0 = text block
                continue

            for line in block.get("lines", []):
                # Collect all spans (text segments) in the line
                line_text = ""
                for span in line.get("spans", []):
                    text = span.get("text", "")
                    line_text += text

                if line_text.strip():  # Only add non-empty lines
                    lines.append(line_text)

        return "\n".join(lines)

    def extract_all_text(
        self, preserve_layout: bool = True, include_page_markers: bool = True
    ) -> str:
        """Extract all text from the entire document.

        Args:
            preserve_layout: Whether to preserve layout (spacing, alignment)
            include_page_markers: Whether to include page number markers

        Returns:
            Full text content of the document
        """
        if not self.doc:
            raise RuntimeError(
                "Document not opened. Call open() first or use context manager."
            )

        all_text = []

        for page_num in range(len(self.doc)):
            if include_page_markers:
                all_text.append(f"\n=== PAGE {page_num + 1} ===\n")

            page_text = self.extract_page_text(
                page_num, preserve_layout=preserve_layout
            )
            all_text.append(page_text)

        return "\n".join(all_text)

    def extract_pages_with_details(
        self, preserve_layout: bool = True
    ) -> List[Dict[str, Any]]:
        """Extract text from all pages with detailed information.

        Args:
            preserve_layout: Whether to preserve layout (spacing, alignment)

        Returns:
            List of dictionaries, one per page, containing:
                - pdf_page_number: PDF page number (1-indexed)
                - document_page_number: Document page number from footer/header (if found)
                - text: Extracted text content
                - char_count: Character count
                - line_count: Number of lines
        """
        if not self.doc:
            raise RuntimeError(
                "Document not opened. Call open() first or use context manager."
            )

        pages = []

        for page_num in range(len(self.doc)):
            text = self.extract_page_text(page_num, preserve_layout=preserve_layout)
            lines = text.split("\n")
            doc_page_num = self._extract_document_page_number(page_num)

            page_info = {
                "pdf_page_number": page_num + 1,  # 1-indexed for display
                "document_page_number": doc_page_num,
                "text": text,
                "char_count": len(text),
                "line_count": len(lines),
            }
            pages.append(page_info)

        return pages

    def _extract_document_page_number(
        self, page_num: int, footer_y_threshold: float = 750.0
    ) -> Optional[int]:
        """Extract the printed page number from the document footer/header.

        Args:
            page_num: Page number (0-indexed)
            footer_y_threshold: Y-coordinate threshold for footer detection
                               (text with y > threshold is considered footer)

        Returns:
            The document page number if found, otherwise None
        """
        if not self.doc:
            raise RuntimeError(
                "Document not opened. Call open() first or use context manager."
            )

        if page_num < 0 or page_num >= len(self.doc):
            return None

        page = self.doc[page_num]
        text_dict = page.get_text("dict")

        # Look for page numbers in footers (bottom of page)
        page_height = page.rect.height

        for block in text_dict.get("blocks", []):
            if block.get("type") != 0:  # Skip non-text blocks
                continue

            bbox = block.get("bbox", [0, 0, 0, 0])
            y_position = bbox[1]  # Top y-coordinate of block

            # Check if this is in the footer area (bottom 10% of page)
            if y_position > (page_height * 0.9):
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        text = span.get("text", "").strip()
                        # Look for standalone numbers (page numbers)
                        if re.match(r"^\d+$", text):
                            try:
                                return int(text)
                            except ValueError:
                                pass

        # Also check header area (top 10% of page)
        for block in text_dict.get("blocks", []):
            if block.get("type") != 0:
                continue

            bbox = block.get("bbox", [0, 0, 0, 0])
            y_position = bbox[1]

            if y_position < (page_height * 0.1):
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        text = span.get("text", "").strip()
                        # Look for standalone numbers
                        if re.match(r"^\d+$", text):
                            try:
                                return int(text)
                            except ValueError:
                                pass
                        # Look for "Page N" format
                        match = re.match(r"^Page\s+(\d+)$", text, re.IGNORECASE)
                        if match:
                            try:
                                return int(match.group(1))
                            except ValueError:
                                pass

        return None

    def _is_header_footer_content(self, text: str) -> bool:
        """Check if text is header/footer content that should be filtered out.

        Args:
            text: Text to check

        Returns:
            True if this is header/footer content to exclude, False otherwise
        """
        # Normalize text for comparison
        text_lower = text.lower().strip()

        # Filter out court reporter contact information
        filter_patterns = [
            r"^\(?[\d\s\-]+\)?\s*[\d\s\-]+$",  # Phone numbers like (773) 851-7779
            r"siebert.*court\s*reporter",  # Court reporter company name
            r"cmsreporters@",  # Email addresses
            r"^[\d\s\-]+@",  # Email pattern
        ]

        for pattern in filter_patterns:
            if re.search(pattern, text_lower):
                return True

        return False

    def _extract_numbers(self, text: str) -> List[int]:
        """Extract numeric sequences from text.

        Args:
            text: Text to extract numbers from

        Returns:
            List of integers found in the text
        """
        return [int(n) for n in re.findall(r"\d+", text)]

    def _is_sequential_line_numbers(self, numbers: List[int], max_gap: int = 3) -> bool:
        """Verify numbers form a line number sequence.

        Line numbers should be in the 1-25 range and mostly sequential,
        allowing for some gaps (multi-line content, spacing).

        Args:
            numbers: List of numbers to check
            max_gap: Maximum allowed gap between consecutive numbers (default: 3)

        Returns:
            True if the numbers appear to be line numbers, False otherwise
        """
        if not numbers:
            return False

        # Line numbers: 1-25 range for depositions
        if min(numbers) < 1 or max(numbers) > 25:
            return False

        # Check for sequential pattern
        differences = [numbers[i + 1] - numbers[i] for i in range(len(numbers) - 1)]

        # Most differences should be 1, some gaps allowed
        sequential_count = sum(1 for d in differences if d == 1)

        # At least 70% should be sequential
        return sequential_count / len(differences) > 0.7 if differences else False

    def _cluster_by_x_position(
        self, chars: List[Dict[str, Any]], tolerance: float = 5.0
    ) -> List[Tuple[float, List[Dict[str, Any]]]]:
        """Group characters into vertical columns based on x-coordinate.

        Args:
            chars: List of character dictionaries with position information
            tolerance: X-coordinate tolerance for grouping (default: 5.0)

        Returns:
            List of (x_position, chars) tuples sorted by x-position
        """
        x_groups: Dict[float, List[Dict[str, Any]]] = defaultdict(list)

        for char in chars:
            x_pos = round(char["x0"] / tolerance) * tolerance
            x_groups[x_pos].append(char)

        return sorted(x_groups.items())

    def _identify_line_number_column(
        self, x_clusters: List[Tuple[float, List[Dict[str, Any]]]]
    ) -> Tuple[Optional[float], Optional[List[Dict[str, Any]]]]:
        """Find column containing line numbers by pattern analysis.

        Line number columns have these characteristics:
        1. Predominantly numeric (80%+ digits)
        2. Small integers (1-25 range)
        3. Sequential pattern
        4. Leftmost position

        Args:
            x_clusters: List of (x_position, chars) tuples from clustering

        Returns:
            Tuple of (x_position, chars) for line number column, or (None, None)
        """
        for x_pos, chars in x_clusters:
            # Group characters by Y-position to separate different lines
            y_groups: Dict[float, List[Dict[str, Any]]] = defaultdict(list)
            for char in chars:
                y_pos = round(char.get("y0", 0) / 5.0) * 5.0  # 5.0 pixel tolerance
                y_groups[y_pos].append(char)

            # Extract text from each line separately
            all_numbers = []
            total_chars = 0
            digit_chars = 0

            for y_pos in sorted(y_groups.keys()):
                line_chars = y_groups[y_pos]
                line_text = "".join([c.get("text", "") for c in line_chars]).strip()

                if not line_text:
                    continue

                total_chars += len(line_text)
                digit_chars += sum(c.isdigit() for c in line_text)

                # Try to extract a number from this line
                if line_text.isdigit():
                    try:
                        num = int(line_text)
                        if 1 <= num <= 25:  # Valid line number range
                            all_numbers.append(num)
                    except ValueError:
                        pass

            if total_chars == 0:
                continue

            # Calculate numeric ratio
            numeric_ratio = digit_chars / total_chars

            # Line number column should be 80%+ numeric and have sequential numbers
            if numeric_ratio > 0.8 and len(all_numbers) >= 3:
                if self._is_sequential_line_numbers(all_numbers):
                    return x_pos, chars

        return None, None

    def _group_blocks_by_y_position(
        self, blocks: List[Dict[str, Any]], y_tolerance: float = 2.0
    ) -> Dict[float, List[Dict[str, Any]]]:
        """Group text blocks by Y-coordinate (horizontal lines).

        Args:
            blocks: List of text blocks from PyMuPDF
            y_tolerance: Tolerance for grouping blocks on same line

        Returns:
            Dictionary mapping Y position to list of blocks at that position
        """
        y_groups: Dict[float, List[Dict[str, Any]]] = defaultdict(list)

        for block in blocks:
            if block.get("type") != 0:  # Skip non-text blocks
                continue

            bbox = block.get("bbox", [0, 0, 0, 0])
            y_pos = round(bbox[1] / y_tolerance) * y_tolerance
            y_groups[y_pos].append(block)

        return y_groups

    def _extract_line_items_from_page(
        self,
        page_num: int,
        line_number_x_threshold: float = 120.0,
        filter_headers: bool = True,
    ) -> List[Dict[str, Any]]:
        """Extract line-numbered items from a deposition transcript page.

        This method groups blocks by Y-coordinate and pairs line numbers
        with content that appears at the same vertical position.

        Args:
            page_num: Page number (0-indexed)
            line_number_x_threshold: X-coordinate threshold for line numbers
            filter_headers: Whether to filter out header/footer content

        Returns:
            List of dictionaries with 'line_number' and 'text' for each line
        """
        if not self.doc:
            raise RuntimeError(
                "Document not opened. Call open() first or use context manager."
            )

        if page_num < 0 or page_num >= len(self.doc):
            raise ValueError(
                f"Invalid page number: {page_num}. Document has {len(self.doc)} pages."
            )

        page = self.doc[page_num]
        text_dict = page.get_text("dict")
        blocks = text_dict.get("blocks", [])

        # Group blocks by Y-coordinate
        y_groups = self._group_blocks_by_y_position(blocks, y_tolerance=2.0)

        result = []

        # Process each horizontal line
        for y_pos in sorted(y_groups.keys()):
            blocks_on_line = y_groups[y_pos]

            # Sort blocks by X position
            blocks_on_line.sort(key=lambda b: b.get("bbox", [0, 0, 0, 0])[0])

            # Extract text from each block
            line_number = None
            content_parts = []

            for block in blocks_on_line:
                bbox = block.get("bbox", [0, 0, 0, 0])
                x_pos = bbox[0]

                # Extract text from all lines/spans in the block
                block_text = ""
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        block_text += span.get("text", "")

                block_text = block_text.strip()

                if not block_text:
                    continue

                # Check if this is a standalone line number block (left column, numeric only)
                if x_pos < line_number_x_threshold and re.match(r"^\d+$", block_text):
                    try:
                        potential_line_num = int(block_text)
                        # Line numbers must be 1-25 for depositions
                        if 1 <= potential_line_num <= 25:
                            line_number = potential_line_num
                        else:
                            # Not a valid line number, treat as content
                            content_parts.append(block_text)
                    except ValueError:
                        content_parts.append(block_text)
                else:
                    # Check if line number is embedded at start of text
                    # Try matching with whitespace first
                    match = re.match(r"^(\d{1,2})\s+(.+)$", block_text)
                    if match and line_number is None:
                        try:
                            potential_line_num = int(match.group(1))
                            if 1 <= potential_line_num <= 25:
                                line_number = potential_line_num
                                content_parts.append(match.group(2))
                            else:
                                content_parts.append(block_text)
                        except ValueError:
                            content_parts.append(block_text)
                    else:
                        # Try matching where digit is followed by non-digit (e.g., "5A", "3duly")
                        match = re.match(r"^(\d{1,2})([^\d\s].+)$", block_text)
                        if match and line_number is None:
                            try:
                                potential_line_num = int(match.group(1))
                                if 1 <= potential_line_num <= 25:
                                    line_number = potential_line_num
                                    content_parts.append(match.group(2))
                                else:
                                    content_parts.append(block_text)
                            except ValueError:
                                content_parts.append(block_text)
                        else:
                            # Try matching line number + digits + letter (e.g., "722nd Floor")
                            # This handles cases like line 7 followed by "22nd"
                            # Try single digit first to avoid greedy matching
                            match = re.match(r"^(\d)(\d+[a-zA-Z].*)$", block_text)
                            if match and line_number is None:
                                try:
                                    potential_line_num = int(match.group(1))
                                    if 1 <= potential_line_num <= 9:
                                        line_number = potential_line_num
                                        content_parts.append(match.group(2))
                                    else:
                                        content_parts.append(block_text)
                                except ValueError:
                                    content_parts.append(block_text)
                            else:
                                # Try two digits for line numbers 10-25
                                match = re.match(
                                    r"^(\d{2})(\d+[a-zA-Z].*)$", block_text
                                )
                                if match and line_number is None:
                                    try:
                                        potential_line_num = int(match.group(1))
                                        if 10 <= potential_line_num <= 25:
                                            line_number = potential_line_num
                                            content_parts.append(match.group(2))
                                        else:
                                            content_parts.append(block_text)
                                    except ValueError:
                                        content_parts.append(block_text)
                                else:
                                    # Special case: line number followed by digits (e.g., "3311 North Aberdeen")
                                    # Try TWO digits first (10-25), then single digit (1-9) to avoid incorrect extraction
                                    matched = False

                                    # Try two-digit pattern first
                                    match = re.match(
                                        r"^(\d{2})(\d{2,}\s+.+)$", block_text
                                    )
                                    if match and line_number is None:
                                        try:
                                            potential_line_num = int(match.group(1))
                                            if 10 <= potential_line_num <= 25:
                                                remaining = match.group(2)
                                                if re.search(
                                                    r"\d+\s+[A-Za-z]", remaining
                                                ):
                                                    line_number = potential_line_num
                                                    content_parts.append(remaining)
                                                    matched = True
                                        except ValueError:
                                            pass

                                    # If two-digit pattern didn't work, try single digit
                                    if not matched and line_number is None:
                                        match = re.match(
                                            r"^(\d)(\d{2,}\s+.+)$", block_text
                                        )
                                        if match:
                                            try:
                                                potential_line_num = int(match.group(1))
                                                if 1 <= potential_line_num <= 9:
                                                    remaining = match.group(2)
                                                    if re.search(
                                                        r"\d+\s+[A-Za-z]", remaining
                                                    ):
                                                        line_number = potential_line_num
                                                        content_parts.append(remaining)
                                                        matched = True
                                            except ValueError:
                                                pass

                                    # If neither pattern extracted a valid line number, treat as content
                                    if not matched:
                                        content_parts.append(block_text)

            # Combine content parts
            combined_text = " ".join(content_parts).strip()

            if not combined_text:
                continue

            # Filter headers/footers
            if filter_headers and self._is_header_footer_content(combined_text):
                continue

            result.append({"line_number": line_number, "text": combined_text})

        return result

    def _extract_line_items_with_dynamic_clustering(
        self,
        page_num: int,
        filter_headers: bool = True,
        x_tolerance: float = 5.0,
    ) -> List[Dict[str, Any]]:
        """Extract line-numbered items using dynamic x-coordinate clustering.

        This is the robust, coordinate-independent approach that adapts to
        different PDF layouts by detecting line number columns through pattern
        analysis rather than fixed thresholds.

        Args:
            page_num: Page number (0-indexed)
            filter_headers: Whether to filter out header/footer content
            x_tolerance: Tolerance for x-coordinate clustering (default: 5.0)

        Returns:
            List of dictionaries with 'line_number' and 'text' for each line
        """
        if not self.doc:
            raise RuntimeError(
                "Document not opened. Call open() first or use context manager."
            )

        if page_num < 0 or page_num >= len(self.doc):
            raise ValueError(
                f"Invalid page number: {page_num}. Document has {len(self.doc)} pages."
            )

        page = self.doc[page_num]
        text_dict = page.get_text("dict")

        # Extract all characters with positions
        chars = []
        for block in text_dict.get("blocks", []):
            if block.get("type") != 0:  # Skip non-text blocks
                continue

            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    text = span.get("text", "")
                    bbox = span.get("bbox", [0, 0, 0, 0])

                    for char in text:
                        chars.append(
                            {
                                "text": char,
                                "x0": bbox[0],
                                "y0": bbox[1],
                                "x1": bbox[2],
                                "y1": bbox[3],
                            }
                        )

        if not chars:
            return []

        # Cluster by x-position to identify columns
        x_clusters = self._cluster_by_x_position(chars, tolerance=x_tolerance)

        # Identify line number column
        line_num_x, _ = self._identify_line_number_column(x_clusters)

        if not line_num_x:
            # No line number column found, fall back to simple extraction
            return self._extract_line_items_from_page(
                page_num, filter_headers=filter_headers
            )

        # Use detected line number column position + margin as threshold
        line_number_x_threshold = line_num_x + 20.0

        # Use existing extraction with dynamically determined threshold
        return self._extract_line_items_from_page(
            page_num,
            line_number_x_threshold=line_number_x_threshold,
            filter_headers=filter_headers,
        )

    def extract_page_with_line_numbers(
        self,
        page_num: int,
        line_number_x_threshold: float = 90.0,
        filter_headers: bool = True,
        use_dynamic_clustering: bool = True,
    ) -> Dict[str, Any]:
        """Extract a single page with line numbers separated from content.

        Args:
            page_num: Page number (0-indexed)
            line_number_x_threshold: X-coordinate threshold for detecting line numbers
                                    (ignored if use_dynamic_clustering=True)
            filter_headers: Whether to filter out header/footer content (default: True)
            use_dynamic_clustering: Use adaptive column detection (default: True)

        Returns:
            Dictionary with:
                - page_number: Document page number from footer/header (if found)
                - lines: List of {line_number, text} dictionaries
        """
        if use_dynamic_clustering:
            lines = self._extract_line_items_with_dynamic_clustering(
                page_num, filter_headers=filter_headers
            )
        else:
            lines = self._extract_line_items_from_page(
                page_num, line_number_x_threshold, filter_headers
            )

        doc_page_num = self._extract_document_page_number(page_num)

        return {
            "pdf_page_number": page_num + 1,
            "document_page_number": doc_page_num,
            "lines": lines,
        }

    def extract_all_pages_with_line_numbers(
        self,
        line_number_x_threshold: float = 90.0,
        filter_headers: bool = True,
        use_dynamic_clustering: bool = True,
    ) -> List[Dict[str, Any]]:
        """Extract all pages with line numbers separated from content.

        Args:
            line_number_x_threshold: X-coordinate threshold for detecting line numbers
                                    (ignored if use_dynamic_clustering=True)
            filter_headers: Whether to filter out header/footer content (default: True)
            use_dynamic_clustering: Use adaptive column detection (default: True)

        Returns:
            List of page dictionaries, each containing:
                - page_number: Document page number from footer/header (if found)
                - lines: List of {line_number, text} dictionaries
        """
        if not self.doc:
            raise RuntimeError(
                "Document not opened. Call open() first or use context manager."
            )

        pages = []
        for page_num in range(len(self.doc)):
            page_data = self.extract_page_with_line_numbers(
                page_num,
                line_number_x_threshold,
                filter_headers,
                use_dynamic_clustering,
            )
            pages.append(page_data)

        return pages

    def to_dict(
        self,
        preserve_layout: bool = True,
        include_page_details: bool = True,
        extract_line_numbers: bool = False,
        line_number_x_threshold: float = 90.0,
        filter_headers: bool = True,
        use_dynamic_clustering: bool = True,
    ) -> Dict[str, Any]:
        """Extract all content and return as a structured dictionary.

        Args:
            preserve_layout: Whether to preserve layout (spacing, alignment)
            include_page_details: Whether to include detailed page-by-page breakdown
            extract_line_numbers: Whether to extract and separate line numbers from content
            line_number_x_threshold: X-coordinate threshold for line number detection
                                    (ignored if use_dynamic_clustering=True)
            filter_headers: Whether to filter out header/footer content (default: True)
            use_dynamic_clustering: Use adaptive column detection (default: True)

        Returns:
            Dictionary containing:
                - metadata: Document metadata
                - full_text: Complete text with page markers (if extract_line_numbers=False)
                - pages: Detailed page-by-page content
                  If extract_line_numbers=True:
                    pages contain {pdf_page_number, document_page_number, lines: [{line_number, text}]}
                  If extract_line_numbers=False:
                    pages contain {pdf_page_number, document_page_number, text, char_count, line_count}
        """
        if not self.doc:
            self.open()

        result = {
            "metadata": self.extract_metadata(),
        }

        if extract_line_numbers:
            # Extract with line numbers
            result["pages"] = self.extract_all_pages_with_line_numbers(
                line_number_x_threshold=line_number_x_threshold,
                filter_headers=filter_headers,
                use_dynamic_clustering=use_dynamic_clustering,
            )
        else:
            # Standard extraction
            result["full_text"] = self.extract_all_text(
                preserve_layout=preserve_layout, include_page_markers=True
            )

            if include_page_details:
                result["pages"] = self.extract_pages_with_details(
                    preserve_layout=preserve_layout
                )

        return result

    def validate_extraction(self, extraction_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate extracted data quality and detect potential issues.

        Performs checks on:
        - Line number sequences within pages
        - Line counts per page (should be 19-30)
        - Page numbering consistency

        Args:
            extraction_data: Dictionary from to_dict() with extract_line_numbers=True

        Returns:
            Dictionary containing validation results:
                - valid: Overall validation status (bool)
                - warnings: List of warning messages
                - page_stats: Per-page statistics
        """
        warnings = []
        page_stats = []

        pages = extraction_data.get("pages", [])

        for page in pages:
            page_num = page.get("document_page_number") or page.get("pdf_page_number")
            lines = page.get("lines", [])

            # Extract line numbers
            line_numbers = [
                line["line_number"]
                for line in lines
                if line.get("line_number") is not None
            ]

            stats = {
                "page": page_num,
                "total_lines": len(lines),
                "numbered_lines": len(line_numbers),
                "line_numbers": sorted(line_numbers) if line_numbers else [],
            }

            # Check 1: Line count per page (19-25 is typical for depositions)
            if line_numbers and (len(line_numbers) < 19 or len(line_numbers) > 25):
                warnings.append(
                    f"Page {page_num}: Unusual line count ({len(line_numbers)} lines). "
                    f"Expected 19-25."
                )

            # Check 2: Sequential line numbers
            if line_numbers and not self._is_sequential_line_numbers(
                sorted(line_numbers)
            ):
                warnings.append(
                    f"Page {page_num}: Non-sequential line numbers detected: "
                    f"{sorted(line_numbers)[:10]}..."
                )

            # Check 3: Line numbers in expected range (1-25)
            if line_numbers:
                min_line = min(line_numbers)
                max_line = max(line_numbers)

                if min_line < 1 or max_line > 25:
                    warnings.append(
                        f"Page {page_num}: Line numbers outside valid range "
                        f"(min: {min_line}, max: {max_line}). Must be 1-25."
                    )

            page_stats.append(stats)

        # Overall validation
        valid = len(warnings) == 0

        return {
            "valid": valid,
            "warnings": warnings,
            "page_stats": page_stats,
            "total_pages": len(pages),
        }
