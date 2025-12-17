"""
Bounding box utilities for coordinate manipulation and validation.
"""

from typing import List, Tuple, Optional
import numpy as np


BBox = List[float]  # [x1, y1, x2, y2]


def validate_bbox(bbox: BBox, img_width: Optional[int] = None, 
                  img_height: Optional[int] = None) -> bool:
    """
    Validate bounding box format and ranges.
    
    Args:
        bbox: Bounding box [x1, y1, x2, y2]
        img_width: Optional image width for bounds checking
        img_height: Optional image height for bounds checking
        
    Returns:
        True if valid, False otherwise
    """
    if not bbox or len(bbox) != 4:
        return False
    
    x1, y1, x2, y2 = bbox
    
    # Check if coordinates are valid numbers
    if not all(isinstance(coord, (int, float)) for coord in bbox):
        return False
    
    # Check if x2 > x1 and y2 > y1
    if x2 <= x1 or y2 <= y1:
        return False
    
    # Check if coordinates are non-negative
    if any(coord < 0 for coord in bbox):
        return False
    
    # Check if within image bounds
    if img_width is not None and (x1 >= img_width or x2 > img_width):
        return False
    
    if img_height is not None and (y1 >= img_height or y2 > img_height):
        return False
    
    return True


def normalize_bbox(bbox: BBox, img_width: int, img_height: int) -> BBox:
    """
    Normalize bounding box coordinates to [0, 1] range.
    
    Args:
        bbox: Bounding box [x1, y1, x2, y2] in absolute coordinates
        img_width: Image width
        img_height: Image height
        
    Returns:
        Normalized bounding box [x1, y1, x2, y2] in [0, 1] range
    """
    x1, y1, x2, y2 = bbox
    return [
        x1 / img_width,
        y1 / img_height,
        x2 / img_width,
        y2 / img_height
    ]


def denormalize_bbox(bbox: BBox, img_width: int, img_height: int) -> BBox:
    """
    Convert normalized bounding box to absolute coordinates.
    
    Args:
        bbox: Normalized bounding box [x1, y1, x2, y2] in [0, 1] range
        img_width: Image width
        img_height: Image height
        
    Returns:
        Bounding box in absolute coordinates
    """
    x1, y1, x2, y2 = bbox
    return [
        int(x1 * img_width),
        int(y1 * img_height),
        int(x2 * img_width),
        int(y2 * img_height)
    ]


def calculate_iou(bbox1: BBox, bbox2: BBox) -> float:
    """
    Calculate Intersection over Union (IoU) between two bounding boxes.
    
    Args:
        bbox1: First bounding box [x1, y1, x2, y2]
        bbox2: Second bounding box [x1, y1, x2, y2]
        
    Returns:
        IoU score between 0 and 1
    """
    x1_1, y1_1, x2_1, y2_1 = bbox1
    x1_2, y1_2, x2_2, y2_2 = bbox2
    
    # Calculate intersection area
    x1_i = max(x1_1, x1_2)
    y1_i = max(y1_1, y1_2)
    x2_i = min(x2_1, x2_2)
    y2_i = min(y2_1, y2_2)
    
    if x2_i <= x1_i or y2_i <= y1_i:
        return 0.0
    
    intersection_area = (x2_i - x1_i) * (y2_i - y1_i)
    
    # Calculate union area
    area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
    area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
    union_area = area1 + area2 - intersection_area
    
    if union_area == 0:
        return 0.0
    
    return intersection_area / union_area


def bbox_area(bbox: BBox) -> float:
    """
    Calculate area of bounding box.
    
    Args:
        bbox: Bounding box [x1, y1, x2, y2]
        
    Returns:
        Area in pixels
    """
    x1, y1, x2, y2 = bbox
    return (x2 - x1) * (y2 - y1)


def expand_bbox(bbox: BBox, expand_ratio: float = 0.1, 
                img_width: Optional[int] = None, 
                img_height: Optional[int] = None) -> BBox:
    """
    Expand bounding box by a ratio.
    
    Args:
        bbox: Bounding box [x1, y1, x2, y2]
        expand_ratio: Ratio to expand (e.g., 0.1 = 10% expansion)
        img_width: Optional image width for bounds clipping
        img_height: Optional image height for bounds clipping
        
    Returns:
        Expanded bounding box
    """
    x1, y1, x2, y2 = bbox
    width = x2 - x1
    height = y2 - y1
    
    expand_w = width * expand_ratio
    expand_h = height * expand_ratio
    
    new_x1 = max(0, x1 - expand_w)
    new_y1 = max(0, y1 - expand_h)
    new_x2 = x2 + expand_w
    new_y2 = y2 + expand_h
    
    if img_width is not None:
        new_x2 = min(img_width, new_x2)
    
    if img_height is not None:
        new_y2 = min(img_height, new_y2)
    
    return [new_x1, new_y1, new_x2, new_y2]


def clip_bbox(bbox: BBox, img_width: int, img_height: int) -> BBox:
    """
    Clip bounding box to image boundaries.
    
    Args:
        bbox: Bounding box [x1, y1, x2, y2]
        img_width: Image width
        img_height: Image height
        
    Returns:
        Clipped bounding box
    """
    x1, y1, x2, y2 = bbox
    return [
        max(0, min(x1, img_width)),
        max(0, min(y1, img_height)),
        max(0, min(x2, img_width)),
        max(0, min(y2, img_height))
    ]


def merge_bboxes(bboxes: List[BBox]) -> BBox:
    """
    Merge multiple bounding boxes into one encompassing box.
    
    Args:
        bboxes: List of bounding boxes
        
    Returns:
        Merged bounding box
    """
    if not bboxes:
        return [0, 0, 0, 0]
    
    x1 = min(bbox[0] for bbox in bboxes)
    y1 = min(bbox[1] for bbox in bboxes)
    x2 = max(bbox[2] for bbox in bboxes)
    y2 = max(bbox[3] for bbox in bboxes)
    
    return [x1, y1, x2, y2]


def bbox_center(bbox: BBox) -> Tuple[float, float]:
    """
    Calculate center point of bounding box.
    
    Args:
        bbox: Bounding box [x1, y1, x2, y2]
        
    Returns:
        (center_x, center_y)
    """
    x1, y1, x2, y2 = bbox
    return ((x1 + x2) / 2, (y1 + y2) / 2)


def sort_bboxes_by_position(bboxes: List[BBox], 
                           positions: Optional[List[int]] = None) -> List[int]:
    """
    Sort bounding boxes by vertical then horizontal position (reading order).
    
    Args:
        bboxes: List of bounding boxes
        positions: Optional list of original indices to track
        
    Returns:
        List of sorted indices
    """
    if not bboxes:
        return []
    
    if positions is None:
        positions = list(range(len(bboxes)))
    
    # Sort by y1 (top position) first, then by x1 (left position)
    sorted_indices = sorted(positions, key=lambda i: (bboxes[i][1], bboxes[i][0]))
    
    return sorted_indices

