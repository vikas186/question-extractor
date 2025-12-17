#!/usr/bin/env python3
"""
PDF Question Paper Extractor - Main CLI Entry Point

Extracts questions, diagrams, equations, and tables from PDF question papers
using Gemini Vision OCR and LangChain.

Usage:
    python main.py --pdf input_pdfs/paper1.pdf
    python main.py --pdf paper.pdf --dpi 600 --model gemini-1.5-pro
    python main.py --pdf paper.pdf --output-dir custom_output --no-validate
"""

import argparse
import logging
import os
import sys
from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv
from tqdm import tqdm

from paper_extractor.pipeline.extractor_pipeline import PaperExtractorPipeline
from paper_extractor.utils.file_utils import create_directory

# Load environment variables
load_dotenv()


def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None) -> None:
    """
    Configure logging for the application.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_file: Optional log file path
    """
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    handlers = [logging.StreamHandler(sys.stdout)]
    
    if log_file:
        # Create log directory
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_file))
    
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format=log_format,
        handlers=handlers
    )


def parse_arguments() -> argparse.Namespace:
    """
    Parse command-line arguments.
    
    Returns:
        Parsed arguments
    """
    parser = argparse.ArgumentParser(
        description="Extract questions, diagrams, and equations from PDF question papers",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --pdf input_pdfs/paper1.pdf
  python main.py --pdf paper.pdf --dpi 600 --model gemini-1.5-flash
  python main.py --pdf paper.pdf --output-dir my_output --log-level DEBUG
  
Environment Variables:
  GOOGLE_API_KEY    Google API key for Gemini (required)
  GEMINI_MODEL      Default Gemini model (optional)
  DPI               Default DPI for PDF conversion (optional)
        """
    )
    
    # Required arguments
    parser.add_argument(
        "--pdf",
        type=str,
        required=True,
        help="Path to PDF question paper file"
    )
    
    # Optional arguments
    parser.add_argument(
        "--dpi",
        type=int,
        default=int(os.getenv("DPI", "600")),
        help="DPI for PDF to image conversion (default: 600)"
    )
    
    parser.add_argument(
        "--model",
        type=str,
        default=os.getenv("GEMINI_MODEL", "gemini-1.5-pro"),
        choices=["gemini-1.5-pro", "gemini-1.5-flash"],
        help="Gemini model to use (default: gemini-1.5-pro)"
    )
    
    parser.add_argument(
        "--api-key",
        type=str,
        default=os.getenv("GOOGLE_API_KEY"),
        help="Google API key (default: from GOOGLE_API_KEY env variable)"
    )
    
    parser.add_argument(
        "--output-dir",
        type=str,
        default="paper_extractor/output",
        help="Output directory for results (default: paper_extractor/output)"
    )
    
    parser.add_argument(
        "--page-images-dir",
        type=str,
        default="paper_extractor/page_images",
        help="Directory for page images (default: paper_extractor/page_images)"
    )
    
    parser.add_argument(
        "--diagrams-dir",
        type=str,
        default="paper_extractor/diagrams",
        help="Directory for extracted diagrams (default: paper_extractor/diagrams)"
    )
    
    parser.add_argument(
        "--no-validate",
        action="store_true",
        help="Skip validation step"
    )
    
    parser.add_argument(
        "--log-level",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level (default: INFO)"
    )
    
    parser.add_argument(
        "--log-file",
        type=str,
        help="Optional log file path"
    )
    
    return parser.parse_args()


def validate_inputs(args: argparse.Namespace) -> None:
    """
    Validate input arguments.
    
    Args:
        args: Parsed arguments
        
    Raises:
        SystemExit: If validation fails
    """
    # Check PDF file exists
    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        print(f"Error: PDF file not found: {args.pdf}")
        sys.exit(1)
    
    if not pdf_path.suffix.lower() == '.pdf':
        print(f"Error: File must be a PDF: {args.pdf}")
        sys.exit(1)
    
    # Check API key
    if not args.api_key:
        print("Error: Google API key not provided.")
        print("Set GOOGLE_API_KEY environment variable or use --api-key argument")
        print("\nGet your API key from: https://makersuite.google.com/app/apikey")
        sys.exit(1)
    
    # Validate DPI
    if args.dpi < 72 or args.dpi > 1200:
        print(f"Warning: DPI value {args.dpi} is outside recommended range (300-600)")


def print_banner():
    """Print application banner."""
    banner = """
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║        PDF Question Paper Extractor with Gemini Vision       ║
║                                                               ║
║  Extracts: Questions • Diagrams • Equations • Tables         ║
║  Technology: LangChain + Gemini Vision + OpenCV              ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
    """
    print(banner)


def print_summary(result: dict, duration: float):
    """
    Print extraction summary.
    
    Args:
        result: Extraction result dictionary
        duration: Execution duration in seconds
    """
    metadata = result.get("extraction_metadata", {})
    validation = result.get("validation", {})
    
    print("\n" + "="*60)
    print("EXTRACTION SUMMARY")
    print("="*60)
    print(f"Source PDF:        {result.get('source_pdf', 'N/A')}")
    print(f"Total Pages:       {result.get('total_pages', 0)}")
    print(f"Questions Found:   {metadata.get('total_questions', 0)}")
    print(f"Diagrams Extracted: {metadata.get('total_diagrams', 0)}")
    print(f"Model Used:        {metadata.get('model', 'N/A')}")
    print(f"DPI:               {metadata.get('dpi', 'N/A')}")
    print(f"Duration:          {duration:.2f} seconds")
    
    if validation:
        print("\n" + "-"*60)
        print("VALIDATION RESULTS")
        print("-"*60)
        status = "✓ PASSED" if validation.get("valid") else "✗ FAILED"
        print(f"Status:            {status}")
        print(f"Errors:            {validation.get('total_errors', 0)}")
        print(f"Warnings:          {validation.get('total_warnings', 0)}")
        
        if validation.get("errors"):
            print("\nErrors:")
            for error in validation["errors"][:5]:  # Show first 5
                print(f"  • {error}")
            if len(validation["errors"]) > 5:
                print(f"  ... and {len(validation['errors']) - 5} more")
        
        if validation.get("warnings"):
            print("\nWarnings:")
            for warning in validation["warnings"][:3]:  # Show first 3
                print(f"  • {warning}")
            if len(validation["warnings"]) > 3:
                print(f"  ... and {len(validation['warnings']) - 3} more")
    
    print("\n" + "="*60)
    print(f"Output saved to: {result.get('output_path', 'paper_extractor/output')}")
    print("="*60 + "\n")


def main():
    """Main entry point."""
    # Parse arguments
    args = parse_arguments()
    
    # Setup logging
    setup_logging(args.log_level, args.log_file)
    logger = logging.getLogger(__name__)
    
    # Print banner
    print_banner()
    
    # Validate inputs
    validate_inputs(args)
    
    # Log configuration
    logger.info("Starting PDF Question Paper Extractor")
    logger.info(f"PDF: {args.pdf}")
    logger.info(f"Model: {args.model}")
    logger.info(f"DPI: {args.dpi}")
    logger.info(f"Output directory: {args.output_dir}")
    
    try:
        # Initialize pipeline
        print("\n🔧 Initializing extraction pipeline...")
        pipeline = PaperExtractorPipeline(
            api_key=args.api_key,
            model=args.model,
            dpi=args.dpi,
            output_dir=args.output_dir,
            page_images_dir=args.page_images_dir,
            diagrams_dir=args.diagrams_dir
        )
        
        # Run extraction
        print(f"📄 Processing PDF: {Path(args.pdf).name}")
        print(f"⚙️  Using {args.model} with {args.dpi} DPI")
        print("\n" + "-"*60)
        
        start_time = datetime.now()
        
        with tqdm(total=5, desc="Overall Progress", unit="step") as pbar:
            # Step 1: PDF to Images
            pbar.set_description("Converting PDF to images")
            result = pipeline.run(
                pdf_path=args.pdf,
                validate=not args.no_validate
            )
            pbar.update(5)
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # Add output path to result
        result["output_path"] = args.output_dir
        
        # Print summary
        print_summary(result, duration)
        
        # Exit with appropriate code
        if not args.no_validate:
            validation = result.get("validation", {})
            if not validation.get("valid", True):
                logger.warning("Validation found issues - check output for details")
                sys.exit(1)
        
        print("✓ Extraction completed successfully!")
        sys.exit(0)
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        logger.info("Process interrupted by user")
        sys.exit(130)
        
    except Exception as e:
        print(f"\n\n✗ Error: {e}")
        logger.error(f"Extraction failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    from typing import Optional
    main()

