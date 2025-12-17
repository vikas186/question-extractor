"""
Pydantic models for request/response validation.
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel


class EquationModel(BaseModel):
    """Model for equation data."""
    latex: str
    position: Optional[List[float]] = None


class DiagramModel(BaseModel):
    """Model for diagram data."""
    image_path: str
    bbox: Optional[List[float]] = None
    description: Optional[str] = ""


class TableModel(BaseModel):
    """Model for table data."""
    content: str
    bbox: Optional[List[float]] = None


class QuestionModel(BaseModel):
    """Model for question data."""
    id: str
    page: int
    question_no: str
    text: str
    position: Optional[List[float]] = None
    equations: List[EquationModel] = []
    diagrams: List[DiagramModel] = []
    tables: List[TableModel] = []


class ExtractionMetadata(BaseModel):
    """Model for extraction metadata."""
    dpi: int
    model: str
    timestamp: str
    total_questions: int
    total_diagrams: int


class ValidationSummary(BaseModel):
    """Model for validation results."""
    valid: bool
    total_errors: int
    total_warnings: int
    errors: List[str] = []
    warnings: List[str] = []


class ExtractionResponse(BaseModel):
    """Model for extraction API response."""
    success: bool
    extraction_id: str
    source_pdf: str
    total_pages: int
    questions: List[QuestionModel]
    extraction_metadata: ExtractionMetadata
    validation: Optional[ValidationSummary] = None
    error: Optional[str] = None


class ErrorResponse(BaseModel):
    """Model for error responses."""
    success: bool = False
    error: str
    details: Optional[str] = None
