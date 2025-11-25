"""Process all deposition transcript PDFs in the input folder."""

from pathlib import Path

from src.law.extractor import DepositionExtractor
from src.law.formatter import JSONFormatter


def process_pdf(input_pdf: Path, output_dir: Path) -> None:
    """Process a single PDF file.

    Args:
        input_pdf: Path to the input PDF file
        output_dir: Directory for output JSON files
    """
    print(f"\nProcessing: {input_pdf.name}")
    print("=" * 80)

    try:
        # Extract content using context manager
        with DepositionExtractor(input_pdf) as extractor:
            # Extract with line numbers separated from content
            data = extractor.to_dict(extract_line_numbers=True, filter_headers=True)

            # Display summary
            metadata = data["metadata"]
            print(f"Document: {metadata['filename']}")
            print(f"Total Pages: {metadata['page_count']}")
            print(f"Title: {metadata.get('title', 'N/A')}")

            # Display page numbering information
            print("\nPage Numbering Summary (first 5 pages):")
            print("-" * 80)
            for page in data["pages"][:5]:
                pdf_page = page["pdf_page_number"]
                doc_page = page["document_page_number"]
                line_count = sum(
                    1 for line in page["lines"] if line["line_number"] is not None
                )

                doc_page_str = str(doc_page) if doc_page else "N/A (cover)"
                print(
                    f"PDF Page {pdf_page:2} -> Doc Page {doc_page_str:>12} | Numbered lines: {line_count}"
                )

            # Validate extraction quality
            print("\nValidation:")
            print("-" * 80)
            validation = extractor.validate_extraction(data)

            if validation["valid"]:
                print("✓ Extraction validation PASSED")
            else:
                print("⚠ Extraction validation found issues:")
                for warning in validation["warnings"]:
                    print(f"  - {warning}")

            # Display statistics
            print("\nStatistics:")
            print("-" * 80)
            total_lines_with_numbers = 0
            pages_with_doc_numbers = 0
            for page in data["pages"]:
                lines_with_nums = sum(
                    1 for line in page["lines"] if line["line_number"] is not None
                )
                total_lines_with_numbers += lines_with_nums
                if page["document_page_number"] is not None:
                    pages_with_doc_numbers += 1

            print(f"Total PDF pages: {len(data['pages'])}")
            print(f"Pages with document page numbers: {pages_with_doc_numbers}")
            print(f"Total transcript lines with numbers: {total_lines_with_numbers}")
            if len(data["pages"]) > 0:
                print(
                    f"Average lines per page: {total_lines_with_numbers / len(data['pages']):.1f}"
                )

            # Save to JSON file
            output_file = JSONFormatter.create_output_filename(
                input_pdf, output_dir=output_dir, suffix="_extracted"
            )

            JSONFormatter.save_to_file(data, output_file, pretty=True, indent=2)
            print(f"\n✓ Extraction complete!")
            print(f"  JSON output: {output_file}")

            # Also save LLM format
            llm_output_file = output_file.with_suffix(".txt")
            JSONFormatter.save_llm_format(data, llm_output_file)
            print(f"  LLM format: {llm_output_file}")

    except Exception as e:
        print(f"✗ Error processing {input_pdf.name}: {e}")
        import traceback

        traceback.print_exc()


def main():
    """Extract text from all deposition transcript PDFs in the input folder."""
    input_dir = Path("data/input")
    output_dir = Path("data/output")

    # Check if input directory exists
    if not input_dir.exists():
        print(f"Error: Input directory not found at {input_dir}")
        print("Creating input directory...")
        input_dir.mkdir(parents=True, exist_ok=True)
        print(f"Please place PDF files in {input_dir.absolute()}")
        return

    # Find all PDF files in input directory
    pdf_files = list(input_dir.glob("*.pdf"))

    if not pdf_files:
        print(f"No PDF files found in {input_dir}")
        print(f"Please place PDF files in {input_dir.absolute()}")
        return

    # Create output directory if it doesn't exist
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 80)
    print("DEPOSITION TRANSCRIPT PDF EXTRACTOR")
    print("=" * 80)
    print(f"\nInput directory: {input_dir.absolute()}")
    print(f"Output directory: {output_dir.absolute()}")
    print(f"Found {len(pdf_files)} PDF file(s)")
    print("=" * 80)

    # Process each PDF
    for i, pdf_file in enumerate(pdf_files, 1):
        print(f"\n[{i}/{len(pdf_files)}] ", end="")
        process_pdf(pdf_file, output_dir)

    print("\n" + "=" * 80)
    print("ALL PROCESSING COMPLETE")
    print("=" * 80)
    print(f"\nProcessed {len(pdf_files)} PDF file(s)")
    print(f"Output files saved to: {output_dir.absolute()}")
    print("\nJSON Structure:")
    print("  - metadata: Document information")
    print("  - pages: Array of page objects")
    print("    - pdf_page_number: PDF file page number (1-indexed)")
    print("    - document_page_number: Printed page number on document (may be null)")
    print("    - lines: Array of line objects")
    print("      - line_number: Transcript line number (1-25, or null)")
    print("      - text: Line content")


if __name__ == "__main__":
    main()
