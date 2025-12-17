"""
Diagram extraction service with OpenCV fallback.
Extracts diagrams, tables, and figures from page images using bounding boxes.
"""

import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import cv2
import numpy as np
from PIL import Image

from paper_extractor.utils.bbox_utils import validate_bbox, clip_bbox, expand_bbox

logger = logging.getLogger(__name__)


class DiagramCropper:
    """Extracts diagrams from images using bounding boxes with OpenCV fallback."""
    
    def __init__(self, output_dir: str = "paper_extractor/diagrams",
                 use_opencv_fallback: bool = True):
        """
        Initialize diagram cropper.
        
        Args:
            output_dir: Directory to save extracted diagrams
            use_opencv_fallback: Enable OpenCV fallback for missing bboxes
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.use_opencv_fallback = use_opencv_fallback
        
        logger.info(f"Initialized diagram cropper, output: {output_dir}")
    
    def extract_diagrams(self, image_path: str, page_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extract all diagrams from a page image.
        
        Args:
            image_path: Path to page image
            page_data: Extracted page data containing diagram items
            
        Returns:
            List of extracted diagram info:
            [
                {
                    "type": "diagram",
                    "image_path": "diagrams/page_1_diagram_1.png",
                    "bbox": [x1, y1, x2, y2],
                    "description": "..."
                },
                ...
            ]
        """
        page_number = page_data.get("page", 1)
        items = page_data.get("items", [])
        
        # Filter diagram and table items
        diagram_items = [item for item in items if item["type"] in ["diagram", "table"]]
        
        logger.info(f"Found {len(diagram_items)} diagrams/tables on page {page_number}")
        
        # Load image
        image = Image.open(image_path)
        img_width, img_height = image.size
        
        extracted_diagrams = []
        
        # Extract using bounding boxes from Gemini
        for idx, item in enumerate(diagram_items, start=1):
            bbox = item.get("bbox")
            
            if bbox and validate_bbox(bbox, img_width, img_height):
                # Use Gemini bbox
                diagram_info = self._extract_with_bbox(
                    image, bbox, page_number, idx, item
                )
                extracted_diagrams.append(diagram_info)
            elif self.use_opencv_fallback:
                # Try OpenCV fallback
                logger.warning(f"Invalid/missing bbox for diagram {idx}, trying OpenCV fallback")
                # For now, skip OpenCV fallback for individual items
                # Could be enhanced to detect diagrams in specific regions
                pass
        
        # If no diagrams found but OpenCV fallback is enabled, try to detect
        if not extracted_diagrams and self.use_opencv_fallback:
            logger.info("No valid diagram bboxes found, attempting OpenCV detection")
            opencv_diagrams = self._detect_diagrams_opencv(image_path, page_number)
            extracted_diagrams.extend(opencv_diagrams)
        
        logger.info(f"Extracted {len(extracted_diagrams)} diagrams from page {page_number}")
        return extracted_diagrams
    
    def _extract_with_bbox(self, image: Image.Image, bbox: List[float], 
                          page_number: int, diagram_idx: int,
                          item: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract diagram using bounding box with generous padding.
        
        Args:
            image: PIL Image object
            bbox: Bounding box [x1, y1, x2, y2]
            page_number: Page number
            diagram_idx: Diagram index on page
            item: Original item data
            
        Returns:
            Extracted diagram info
        """
        img_width, img_height = image.size
        
        # Add extremely generous padding for complete diagram capture
        # This ensures entire grids, labels, borders, and surrounding space are fully captured
        x1, y1, x2, y2 = bbox
        width = x2 - x1
        height = y2 - y1
        
        # Add 80% padding on all sides (minimum 80 pixels)
        # Very aggressive padding to capture complete grids from corner to corner
        padding_x = max(int(width * 0.80), 80)
        padding_y = max(int(height * 0.80), 80)
        
        # Expand bounding box with padding
        x1 = x1 - padding_x
        y1 = y1 - padding_y
        x2 = x2 + padding_x
        y2 = y2 + padding_y
        
        # Clip expanded bbox to image boundaries
        bbox_padded = [x1, y1, x2, y2]
        bbox_clipped = clip_bbox(bbox_padded, img_width, img_height)
        x1, y1, x2, y2 = [int(coord) for coord in bbox_clipped]
        
        # Crop image with padding
        cropped = image.crop((x1, y1, x2, y2))
        
        # Generate output filename
        output_filename = f"page_{page_number}_diagram_{diagram_idx}.png"
        output_path = self.output_dir / output_filename
        
        # Save cropped image
        cropped.save(output_path, 'PNG')
        
        logger.debug(f"Saved diagram: {output_path}")
        
        return {
            "type": item.get("type", "diagram"),
            "image_path": str(output_path),
            "bbox": bbox,
            "description": item.get("description", ""),
            "page": page_number,
            "index": diagram_idx
        }
    
    def _detect_diagrams_opencv(self, image_path: str, page_number: int) -> List[Dict[str, Any]]:
        """
        Detect diagrams using OpenCV contour detection.
        
        Args:
            image_path: Path to page image
            page_number: Page number
            
        Returns:
            List of detected diagram info
        """
        # Read image
        img = cv2.imread(image_path)
        if img is None:
            logger.error(f"Failed to load image: {image_path}")
            return []
        
        height, width = img.shape[:2]
        
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Apply adaptive thresholding
        binary = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY_INV, 11, 2
        )
        
        # Find contours
        contours, _ = cv2.findContours(
            binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        
        # Filter contours by size and aspect ratio
        detected_diagrams = []
        min_area = (width * height) * 0.01  # At least 1% of page
        max_area = (width * height) * 0.5   # At most 50% of page
        
        valid_bboxes = []
        for contour in contours:
            area = cv2.contourArea(contour)
            
            if min_area < area < max_area:
                x, y, w, h = cv2.boundingRect(contour)
                aspect_ratio = w / h if h > 0 else 0
                
                # Filter by aspect ratio (diagrams are usually not too elongated)
                if 0.2 < aspect_ratio < 5.0:
                    bbox = [x, y, x + w, y + h]
                    valid_bboxes.append(bbox)
        
        # Remove overlapping boxes (keep larger ones)
        filtered_bboxes = self._filter_overlapping_bboxes(valid_bboxes)
        
        # Extract diagrams
        pil_image = Image.open(image_path)
        
        for idx, bbox in enumerate(filtered_bboxes, start=1):
            item = {"type": "diagram", "description": "OpenCV detected diagram"}
            diagram_info = self._extract_with_bbox(
                pil_image, bbox, page_number, idx, item
            )
            detected_diagrams.append(diagram_info)
        
        logger.info(f"OpenCV detected {len(detected_diagrams)} diagrams on page {page_number}")
        return detected_diagrams
    
    def _filter_overlapping_bboxes(self, bboxes: List[List[float]], 
                                   iou_threshold: float = 0.5) -> List[List[float]]:
        """
        Filter overlapping bounding boxes, keeping larger ones.
        
        Args:
            bboxes: List of bounding boxes
            iou_threshold: IoU threshold for overlap detection
            
        Returns:
            Filtered list of bounding boxes
        """
        if not bboxes:
            return []
        
        # Sort by area (largest first)
        bboxes = sorted(bboxes, key=lambda b: (b[2]-b[0])*(b[3]-b[1]), reverse=True)
        
        filtered = []
        for bbox in bboxes:
            # Check if this bbox overlaps significantly with any kept bbox
            overlaps = False
            for kept_bbox in filtered:
                iou = self._calculate_iou(bbox, kept_bbox)
                if iou > iou_threshold:
                    overlaps = True
                    break
            
            if not overlaps:
                filtered.append(bbox)
        
        return filtered
    
    def _calculate_iou(self, bbox1: List[float], bbox2: List[float]) -> float:
        """Calculate IoU between two bboxes."""
        x1_1, y1_1, x2_1, y2_1 = bbox1
        x1_2, y1_2, x2_2, y2_2 = bbox2
        
        # Intersection
        x1_i = max(x1_1, x1_2)
        y1_i = max(y1_1, y1_2)
        x2_i = min(x2_1, x2_2)
        y2_i = min(y2_1, y2_2)
        
        if x2_i <= x1_i or y2_i <= y1_i:
            return 0.0
        
        intersection = (x2_i - x1_i) * (y2_i - y1_i)
        
        # Union
        area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
        area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0.0
    
    def extract_tables(self, image_path: str, page_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extract tables specifically (can be enhanced with specialized table detection).
        
        Args:
            image_path: Path to page image
            page_data: Extracted page data
            
        Returns:
            List of extracted table info
        """
        # For now, use same logic as diagrams
        page_number = page_data.get("page", 1)
        items = page_data.get("items", [])
        
        table_items = [item for item in items if item["type"] == "table"]
        
        if not table_items:
            return []
        
        image = Image.open(image_path)
        img_width, img_height = image.size
        
        extracted_tables = []
        
        for idx, item in enumerate(table_items, start=1):
            bbox = item.get("bbox")
            
            if bbox and validate_bbox(bbox, img_width, img_height):
                table_info = self._extract_with_bbox(
                    image, bbox, page_number, idx, item
                )
                table_info["type"] = "table"
                table_info["content"] = item.get("content", "")
                extracted_tables.append(table_info)
        
        return extracted_tables


def extract_diagrams_from_page(image_path: str, page_data: Dict[str, Any],
                               output_dir: str = "paper_extractor/diagrams") -> List[Dict[str, Any]]:
    """
    Convenience function to extract diagrams from a page.
    
    Args:
        image_path: Path to page image
        page_data: Extracted page data
        output_dir: Output directory for diagrams
        
    Returns:
        List of extracted diagram info
    """
    cropper = DiagramCropper(output_dir=output_dir)
    return cropper.extract_diagrams(image_path, page_data)

