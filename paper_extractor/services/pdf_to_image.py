"""
PDF to image conversion service.
Converts PDF pages to high-resolution images for OCR processing.
"""

import logging
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from pdf2image import convert_from_path
from PIL import Image

logger = logging.getLogger(__name__)

# Get poppler path from environment or use default
POPPLER_PATH = os.getenv("POPPLER_PATH", r"C:\Users\Asus\poppler\poppler-24.08.0\Library\bin")


class PDFToImageConverter:
    """Converts PDF pages to images with configurable DPI."""
    
    def __init__(self, dpi: int = 250, output_dir: str = "paper_extractor/page_images"):
        """
        Initialize PDF to image converter.
        
        Args:
            dpi: Dots per inch for image conversion (default: 250 for optimal speed/quality balance)
            output_dir: Directory to save page images
        """
        self.dpi = dpi
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Initialized PDF converter with DPI={dpi}")
    
    def convert(self, pdf_path: str, clean_output: bool = True) -> List[Dict[str, Any]]:
        """
        Convert PDF to images.
        
        Args:
            pdf_path: Path to PDF file
            clean_output: If True, remove existing page images before conversion
            
        Returns:
            List of dictionaries containing page metadata:
            [
                {
                    "page_number": 1,
                    "image_path": "path/to/page_1.png",
                    "width": 2480,
                    "height": 3508
                },
                ...
            ]
            
        Raises:
            FileNotFoundError: If PDF file doesn't exist
            Exception: If PDF conversion fails
        """
        pdf_path = Path(pdf_path)
        
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        logger.info(f"Converting PDF: {pdf_path}")
        logger.info(f"DPI: {self.dpi}")
        
        # Clean output directory if requested
        if clean_output:
            self._clean_output_directory()
        
        try:
            # Convert PDF to images
            images = convert_from_path(
                str(pdf_path),
                dpi=self.dpi,
                fmt='png',
                thread_count=4,
                poppler_path=POPPLER_PATH if Path(POPPLER_PATH).exists() else None
            )
            
            logger.info(f"Successfully converted {len(images)} pages")
            
            # Save images and collect metadata
            page_data = []
            for page_num, image in enumerate(images, start=1):
                image_path = self.output_dir / f"page_{page_num}.png"
                
                # Save image
                image.save(str(image_path), 'PNG', optimize=True)
                
                # Collect metadata
                width, height = image.size
                page_info = {
                    "page_number": page_num,
                    "image_path": str(image_path),
                    "width": width,
                    "height": height
                }
                page_data.append(page_info)
                
                logger.debug(f"Saved page {page_num}: {image_path} ({width}x{height})")
            
            logger.info(f"All pages saved to: {self.output_dir}")
            return page_data
            
        except Exception as e:
            logger.error(f"Failed to convert PDF: {e}")
            raise Exception(f"PDF conversion failed: {e}. "
                          f"Make sure poppler is installed. "
                          f"Windows: Install via https://github.com/oschwartz10612/poppler-windows/releases/")
    
    def convert_single_page(self, pdf_path: str, page_number: int) -> Dict[str, Any]:
        """
        Convert a single page from PDF to image.
        
        Args:
            pdf_path: Path to PDF file
            page_number: Page number to convert (1-indexed)
            
        Returns:
            Dictionary containing page metadata
        """
        pdf_path = Path(pdf_path)
        
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        logger.info(f"Converting page {page_number} from: {pdf_path}")
        
        try:
            # Convert single page
            images = convert_from_path(
                str(pdf_path),
                dpi=self.dpi,
                first_page=page_number,
                last_page=page_number,
                fmt='png',
                poppler_path=POPPLER_PATH if Path(POPPLER_PATH).exists() else None
            )
            
            if not images:
                raise ValueError(f"Could not extract page {page_number}")
            
            image = images[0]
            image_path = self.output_dir / f"page_{page_number}.png"
            
            # Save image
            image.save(str(image_path), 'PNG', optimize=True)
            
            # Collect metadata
            width, height = image.size
            page_info = {
                "page_number": page_number,
                "image_path": str(image_path),
                "width": width,
                "height": height
            }
            
            logger.info(f"Saved page {page_number}: {image_path}")
            return page_info
            
        except Exception as e:
            logger.error(f"Failed to convert page {page_number}: {e}")
            raise
    
    def _clean_output_directory(self) -> None:
        """Remove all existing page images from output directory."""
        for file in self.output_dir.glob("page_*.png"):
            file.unlink()
        logger.debug(f"Cleaned output directory: {self.output_dir}")
    
    def get_page_count(self, pdf_path: str) -> int:
        """
        Get number of pages in PDF without full conversion.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Number of pages
        """
        try:
            # Use low DPI for quick page count
            images = convert_from_path(
                str(pdf_path), 
                dpi=72,
                poppler_path=POPPLER_PATH if Path(POPPLER_PATH).exists() else None
            )
            return len(images)
        except Exception as e:
            logger.error(f"Failed to get page count: {e}")
            raise


def convert_pdf_to_images(pdf_path: str, dpi: int = 250, 
                         output_dir: str = "paper_extractor/page_images") -> List[Dict[str, Any]]:
    """
    Convenience function to convert PDF to images.
    
    Args:
        pdf_path: Path to PDF file
        dpi: Dots per inch for conversion (default: 250 for optimal speed/quality)
        output_dir: Output directory for images
        
    Returns:
        List of page metadata dictionaries
    """
    converter = PDFToImageConverter(dpi=dpi, output_dir=output_dir)
    return converter.convert(pdf_path)

