#!/usr/bin/env python3
"""
Example usage script for the PDF Question Paper Extractor.

This script demonstrates various ways to use the extraction pipeline.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

from paper_extractor.pipeline.extractor_pipeline import PaperExtractorPipeline
from paper_extractor.utils.file_utils import save_json

# Load environment variables
load_dotenv()


def example_basic_extraction():
    """Basic extraction example."""
    print("Example 1: Basic Extraction")
    print("-" * 60)
    
    # Get API key
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("Error: GOOGLE_API_KEY not set in .env file")
        return
    
    # Initialize pipeline
    pipeline = PaperExtractorPipeline(
        api_key=api_key,
        model="gemini-1.5-pro",
        dpi=600
    )
    
    # Run extraction
    pdf_path = "paper_extractor/input_pdfs/sample_paper.pdf"
    
    if not Path(pdf_path).exists():
        print(f"PDF not found: {pdf_path}")
        print("Place a PDF in paper_extractor/input_pdfs/ directory")
        return
    
    result = pipeline.run(pdf_path, validate=True)
    
    # Print summary
    print(f"\nExtraction Complete!")
    print(f"Total Pages: {result['total_pages']}")
    print(f"Questions Found: {result['extraction_metadata']['total_questions']}")
    print(f"Diagrams Extracted: {result['extraction_metadata']['total_diagrams']}")
    print(f"Output: paper_extractor/output/parsed.json")


def example_custom_settings():
    """Extraction with custom settings."""
    print("\n\nExample 2: Custom Settings")
    print("-" * 60)
    
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("Error: GOOGLE_API_KEY not set")
        return
    
    # Custom configuration
    pipeline = PaperExtractorPipeline(
        api_key=api_key,
        model="gemini-1.5-flash",  # Faster model
        dpi=300,  # Lower DPI for faster processing
        output_dir="custom_output",
        diagrams_dir="custom_diagrams"
    )
    
    print("Configuration:")
    print(f"  Model: gemini-1.5-flash (faster)")
    print(f"  DPI: 300 (faster processing)")
    print(f"  Output: custom_output/")


def example_batch_processing():
    """Process multiple PDFs."""
    print("\n\nExample 3: Batch Processing")
    print("-" * 60)
    
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("Error: GOOGLE_API_KEY not set")
        return
    
    pipeline = PaperExtractorPipeline(
        api_key=api_key,
        model="gemini-1.5-pro",
        dpi=600
    )
    
    # Find all PDFs
    input_dir = Path("paper_extractor/input_pdfs")
    pdf_files = list(input_dir.glob("*.pdf"))
    
    if not pdf_files:
        print(f"No PDFs found in {input_dir}")
        return
    
    print(f"Found {len(pdf_files)} PDF(s) to process")
    
    results = []
    for pdf_file in pdf_files:
        print(f"\nProcessing: {pdf_file.name}")
        try:
            result = pipeline.run(str(pdf_file), validate=True)
            results.append({
                "file": pdf_file.name,
                "questions": result['extraction_metadata']['total_questions'],
                "diagrams": result['extraction_metadata']['total_diagrams'],
                "status": "success"
            })
        except Exception as e:
            print(f"Error: {e}")
            results.append({
                "file": pdf_file.name,
                "status": "failed",
                "error": str(e)
            })
    
    # Print summary
    print("\n" + "=" * 60)
    print("BATCH PROCESSING SUMMARY")
    print("=" * 60)
    for result in results:
        status_icon = "✓" if result["status"] == "success" else "✗"
        print(f"{status_icon} {result['file']}: {result.get('questions', 0)} questions, "
              f"{result.get('diagrams', 0)} diagrams")


def example_accessing_results():
    """Access and analyze extraction results."""
    print("\n\nExample 4: Accessing Results")
    print("-" * 60)
    
    from paper_extractor.utils.file_utils import load_json
    
    output_file = "paper_extractor/output/parsed.json"
    
    if not Path(output_file).exists():
        print(f"No results found at {output_file}")
        print("Run extraction first: python main.py --pdf input_pdfs/paper.pdf")
        return
    
    # Load results
    data = load_json(output_file)
    
    # Analyze questions
    print(f"\nTotal Questions: {len(data['questions'])}")
    
    # Group by page
    questions_by_page = {}
    for q in data['questions']:
        page = q['page']
        if page not in questions_by_page:
            questions_by_page[page] = []
        questions_by_page[page].append(q['question_no'])
    
    print("\nQuestions by Page:")
    for page, questions in sorted(questions_by_page.items()):
        print(f"  Page {page}: {', '.join(questions)}")
    
    # Count equations
    total_equations = sum(len(q['equations']) for q in data['questions'])
    print(f"\nTotal Equations: {total_equations}")
    
    # List diagrams
    print(f"\nDiagrams Extracted: {data['extraction_metadata']['total_diagrams']}")
    if data.get('diagrams'):
        for page, diagrams in data['diagrams'].items():
            print(f"  Page {page}: {len(diagrams)} diagram(s)")
    
    # Validation status
    if 'validation' in data:
        validation = data['validation']
        status = "PASSED ✓" if validation['valid'] else "FAILED ✗"
        print(f"\nValidation: {status}")
        print(f"  Errors: {validation['total_errors']}")
        print(f"  Warnings: {validation['total_warnings']}")


def example_individual_services():
    """Use individual services separately."""
    print("\n\nExample 5: Using Individual Services")
    print("-" * 60)
    
    from paper_extractor.services.pdf_to_image import PDFToImageConverter
    from paper_extractor.services.gemini_ocr import GeminiOCRService
    
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("Error: GOOGLE_API_KEY not set")
        return
    
    pdf_path = "paper_extractor/input_pdfs/sample_paper.pdf"
    if not Path(pdf_path).exists():
        print(f"PDF not found: {pdf_path}")
        return
    
    # Step 1: Convert PDF to images
    print("Step 1: Converting PDF to images...")
    converter = PDFToImageConverter(dpi=600)
    pages = converter.convert(pdf_path)
    print(f"  Converted {len(pages)} pages")
    
    # Step 2: OCR first page only
    print("\nStep 2: Running OCR on first page...")
    ocr_service = GeminiOCRService(api_key=api_key, model="gemini-1.5-pro")
    page_data = ocr_service.extract_from_image(
        pages[0]['image_path'], 
        page_number=1
    )
    
    print(f"  Found {len(page_data['items'])} items on page 1")
    
    # Show item types
    from collections import Counter
    item_types = Counter(item['type'] for item in page_data['items'])
    print("\n  Item types:")
    for item_type, count in item_types.items():
        print(f"    - {item_type}: {count}")


def main():
    """Run all examples."""
    print("\n")
    print("╔════════════════════════════════════════════════════════════╗")
    print("║                                                            ║")
    print("║     PDF Question Paper Extractor - Usage Examples         ║")
    print("║                                                            ║")
    print("╚════════════════════════════════════════════════════════════╝")
    
    # Check if API key is set
    if not os.getenv("GOOGLE_API_KEY"):
        print("\n⚠️  Warning: GOOGLE_API_KEY not set in .env file")
        print("Set it up before running examples.\n")
        return
    
    # Run examples
    try:
        example_basic_extraction()
        example_custom_settings()
        example_batch_processing()
        example_accessing_results()
        example_individual_services()
        
        print("\n" + "="*60)
        print("✓ Examples completed!")
        print("="*60 + "\n")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
    except Exception as e:
        print(f"\n\n✗ Error: {e}")


if __name__ == "__main__":
    main()

