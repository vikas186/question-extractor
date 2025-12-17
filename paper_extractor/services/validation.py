"""
Validation service for ensuring extraction completeness and accuracy.
Validates question sequences, missing elements, and data integrity.
"""

import re
import logging
from typing import List, Dict, Any, Set, Tuple, Optional
from collections import defaultdict

logger = logging.getLogger(__name__)


class ValidationReport:
    """Container for validation results."""
    
    def __init__(self):
        self.warnings: List[str] = []
        self.errors: List[str] = []
        self.info: List[str] = []
        self.pages_to_reprocess: Set[int] = set()
    
    def add_warning(self, message: str, page: Optional[int] = None):
        """Add a warning message."""
        if page:
            message = f"Page {page}: {message}"
        self.warnings.append(message)
        logger.warning(message)
    
    def add_error(self, message: str, page: Optional[int] = None):
        """Add an error message."""
        if page:
            message = f"Page {page}: {message}"
        self.errors.append(message)
        logger.error(message)
    
    def add_info(self, message: str):
        """Add an info message."""
        self.info.append(message)
        logger.info(message)
    
    def flag_page_for_reprocessing(self, page: int, reason: str):
        """Flag a page for reprocessing."""
        self.pages_to_reprocess.add(page)
        self.add_error(f"Flagged for reprocessing: {reason}", page)
    
    def is_valid(self) -> bool:
        """Check if validation passed (no errors)."""
        return len(self.errors) == 0
    
    def get_summary(self) -> Dict[str, Any]:
        """Get validation summary."""
        return {
            "valid": self.is_valid(),
            "total_warnings": len(self.warnings),
            "total_errors": len(self.errors),
            "pages_to_reprocess": list(self.pages_to_reprocess),
            "warnings": self.warnings,
            "errors": self.errors,
            "info": self.info
        }
    
    def __str__(self) -> str:
        """String representation."""
        lines = ["\n=== Validation Report ==="]
        lines.append(f"Status: {'PASSED' if self.is_valid() else 'FAILED'}")
        lines.append(f"Errors: {len(self.errors)}")
        lines.append(f"Warnings: {len(self.warnings)}")
        
        if self.errors:
            lines.append("\nErrors:")
            for error in self.errors:
                lines.append(f"  - {error}")
        
        if self.warnings:
            lines.append("\nWarnings:")
            for warning in self.warnings:
                lines.append(f"  - {warning}")
        
        if self.pages_to_reprocess:
            lines.append(f"\nPages to reprocess: {sorted(self.pages_to_reprocess)}")
        
        return "\n".join(lines)


class QuestionValidator:
    """Validates question extraction and sequencing."""
    
    def __init__(self):
        self.question_pattern = re.compile(r'(\d+)(?:\s*[.)]?\s*)?(?:\(([a-z]|[ivx]+|\d+)\))?', re.IGNORECASE)
    
    def extract_question_numbers(self, extracted_data: List[Dict[str, Any]]) -> Dict[int, List[str]]:
        """
        Extract all question numbers from extracted data.
        
        Args:
            extracted_data: List of page extraction results
            
        Returns:
            Dictionary mapping page numbers to lists of question numbers
        """
        questions_by_page = defaultdict(list)
        
        for page_data in extracted_data:
            page = page_data.get("page", 0)
            items = page_data.get("items", [])
            
            for item in items:
                if item.get("type") == "text":
                    question_no = item.get("question_no")
                    if question_no:
                        questions_by_page[page].append(question_no)
        
        return dict(questions_by_page)
    
    def validate_question_sequence(self, questions: List[str], 
                                   report: ValidationReport, page: int) -> None:
        """
        Validate that questions are in proper sequence.
        
        Args:
            questions: List of question numbers
            report: Validation report to update
            page: Page number
        """
        if not questions:
            report.add_warning("No questions found", page)
            return
        
        # Parse question numbers
        parsed = []
        for q in questions:
            match = self.question_pattern.search(str(q))
            if match:
                main = int(match.group(1))
                sub = match.group(2) or ""
                parsed.append((main, sub, q))
        
        if not parsed:
            report.add_warning(f"Could not parse question numbers: {questions}", page)
            return
        
        # Check for duplicates
        seen = set()
        for _, _, q in parsed:
            if q in seen:
                report.add_error(f"Duplicate question number: {q}", page)
            seen.add(q)
        
        # Check sequence (allow some flexibility for sub-questions)
        prev_main = 0
        for main, sub, q in parsed:
            if main < prev_main:
                report.add_warning(f"Question sequence may be out of order: {q}", page)
            prev_main = main
    
    def check_completeness(self, all_questions: Dict[int, List[str]], 
                          report: ValidationReport) -> None:
        """
        Check if question sequence is complete across all pages.
        
        Args:
            all_questions: Dictionary of questions by page
            report: Validation report to update
        """
        # Collect all main question numbers
        all_main_numbers = set()
        for questions in all_questions.values():
            for q in questions:
                match = self.question_pattern.search(str(q))
                if match:
                    all_main_numbers.add(int(match.group(1)))
        
        if not all_main_numbers:
            report.add_error("No questions extracted from document")
            return
        
        # Check for gaps
        min_q = min(all_main_numbers)
        max_q = max(all_main_numbers)
        expected = set(range(min_q, max_q + 1))
        missing = expected - all_main_numbers
        
        if missing:
            report.add_warning(f"Possible missing questions: {sorted(missing)}")
        
        report.add_info(f"Found questions: {min_q} to {max_q} ({len(all_main_numbers)} total)")


class ContentValidator:
    """Validates content extraction completeness."""
    
    def validate_items(self, page_data: Dict[str, Any], 
                      report: ValidationReport) -> None:
        """
        Validate items extracted from a page.
        
        Args:
            page_data: Page extraction data
            report: Validation report to update
        """
        page = page_data.get("page", 0)
        items = page_data.get("items", [])
        
        if not items:
            report.add_error("No items extracted from page", page)
            report.flag_page_for_reprocessing(page, "No items extracted")
            return
        
        # Count item types
        type_counts = defaultdict(int)
        for item in items:
            item_type = item.get("type", "unknown")
            type_counts[item_type] += 1
        
        # Check for errors in extraction
        if "error" in page_data:
            report.add_error(f"Extraction error: {page_data['error']}", page)
            report.flag_page_for_reprocessing(page, "Extraction error")
        
        # Validate item structure
        for idx, item in enumerate(items):
            if "type" not in item:
                report.add_error(f"Item {idx} missing type field", page)
            
            # Validate diagrams have bboxes
            if item.get("type") in ["diagram", "table"]:
                if "bbox" not in item:
                    report.add_warning(f"Diagram/table missing bbox", page)
            
            # Validate equations have LaTeX
            if item.get("type") == "equation":
                if not item.get("latex"):
                    report.add_warning(f"Equation missing LaTeX content", page)
        
        report.add_info(f"Page {page}: {len(items)} items ({dict(type_counts)})")
    
    def check_diagram_references(self, page_data: Dict[str, Any],
                                extracted_diagrams: List[Dict[str, Any]],
                                report: ValidationReport) -> None:
        """
        Check if diagrams referenced in text are extracted.
        
        Args:
            page_data: Page extraction data
            extracted_diagrams: List of extracted diagrams
            report: Validation report to update
        """
        page = page_data.get("page", 0)
        items = page_data.get("items", [])
        
        # Look for diagram references in text
        diagram_references = []
        for item in items:
            if item.get("type") == "text":
                content = item.get("content", "")
                # Look for common diagram reference patterns
                if re.search(r'(diagram|figure|fig\.|image|illustration)', content, re.IGNORECASE):
                    diagram_references.append(content[:100])
        
        # Count diagrams found
        diagram_count = sum(1 for item in items if item["type"] == "diagram")
        extracted_count = len(extracted_diagrams)
        
        if diagram_references and diagram_count == 0:
            report.add_warning(
                f"Text references diagrams but none detected: {diagram_references[0]}...", 
                page
            )
        
        if diagram_count != extracted_count:
            report.add_warning(
                f"Diagram count mismatch: {diagram_count} detected, {extracted_count} extracted",
                page
            )


class SequenceValidator:
    """Validates that extraction maintains proper sequence."""
    
    def validate_sequence_order(self, page_data: Dict[str, Any],
                               report: ValidationReport) -> None:
        """
        Validate that items maintain sequence order.
        
        Args:
            page_data: Page extraction data
            report: Validation report to update
        """
        page = page_data.get("page", 0)
        items = page_data.get("items", [])
        
        # Check if items have sequence_order field
        has_sequence = all("sequence_order" in item for item in items)
        
        if not has_sequence:
            report.add_warning("Items missing sequence_order field", page)
            return
        
        # Check for sequence gaps or duplicates
        orders = [item["sequence_order"] for item in items]
        
        # Check for duplicates
        if len(orders) != len(set(orders)):
            report.add_warning("Duplicate sequence orders found", page)
        
        # Check if ordered
        if orders != sorted(orders):
            report.add_warning("Items not in sequence order", page)
    
    def validate_page_order(self, extracted_data: List[Dict[str, Any]],
                           report: ValidationReport) -> None:
        """
        Validate that pages are in correct order.
        
        Args:
            extracted_data: List of page extraction results
            report: Validation report to update
        """
        page_numbers = [page_data.get("page", 0) for page_data in extracted_data]
        
        if not page_numbers:
            report.add_error("No pages in extracted data")
            return
        
        # Check for missing pages
        min_page = min(page_numbers)
        max_page = max(page_numbers)
        expected = set(range(min_page, max_page + 1))
        actual = set(page_numbers)
        missing = expected - actual
        
        if missing:
            report.add_error(f"Missing pages: {sorted(missing)}")
        
        # Check for duplicates
        if len(page_numbers) != len(actual):
            report.add_error("Duplicate page numbers found")
        
        # Check if in order
        if page_numbers != sorted(page_numbers):
            report.add_warning("Pages not in sequential order")


class ExtractionValidator:
    """Main validator that orchestrates all validation checks."""
    
    def __init__(self):
        self.question_validator = QuestionValidator()
        self.content_validator = ContentValidator()
        self.sequence_validator = SequenceValidator()
    
    def validate(self, extracted_data: List[Dict[str, Any]],
                extracted_diagrams: Optional[Dict[int, List[Dict[str, Any]]]] = None) -> ValidationReport:
        """
        Perform comprehensive validation of extracted data.
        
        Args:
            extracted_data: List of page extraction results
            extracted_diagrams: Optional dict mapping pages to extracted diagrams
            
        Returns:
            ValidationReport with results
        """
        report = ValidationReport()
        
        if not extracted_data:
            report.add_error("No data to validate")
            return report
        
        logger.info(f"Validating {len(extracted_data)} pages")
        
        # Validate page order
        self.sequence_validator.validate_page_order(extracted_data, report)
        
        # Validate each page
        for page_data in extracted_data:
            page = page_data.get("page", 0)
            
            # Validate content
            self.content_validator.validate_items(page_data, report)
            
            # Validate sequence order
            self.sequence_validator.validate_sequence_order(page_data, report)
            
            # Validate diagrams
            if extracted_diagrams and page in extracted_diagrams:
                self.content_validator.check_diagram_references(
                    page_data, extracted_diagrams[page], report
                )
        
        # Validate questions across all pages
        all_questions = self.question_validator.extract_question_numbers(extracted_data)
        for page, questions in all_questions.items():
            self.question_validator.validate_question_sequence(questions, report, page)
        
        self.question_validator.check_completeness(all_questions, report)
        
        logger.info(f"Validation complete: {len(report.errors)} errors, {len(report.warnings)} warnings")
        
        return report


def validate_extraction(extracted_data: List[Dict[str, Any]], 
                       extracted_diagrams: Optional[Dict[int, List[Dict[str, Any]]]] = None) -> ValidationReport:
    """
    Convenience function to validate extraction results.
    
    Args:
        extracted_data: List of page extraction results
        extracted_diagrams: Optional dict mapping pages to extracted diagrams
        
    Returns:
        ValidationReport
    """
    validator = ExtractionValidator()
    return validator.validate(extracted_data, extracted_diagrams)

