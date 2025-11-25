"""Tests for DepositionExtractor class."""

from pathlib import Path

import pytest

from src.law.extractor import DepositionExtractor


class TestExtractionHelpers:
    """Test helper methods for extraction."""

    def test_extract_numbers(self):
        """Test numeric extraction from text."""
        extractor = DepositionExtractor.__new__(DepositionExtractor)

        assert extractor._extract_numbers("123 456") == [123, 456]
        assert extractor._extract_numbers("Line 5 and Line 10") == [5, 10]
        assert extractor._extract_numbers("no numbers") == []
        assert extractor._extract_numbers("1") == [1]

    def test_is_sequential_line_numbers(self):
        """Test sequential line number validation."""
        extractor = DepositionExtractor.__new__(DepositionExtractor)

        # Valid sequences
        assert extractor._is_sequential_line_numbers([1, 2, 3, 4, 5]) is True
        assert (
            extractor._is_sequential_line_numbers([1, 2, 3, 5, 6, 7]) is True
        )  # One gap allowed
        assert extractor._is_sequential_line_numbers([10, 11, 12, 13]) is True

        # Invalid sequences
        assert extractor._is_sequential_line_numbers([]) is False
        assert extractor._is_sequential_line_numbers([0, 1, 2]) is False  # Starts at 0
        assert (
            extractor._is_sequential_line_numbers([31, 32, 33]) is False
        )  # Outside range
        assert (
            extractor._is_sequential_line_numbers([1, 5, 10, 15]) is False
        )  # Too many gaps
        assert (
            extractor._is_sequential_line_numbers([5, 4, 3, 2, 1]) is False
        )  # Descending

    def test_cluster_by_x_position(self):
        """Test x-coordinate clustering."""
        extractor = DepositionExtractor.__new__(DepositionExtractor)

        chars = [
            {"text": "1", "x0": 50.0, "y0": 100.0, "x1": 55.0, "y1": 110.0},
            {
                "text": "2",
                "x0": 51.0,
                "y0": 120.0,
                "x1": 56.0,
                "y1": 130.0,
            },  # Same cluster (within tolerance)
            {"text": "A", "x0": 200.0, "y0": 100.0, "x1": 210.0, "y1": 110.0},
            {
                "text": "B",
                "x0": 201.0,
                "y0": 120.0,
                "x1": 211.0,
                "y1": 130.0,
            },  # Same cluster (within tolerance)
        ]

        clusters = extractor._cluster_by_x_position(chars, tolerance=5.0)

        assert len(clusters) == 2  # Two distinct columns
        assert clusters[0][0] == 50.0  # First cluster at x=50
        assert clusters[1][0] == 200.0  # Second cluster at x=200

    def test_identify_line_number_column(self):
        """Test line number column identification."""
        extractor = DepositionExtractor.__new__(DepositionExtractor)

        # Mock clusters with line numbers
        # Using only digit characters (80%+ numeric needed)
        clusters = [
            (
                50.0,
                [
                    {"text": "1", "x0": 50.0, "y0": 100.0},
                    {"text": "2", "x0": 50.0, "y0": 120.0},
                    {"text": "3", "x0": 50.0, "y0": 140.0},
                    {"text": "4", "x0": 50.0, "y0": 160.0},
                    {"text": "5", "x0": 50.0, "y0": 180.0},
                    {"text": "6", "x0": 50.0, "y0": 200.0},
                    {"text": "7", "x0": 50.0, "y0": 220.0},
                    {"text": "8", "x0": 50.0, "y0": 240.0},
                    {"text": "9", "x0": 50.0, "y0": 260.0},
                ],
            ),
            (
                200.0,
                [
                    {"text": "T", "x0": 200.0, "y0": 100.0},
                    {"text": "e", "x0": 202.0, "y0": 100.0},
                    {"text": "x", "x0": 204.0, "y0": 100.0},
                    {"text": "t", "x0": 206.0, "y0": 100.0},
                ],
            ),
        ]

        x_pos, chars = extractor._identify_line_number_column(clusters)

        assert x_pos == 50.0  # Line number column identified
        assert len(chars) == 9  # 9 digit characters

    def test_identify_line_number_column_not_found(self):
        """Test line number column identification when none exists."""
        extractor = DepositionExtractor.__new__(DepositionExtractor)

        # Mock clusters without line numbers
        clusters = [
            (
                200.0,
                [
                    {"text": "T", "x0": 200.0, "y0": 100.0},
                    {"text": "e", "x0": 202.0, "y0": 100.0},
                    {"text": "x", "x0": 204.0, "y0": 100.0},
                ],
            ),
        ]

        x_pos, chars = extractor._identify_line_number_column(clusters)

        assert x_pos is None
        assert chars is None


class TestValidation:
    """Test extraction validation."""

    def test_validate_extraction_valid(self):
        """Test validation with valid extraction data."""
        extractor = DepositionExtractor.__new__(DepositionExtractor)

        data = {
            "pages": [
                {
                    "pdf_page_number": 1,
                    "document_page_number": 1,
                    "lines": [
                        {"line_number": i, "text": f"Line {i} text"}
                        for i in range(1, 26)  # 25 lines
                    ],
                },
            ],
        }

        result = extractor.validate_extraction(data)

        assert result["valid"] is True
        assert len(result["warnings"]) == 0
        assert result["total_pages"] == 1
        assert result["page_stats"][0]["numbered_lines"] == 25

    def test_validate_extraction_unusual_line_count(self):
        """Test validation with unusual line count."""
        extractor = DepositionExtractor.__new__(DepositionExtractor)

        data = {
            "pages": [
                {
                    "pdf_page_number": 1,
                    "document_page_number": 1,
                    "lines": [
                        {"line_number": i, "text": f"Line {i} text"}
                        for i in range(1, 11)  # Only 10 lines (unusual)
                    ],
                },
            ],
        }

        result = extractor.validate_extraction(data)

        assert result["valid"] is False
        assert len(result["warnings"]) > 0
        assert "Unusual line count" in result["warnings"][0]

    def test_validate_extraction_non_sequential(self):
        """Test validation with non-sequential line numbers."""
        extractor = DepositionExtractor.__new__(DepositionExtractor)

        data = {
            "pages": [
                {
                    "pdf_page_number": 1,
                    "document_page_number": 1,
                    "lines": [
                        {"line_number": 1, "text": "Line 1"},
                        {"line_number": 5, "text": "Line 5"},
                        {"line_number": 10, "text": "Line 10"},
                        {"line_number": 15, "text": "Line 15"},
                        {"line_number": 20, "text": "Line 20"},
                    ],
                },
            ],
        }

        result = extractor.validate_extraction(data)

        assert result["valid"] is False
        assert any("Non-sequential" in w for w in result["warnings"])

    def test_validate_extraction_out_of_range(self):
        """Test validation with line numbers out of range."""
        extractor = DepositionExtractor.__new__(DepositionExtractor)

        data = {
            "pages": [
                {
                    "pdf_page_number": 1,
                    "document_page_number": 1,
                    "lines": [
                        {"line_number": i, "text": f"Line {i} text"}
                        for i in range(30, 51)  # Lines 30-50 (out of range)
                    ],
                },
            ],
        }

        result = extractor.validate_extraction(data)

        assert result["valid"] is False
        assert any("outside typical range" in w for w in result["warnings"])


class TestIntegration:
    """Integration tests requiring actual PDF files."""

    @pytest.fixture
    def sample_pdf_path(self):
        """Provide path to sample PDF if available."""
        pdf_path = Path(
            "/home/dan/Work/Law/data/input/ronald_bonadurer_deposition_transcript.pdf"
        )
        if pdf_path.exists():
            return pdf_path
        pytest.skip("Sample PDF not available")

    def test_open_and_close(self, sample_pdf_path):
        """Test opening and closing PDF."""
        extractor = DepositionExtractor(sample_pdf_path)
        extractor.open()

        assert extractor.doc is not None

        extractor.close()

        assert extractor.doc is None

    def test_context_manager(self, sample_pdf_path):
        """Test context manager support."""
        with DepositionExtractor(sample_pdf_path) as extractor:
            assert extractor.doc is not None
            metadata = extractor.extract_metadata()
            assert metadata["filename"] == sample_pdf_path.name

    def test_extract_with_dynamic_clustering(self, sample_pdf_path):
        """Test extraction with dynamic clustering enabled."""
        with DepositionExtractor(sample_pdf_path) as extractor:
            # Extract first page with dynamic clustering
            page_data = extractor.extract_page_with_line_numbers(
                0, use_dynamic_clustering=True
            )

            assert "lines" in page_data
            assert "pdf_page_number" in page_data

    def test_full_extraction_and_validation(self, sample_pdf_path):
        """Test full extraction with validation."""
        with DepositionExtractor(sample_pdf_path) as extractor:
            data = extractor.to_dict(
                extract_line_numbers=True,
                use_dynamic_clustering=True,
            )

            assert "metadata" in data
            assert "pages" in data

            # Validate extraction
            validation = extractor.validate_extraction(data)

            assert "valid" in validation
            assert "warnings" in validation
            assert "page_stats" in validation

    def test_file_not_found(self):
        """Test error handling for missing file."""
        with pytest.raises(FileNotFoundError):
            DepositionExtractor("/nonexistent/file.pdf")

    def test_invalid_page_number(self, sample_pdf_path):
        """Test error handling for invalid page number."""
        with DepositionExtractor(sample_pdf_path) as extractor:
            with pytest.raises(ValueError, match="Invalid page number"):
                extractor.extract_page_with_line_numbers(9999)
