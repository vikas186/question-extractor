"""
Main extraction pipeline orchestrating all services.
Uses LangChain LCEL for pipeline composition with parallel processing.
"""

import logging
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

from langchain_core.runnables import RunnableSequence, RunnableParallel, RunnableLambda

from paper_extractor.services.pdf_to_image import PDFToImageConverter
from paper_extractor.services.gemini_ocr import GeminiOCRService
from paper_extractor.services.diagram_cropper import DiagramCropper
from paper_extractor.services.validation import ExtractionValidator, ValidationReport
from paper_extractor.utils.file_utils import save_json, create_directory

logger = logging.getLogger(__name__)


class PaperExtractorPipeline:
    """
    Main pipeline for extracting questions, diagrams, and equations from PDF question papers.
    """
    
    def __init__(self, api_key: str, model: str = "gemini-1.5-pro", dpi: int = 250,
                 output_dir: str = "paper_extractor/output",
                 page_images_dir: str = "paper_extractor/page_images",
                 diagrams_dir: str = "paper_extractor/diagrams",
                 max_workers: int = 4):
        """
        Initialize extraction pipeline.
        
        Args:
            api_key: Google API key for Gemini
            model: Gemini model name
            dpi: Image DPI for PDF conversion (default: 250 for optimal speed/quality)
            output_dir: Directory for final output
            page_images_dir: Directory for page images
            diagrams_dir: Directory for extracted diagrams
            max_workers: Maximum parallel workers for OCR (default: 4)
        """
        self.api_key = api_key
        self.model = model
        self.dpi = dpi
        self.max_workers = max_workers
        self.output_dir = Path(output_dir)
        self.page_images_dir = Path(page_images_dir)
        self.diagrams_dir = Path(diagrams_dir)
        
        # Initialize services
        self.pdf_converter = PDFToImageConverter(dpi=dpi, output_dir=str(page_images_dir))
        self.ocr_service = GeminiOCRService(api_key=api_key, model=model)
        self.diagram_cropper = DiagramCropper(output_dir=str(diagrams_dir))
        self.validator = ExtractionValidator()
        
        # Create output directories
        create_directory(str(self.output_dir))
        
        logger.info(f"Initialized pipeline with model={model}, dpi={dpi}, max_workers={max_workers}")
    
    def _cleanup_previous_extraction(self):
        """
        Clean up files from previous extraction to avoid mixing results from different PDFs.
        Deletes all diagram images and page images from previous runs.
        """
        import shutil
        
        # Clean diagrams directory
        if self.diagrams_dir.exists():
            logger.info(f"Cleaning up previous diagrams from: {self.diagrams_dir}")
            for file in self.diagrams_dir.glob("*.png"):
                try:
                    file.unlink()
                    logger.debug(f"Deleted: {file}")
                except Exception as e:
                    logger.warning(f"Could not delete {file}: {e}")
        
        # Clean page images directory
        if self.page_images_dir.exists():
            logger.info(f"Cleaning up previous page images from: {self.page_images_dir}")
            for file in self.page_images_dir.glob("*.png"):
                try:
                    file.unlink()
                    logger.debug(f"Deleted: {file}")
                except Exception as e:
                    logger.warning(f"Could not delete {file}: {e}")
        
        logger.info("✓ Cleanup complete")
    
    def run(self, pdf_path: str, validate: bool = True) -> Dict[str, Any]:
        """
        Run the complete extraction pipeline.
        
        Args:
            pdf_path: Path to PDF file
            validate: Whether to run validation
            
        Returns:
            Complete extraction results
        """
        logger.info(f"Starting extraction pipeline for: {pdf_path}")
        start_time = datetime.now()
        
        # Clean up previous extraction files
        self._cleanup_previous_extraction()
        
        try:
            # Step 1: Convert PDF to images
            logger.info("Step 1: Converting PDF to images...")
            page_images = self.pdf_converter.convert(pdf_path, clean_output=True)
            logger.info(f"Converted {len(page_images)} pages")
            
            # Step 2: Extract data from each page using Gemini OCR
            logger.info("Step 2: Extracting data with Gemini OCR...")
            extracted_pages = self._extract_all_pages(page_images)
            logger.info(f"Extracted data from {len(extracted_pages)} pages")
            
            # Step 3: Extract diagrams
            logger.info("Step 3: Extracting diagrams...")
            diagram_map = self._extract_all_diagrams(page_images, extracted_pages)
            total_diagrams = sum(len(diagrams) for diagrams in diagram_map.values())
            logger.info(f"Extracted {total_diagrams} diagrams")
            
            # Step 4: Validate extraction
            validation_report = None
            if validate:
                logger.info("Step 4: Validating extraction...")
                validation_report = self.validator.validate(extracted_pages, diagram_map)
                logger.info(f"Validation: {len(validation_report.errors)} errors, "
                          f"{len(validation_report.warnings)} warnings")
            
            # Step 5: Assemble final output
            logger.info("Step 5: Assembling final output...")
            result = self._assemble_output(
                pdf_path, extracted_pages, diagram_map, validation_report
            )
            
            # Step 6: Save output
            output_file = self.output_dir / "parsed.json"
            save_json(result, str(output_file), indent=2)
            logger.info(f"Saved output to: {output_file}")
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            logger.info(f"Pipeline complete in {duration:.2f} seconds")
            
            return result
            
        except Exception as e:
            logger.error(f"Pipeline failed: {e}", exc_info=True)
            raise
    
    def _extract_all_pages(self, page_images: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Extract data from all pages in parallel for faster processing.
        
        Args:
            page_images: List of page image metadata
            
        Returns:
            List of extracted page data (ordered by page number)
        """
        logger.info(f"Processing {len(page_images)} pages with {self.max_workers} parallel workers")
        
        def extract_single_page(page_info):
            """Extract single page (for parallel execution)"""
            page_number = page_info["page_number"]
            image_path = page_info["image_path"]
            
            try:
                logger.info(f"Extracting page {page_number}...")
                page_data = self.ocr_service.extract_from_image(image_path, page_number)
                return page_number, page_data
            except Exception as e:
                logger.error(f"Failed to extract page {page_number}: {e}")
                return page_number, {
                    "page": page_number,
                    "error": str(e),
                    "items": []
                }
        
        # Process pages in parallel
        results = {}
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_page = {
                executor.submit(extract_single_page, page_info): page_info["page_number"]
                for page_info in page_images
            }
            
            for future in as_completed(future_to_page):
                page_num, page_data = future.result()
                results[page_num] = page_data
                logger.info(f"✓ Page {page_num} complete ({len(results)}/{len(page_images)})")
        
        # Return pages in correct order
        extracted_pages = [results[i] for i in sorted(results.keys())]
        return extracted_pages
    
    def _extract_all_diagrams(self, page_images: List[Dict[str, Any]], 
                             extracted_pages: List[Dict[str, Any]]) -> Dict[int, List[Dict[str, Any]]]:
        """
        Extract diagrams from all pages in parallel.
        
        Args:
            page_images: List of page image metadata
            extracted_pages: List of extracted page data
            
        Returns:
            Dictionary mapping page numbers to extracted diagrams
        """
        logger.info(f"Extracting diagrams from {len(page_images)} pages in parallel")
        
        def extract_page_diagrams(page_info, page_data):
            """Extract diagrams from single page"""
            page_number = page_info["page_number"]
            image_path = page_info["image_path"]
            
            try:
                diagrams = self.diagram_cropper.extract_diagrams(image_path, page_data)
                if diagrams:
                    logger.info(f"Page {page_number}: Extracted {len(diagrams)} diagrams")
                    return page_number, diagrams
                return page_number, []
            except Exception as e:
                logger.error(f"Failed to extract diagrams from page {page_number}: {e}")
                return page_number, []
        
        diagram_map = {}
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = [
                executor.submit(extract_page_diagrams, page_info, page_data)
                for page_info, page_data in zip(page_images, extracted_pages)
            ]
            
            for future in as_completed(futures):
                page_num, diagrams = future.result()
                if diagrams:
                    diagram_map[page_num] = diagrams
        
        return diagram_map
    
    def _assemble_output(self, pdf_path: str, 
                        extracted_pages: List[Dict[str, Any]],
                        diagram_map: Dict[int, List[Dict[str, Any]]],
                        validation_report: Optional[ValidationReport]) -> Dict[str, Any]:
        """
        Assemble final structured output.
        
        Args:
            pdf_path: Original PDF path
            extracted_pages: List of extracted page data
            diagram_map: Diagram extraction results
            validation_report: Validation report
            
        Returns:
            Complete structured output
        """
        # Collect all questions
        questions = []
        
        for page_data in extracted_pages:
            page_number = page_data.get("page", 0)
            items = page_data.get("items", [])
            
            # Group items by question
            current_question = None
            
            for item in items:
                item_type = item.get("type")
                
                if item_type == "text" and item.get("question_no"):
                    # Start new question
                    question_id = str(uuid.uuid4())
                    current_question = {
                        "id": question_id,
                        "page": page_number,
                        "question_no": item["question_no"],
                        "text": item.get("content", ""),
                        "position": item.get("position", []),
                        "equations": [],
                        "diagrams": [],
                        "tables": []
                    }
                    questions.append(current_question)
                
                elif item_type == "equation" and current_question:
                    # Add equation to current question
                    current_question["equations"].append({
                        "latex": item.get("latex", ""),
                        "position": item.get("position", [])
                    })
                
                elif item_type == "diagram":
                    # Find corresponding extracted diagram by matching bbox
                    page_diagrams = diagram_map.get(page_number, [])
                    item_bbox = item.get("bbox", [])
                    
                    # Try to find matching diagram by bbox
                    matched = False
                    for diagram in page_diagrams:
                        if diagram.get("type") == "diagram":
                            diagram_bbox = diagram.get("bbox", [])
                            # Check if bboxes match (with small tolerance)
                            if diagram_bbox and item_bbox and len(diagram_bbox) == 4 and len(item_bbox) == 4:
                                # Bboxes match if all coordinates are within 10 pixels
                                bbox_match = all(abs(diagram_bbox[i] - item_bbox[i]) < 10 for i in range(4))
                                if bbox_match:
                                    diagram_info = {
                                        "image_path": diagram.get("image_path", ""),
                                        "bbox": diagram.get("bbox", []),
                                        "description": diagram.get("description", "")
                                    }
                                    if current_question:
                                        current_question["diagrams"].append(diagram_info)
                                        matched = True
                                        break  # Only add this one diagram
                    
                    # If no match found, log warning
                    if not matched and page_diagrams:
                        logger.warning(f"Page {page_number}: Could not match diagram item bbox {item_bbox} to extracted diagrams")
                
                elif item_type == "table":
                    table_info = {
                        "content": item.get("content", ""),
                        "bbox": item.get("bbox", [])
                    }
                    if current_question:
                        current_question["tables"].append(table_info)
        
        # Build complete output
        output = {
            "source_pdf": str(Path(pdf_path).name),
            "total_pages": len(extracted_pages),
            "extraction_metadata": {
                "dpi": self.dpi,
                "model": self.model,
                "timestamp": datetime.now().isoformat(),
                "total_questions": len(questions),
                "total_diagrams": sum(len(d) for d in diagram_map.values())
            },
            "questions": questions,
            "pages": extracted_pages,
            "diagrams": diagram_map
        }
        
        # Add validation report if available
        if validation_report:
            output["validation"] = validation_report.get_summary()
        
        return output
    
    def create_lcel_pipeline(self):
        """
        Create LangChain LCEL pipeline (alternative implementation).
        
        Returns:
            RunnableSequence pipeline
        """
        # Define pipeline steps as RunnableLambda
        pdf_to_images_step = RunnableLambda(
            lambda x: self.pdf_converter.convert(x["pdf_path"])
        )
        
        ocr_step = RunnableLambda(
            lambda x: [self.ocr_service.extract_from_image(
                page["image_path"], page["page_number"]
            ) for page in x]
        )
        
        diagram_step = RunnableLambda(
            lambda x: {
                "extracted_pages": x,
                "diagrams": self._extract_diagrams_from_pages(x)
            }
        )
        
        validation_step = RunnableLambda(
            lambda x: {
                **x,
                "validation": self.validator.validate(
                    x["extracted_pages"], x.get("diagrams")
                )
            }
        )
        
        assembly_step = RunnableLambda(
            lambda x: self._assemble_output(
                x.get("pdf_path", ""),
                x["extracted_pages"],
                x.get("diagrams", {}),
                x.get("validation")
            )
        )
        
        # Compose pipeline
        pipeline = (
            pdf_to_images_step
            | ocr_step
            | diagram_step
            | validation_step
            | assembly_step
        )
        
        return pipeline
    
    def _extract_diagrams_from_pages(self, extracted_pages: List[Dict[str, Any]]) -> Dict[int, List[Dict[str, Any]]]:
        """Helper to extract diagrams from pages."""
        diagram_map = {}
        for page_data in extracted_pages:
            page = page_data.get("page", 0)
            # This is a simplified version - in practice would need image paths
            diagram_map[page] = []
        return diagram_map


class ParallelPipelineExecutor:
    """
    Pipeline executor with parallel page processing using RunnableParallel.
    """
    
    def __init__(self, pipeline: PaperExtractorPipeline):
        """
        Initialize parallel executor.
        
        Args:
            pipeline: Base pipeline instance
        """
        self.pipeline = pipeline
    
    def process_pages_parallel(self, page_images: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Process multiple pages in parallel using RunnableParallel.
        
        Args:
            page_images: List of page image metadata
            
        Returns:
            List of extracted page data
        """
        # Create parallel runnable for each page
        page_runnables = {}
        
        for page_info in page_images:
            page_number = page_info["page_number"]
            image_path = page_info["image_path"]
            
            page_runnable = RunnableLambda(
                lambda x, p=page_number, img=image_path: 
                self.pipeline.ocr_service.extract_from_image(img, p)
            )
            
            page_runnables[f"page_{page_number}"] = page_runnable
        
        # Execute in parallel
        parallel_pipeline = RunnableParallel(**page_runnables)
        results = parallel_pipeline.invoke({})
        
        # Convert back to list
        return [results[f"page_{i+1}"] for i in range(len(page_images))]


def create_pipeline(api_key: str, model: str = "gemini-1.5-pro", 
                   dpi: int = 250, max_workers: int = 4) -> PaperExtractorPipeline:
    """
    Factory function to create extraction pipeline with parallel processing.
    
    Args:
        api_key: Google API key
        model: Gemini model name
        dpi: Image DPI (default: 250 for optimal speed/quality)
        max_workers: Maximum parallel workers (default: 4 for optimal speed)
        
    Returns:
        Initialized pipeline
    """
    return PaperExtractorPipeline(api_key=api_key, model=model, dpi=dpi, max_workers=max_workers)

