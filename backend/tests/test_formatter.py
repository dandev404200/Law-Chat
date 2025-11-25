"""Tests for JSONFormatter class."""

import json
from pathlib import Path

import pytest

from src.law.formatter import JSONFormatter


class TestJSONFormatter:
    """Test JSON formatting functionality."""

    def test_format_extraction_pretty(self):
        """Test pretty JSON formatting."""
        data = {"key": "value", "number": 42}

        result = JSONFormatter.format_extraction(data, pretty=True, indent=2)

        assert isinstance(result, str)
        assert '"key": "value"' in result
        assert '"number": 42' in result
        # Check it's valid JSON
        parsed = json.loads(result)
        assert parsed == data

    def test_format_extraction_compact(self):
        """Test compact JSON formatting."""
        data = {"key": "value", "number": 42}

        result = JSONFormatter.format_extraction(data, pretty=False)

        assert isinstance(result, str)
        assert "\n" not in result  # No newlines in compact format
        parsed = json.loads(result)
        assert parsed == data

    def test_save_to_file(self, tmp_path):
        """Test saving JSON to file."""
        data = {"test": "data", "number": 123}
        output_file = tmp_path / "output.json"

        JSONFormatter.save_to_file(data, output_file)

        assert output_file.exists()

        # Read and verify
        with open(output_file, "r") as f:
            loaded = json.load(f)

        assert loaded == data

    def test_save_to_file_creates_directory(self, tmp_path):
        """Test that save_to_file creates parent directories."""
        data = {"test": "data"}
        output_file = tmp_path / "subdir" / "nested" / "output.json"

        JSONFormatter.save_to_file(data, output_file)

        assert output_file.exists()
        assert output_file.parent.exists()

    def test_create_output_filename(self, tmp_path):
        """Test output filename generation."""
        pdf_path = tmp_path / "document.pdf"

        output_path = JSONFormatter.create_output_filename(pdf_path)

        assert output_path.name == "document_extracted.json"
        assert output_path.parent == pdf_path.parent

    def test_create_output_filename_custom_suffix(self, tmp_path):
        """Test output filename with custom suffix."""
        pdf_path = tmp_path / "document.pdf"

        output_path = JSONFormatter.create_output_filename(
            pdf_path, suffix="_processed"
        )

        assert output_path.name == "document_processed.json"

    def test_create_output_filename_custom_dir(self, tmp_path):
        """Test output filename with custom directory."""
        pdf_path = tmp_path / "input" / "document.pdf"
        output_dir = tmp_path / "output"

        output_path = JSONFormatter.create_output_filename(
            pdf_path, output_dir=output_dir
        )

        assert output_path.parent == output_dir
        assert output_path.name == "document_extracted.json"


class TestLLMFormatter:
    """Test LLM formatting functionality."""

    def test_format_for_llm_basic(self):
        """Test basic LLM formatting."""
        data = {
            "pages": [
                {
                    "pdf_page_number": 1,
                    "document_page_number": 5,
                    "lines": [
                        {"line_number": 1, "text": "First line"},
                        {"line_number": 2, "text": "Second line"},
                    ],
                },
            ],
        }

        result = JSONFormatter.format_for_llm(data)

        assert "[5:1] First line" in result
        assert "[5:2] Second line" in result

    def test_format_for_llm_multiple_pages(self):
        """Test LLM formatting with multiple pages."""
        data = {
            "pages": [
                {
                    "pdf_page_number": 1,
                    "document_page_number": 10,
                    "lines": [
                        {"line_number": 1, "text": "Page 10 line 1"},
                    ],
                },
                {
                    "pdf_page_number": 2,
                    "document_page_number": 11,
                    "lines": [
                        {"line_number": 1, "text": "Page 11 line 1"},
                    ],
                },
            ],
        }

        result = JSONFormatter.format_for_llm(data)

        assert "[10:1] Page 10 line 1" in result
        assert "[11:1] Page 11 line 1" in result

    def test_format_for_llm_unnumbered_lines(self):
        """Test LLM formatting with unnumbered lines."""
        data = {
            "pages": [
                {
                    "pdf_page_number": 1,
                    "document_page_number": 1,
                    "lines": [
                        {"line_number": None, "text": "Header text"},
                        {"line_number": 1, "text": "First numbered line"},
                    ],
                },
            ],
        }

        result = JSONFormatter.format_for_llm(data)

        assert "[1] Header text" in result
        assert "[1:1] First numbered line" in result

    def test_format_for_llm_empty_text(self):
        """Test LLM formatting skips empty text."""
        data = {
            "pages": [
                {
                    "pdf_page_number": 1,
                    "document_page_number": 1,
                    "lines": [
                        {"line_number": 1, "text": ""},
                        {"line_number": 2, "text": "   "},
                        {"line_number": 3, "text": "Valid text"},
                    ],
                },
            ],
        }

        result = JSONFormatter.format_for_llm(data)

        assert "[1:1]" not in result  # Empty line skipped
        assert "[1:2]" not in result  # Whitespace-only line skipped
        assert "[1:3] Valid text" in result

    def test_format_for_llm_fallback_page_number(self):
        """Test LLM formatting uses pdf_page_number if document_page_number missing."""
        data = {
            "pages": [
                {
                    "pdf_page_number": 5,
                    "document_page_number": None,
                    "lines": [
                        {"line_number": 1, "text": "Line text"},
                    ],
                },
            ],
        }

        result = JSONFormatter.format_for_llm(data)

        assert "[5:1] Line text" in result

    def test_save_llm_format(self, tmp_path):
        """Test saving LLM format to file."""
        data = {
            "pages": [
                {
                    "pdf_page_number": 1,
                    "document_page_number": 1,
                    "lines": [
                        {"line_number": 1, "text": "Test line"},
                    ],
                },
            ],
        }

        output_file = tmp_path / "output.txt"

        JSONFormatter.save_llm_format(data, output_file)

        assert output_file.exists()

        with open(output_file, "r") as f:
            content = f.read()

        assert "[1:1] Test line" in content

    def test_save_llm_format_creates_directory(self, tmp_path):
        """Test that save_llm_format creates parent directories."""
        data = {
            "pages": [
                {
                    "pdf_page_number": 1,
                    "document_page_number": 1,
                    "lines": [
                        {"line_number": 1, "text": "Test"},
                    ],
                },
            ],
        }

        output_file = tmp_path / "nested" / "dir" / "output.txt"

        JSONFormatter.save_llm_format(data, output_file)

        assert output_file.exists()
        assert output_file.parent.exists()

    def test_format_for_llm_real_deposition_structure(self):
        """Test LLM formatting with realistic deposition structure."""
        data = {
            "metadata": {
                "filename": "deposition.pdf",
            },
            "pages": [
                {
                    "pdf_page_number": 5,
                    "document_page_number": 5,
                    "lines": [
                        {"line_number": 1, "text": "Q. Can you state your name?"},
                        {"line_number": 2, "text": "A. John Smith."},
                        {"line_number": 3, "text": "Q. Where do you live?"},
                        {"line_number": 4, "text": "A. 123 Main Street."},
                    ],
                },
            ],
        }

        result = JSONFormatter.format_for_llm(data)

        lines = result.strip().split("\n")

        assert len(lines) == 4
        assert lines[0] == "[5:1] Q. Can you state your name?"
        assert lines[1] == "[5:2] A. John Smith."
        assert lines[2] == "[5:3] Q. Where do you live?"
        assert lines[3] == "[5:4] A. 123 Main Street."
