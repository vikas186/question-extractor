"""
Gemini OCR service with LangChain integration.
Uses Google's Gemini Vision API for extracting text, equations, and diagrams from images.
"""

import base64
import json
import logging
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
import re
from PIL import Image

import google.generativeai as genai
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage

logger = logging.getLogger(__name__)


class GeminiOCRService:
    """OCR service using Gemini Vision API with LangChain."""
    
    def __init__(self, api_key: str, model: str = "gemini-1.5-pro",
                 prompt_file: str = "paper_extractor/prompts/gemini_page_ocr_prompt_v2.txt",
                 max_retries: int = 5, retry_delay: int = 2):
        """
        Initialize Gemini OCR service.
        
        Args:
            api_key: Google API key
            model: Gemini model name (gemini-1.5-pro or gemini-1.5-flash)
            prompt_file: Path to OCR prompt template
            max_retries: Maximum number of retry attempts
            retry_delay: Delay between retries in seconds
        """
        self.api_key = api_key
        self.model_name = model
        self.prompt_file = Path(prompt_file)
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        
        # Initialize direct Gemini API (faster and more reliable)
        genai.configure(api_key=api_key)
        self.direct_model = genai.GenerativeModel(model)
        
        # Keep LangChain as fallback
        self.llm = ChatGoogleGenerativeAI(
            model=model,
            google_api_key=api_key,
            temperature=0.1,
            convert_system_to_human=True,
            timeout=120,
            max_retries=5
        )
        
        # Load prompt template
        self.prompt_template = self._load_prompt()
        
        logger.info(f"Initialized Gemini OCR with model: {model} (using direct API)")

    
    def _load_prompt(self) -> str:
        """Load OCR prompt template from file."""
        if not self.prompt_file.exists():
            raise FileNotFoundError(f"Prompt file not found: {self.prompt_file}")
        
        with open(self.prompt_file, 'r', encoding='utf-8') as f:
            prompt = f.read()
        
        logger.debug(f"Loaded prompt from: {self.prompt_file}")
        return prompt
    
    def _encode_image(self, image_path: str) -> str:
        """
        Encode image to base64 string.
        
        Args:
            image_path: Path to image file
            
        Returns:
            Base64 encoded string
        """
        with open(image_path, 'rb') as img_file:
            return base64.b64encode(img_file.read()).decode('utf-8')
    
    def _sanitize_json_string(self, text: str) -> str:
        """
        Sanitize JSON string by fixing common escape sequence issues.
        
        Args:
            text: Raw JSON string
            
        Returns:
            Sanitized JSON string
        """
        # Fix invalid escape sequences like \( \) \[ \] that should be \\( \\) \\[ \\]
        # These often appear in LaTeX equations
        invalid_escapes = [
            (r'\\(?!["\\/bfnrtu])', r'\\\\'),  # Fix invalid escape sequences
            (r'\\\(', r'\\\\('),  # LaTeX delimiters
            (r'\\\)', r'\\\\)'),
            (r'\\\[', r'\\\\['),
            (r'\\\]', r'\\\\]'),
            (r'\\=', r'\\\\='),   # Math operators
            (r'\\times', r'\\\\times'),
            (r'\\div', r'\\\\div'),
            (r'\\frac', r'\\\\frac'),
            (r'\\sqrt', r'\\\\sqrt'),
            (r'\\sum', r'\\\\sum'),
            (r'\\int', r'\\\\int'),
            (r'\\pm', r'\\\\pm'),
            (r'\\le', r'\\\\le'),
            (r'\\ge', r'\\\\ge'),
            (r'\\ne', r'\\\\ne'),
            (r'\\approx', r'\\\\approx'),
            (r'\\alpha', r'\\\\alpha'),
            (r'\\beta', r'\\\\beta'),
            (r'\\gamma', r'\\\\gamma'),
            (r'\\theta', r'\\\\theta'),
            (r'\\pi', r'\\\\pi'),
        ]
        
        for pattern, replacement in invalid_escapes:
            text = re.sub(pattern, replacement, text)
        
        return text
    
    def _parse_json_response(self, response_text: str) -> Dict[str, Any]:
        """
        Parse JSON from response text, handling various formats and escape issues.
        
        Args:
            response_text: Raw response text from Gemini
            
        Returns:
            Parsed JSON dictionary
        """
        # Remove markdown code blocks if present
        response_text = response_text.strip()
        
        # Handle ```json ... ``` blocks
        if response_text.startswith("```"):
            # Extract content between code blocks
            match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', response_text, re.DOTALL)
            if match:
                response_text = match.group(1).strip()
        
        # Sanitize JSON string to fix escape sequences
        response_text = self._sanitize_json_string(response_text)
        
        try:
            return json.loads(response_text)
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}")
            logger.debug(f"Response text: {response_text[:500]}...")
            
            # Try to extract JSON object using regex
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                try:
                    sanitized = self._sanitize_json_string(json_match.group(0))
                    return json.loads(sanitized)
                except json.JSONDecodeError:
                    pass
            
            raise ValueError(f"Could not parse JSON from response: {e}")
    
    def extract_from_image(self, image_path: str, page_number: int = 1) -> Dict[str, Any]:
        """
        Extract structured data from a single page image using direct Gemini API.
        
        Args:
            image_path: Path to page image
            page_number: Page number for metadata
            
        Returns:
            Extracted data dictionary
            
        Raises:
            Exception: If extraction fails after all retries
        """
        logger.info(f"Processing page {page_number}: {image_path}")
        
        # Load image directly
        img = Image.open(image_path)
        
        # Retry loop
        last_error = None
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.debug(f"Attempt {attempt}/{self.max_retries}")
                
                # Use direct Gemini API (faster, no timeout issues)
                response = self.direct_model.generate_content([
                    self.prompt_template,
                    img
                ])
                
                # Parse response
                result = self._parse_json_response(response.text)
                
                # Ensure page number is set
                result["page"] = page_number
                
                # Validate result structure
                self._validate_result(result)
                
                logger.info(f"Successfully extracted {len(result.get('items', []))} items from page {page_number}")
                return result
                
            except Exception as e:
                last_error = e
                logger.warning(f"Attempt {attempt} failed: {e}")
                
                if attempt < self.max_retries:
                    sleep_time = self.retry_delay * (2 ** (attempt - 1))  # Exponential backoff
                    logger.info(f"Retrying in {sleep_time} seconds...")
                    time.sleep(sleep_time)
        
        # All retries failed
        error_msg = f"Failed to extract from page {page_number} after {self.max_retries} attempts: {last_error}"
        logger.error(error_msg)
        raise Exception(error_msg)
    
    def extract_batch(self, image_paths: List[str], 
                     start_page: int = 1) -> List[Dict[str, Any]]:
        """
        Extract data from multiple page images.
        
        Args:
            image_paths: List of image file paths
            start_page: Starting page number
            
        Returns:
            List of extracted data dictionaries
        """
        results = []
        
        for idx, image_path in enumerate(image_paths):
            page_number = start_page + idx
            try:
                result = self.extract_from_image(image_path, page_number)
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to process page {page_number}: {e}")
                # Create empty result for failed page
                results.append({
                    "page": page_number,
                    "error": str(e),
                    "items": []
                })
        
        return results
    
    def _validate_result(self, result: Dict[str, Any]) -> None:
        """
        Validate extraction result structure.
        
        Args:
            result: Extraction result dictionary
            
        Raises:
            ValueError: If result structure is invalid
        """
        if "page" not in result:
            raise ValueError("Missing 'page' field in result")
        
        if "items" not in result:
            raise ValueError("Missing 'items' field in result")
        
        if not isinstance(result["items"], list):
            raise ValueError("'items' must be a list")
        
        # Validate each item
        for idx, item in enumerate(result["items"]):
            if "type" not in item:
                raise ValueError(f"Item {idx} missing 'type' field")
            
            valid_types = ["text", "equation", "diagram", "table"]
            if item["type"] not in valid_types:
                raise ValueError(f"Item {idx} has invalid type: {item['type']}")


class GeminiOCRWithFallback:
    """
    Gemini OCR service with fallback strategies for robust extraction.
    """
    
    def __init__(self, api_key: str, model: str = "gemini-1.5-pro",
                 prompt_file: str = "paper_extractor/prompts/gemini_page_ocr_prompt.txt"):
        """
        Initialize OCR service with fallback.
        
        Args:
            api_key: Google API key
            model: Gemini model name
            prompt_file: Path to prompt template
        """
        self.primary_service = GeminiOCRService(
            api_key=api_key,
            model=model,
            prompt_file=prompt_file,
            max_retries=5
        )
        
        # Could initialize fallback service with different model or settings
        self.fallback_service = None
        
    def extract_from_image(self, image_path: str, page_number: int = 1) -> Dict[str, Any]:
        """
        Extract data with fallback if primary extraction fails.
        
        Args:
            image_path: Path to image
            page_number: Page number
            
        Returns:
            Extracted data
        """
        try:
            return self.primary_service.extract_from_image(image_path, page_number)
        except Exception as e:
            logger.warning(f"Primary extraction failed: {e}")
            
            if self.fallback_service:
                logger.info("Attempting fallback extraction...")
                return self.fallback_service.extract_from_image(image_path, page_number)
            else:
                raise


def create_ocr_service(api_key: str, model: str = "gemini-1.5-pro",
                      prompt_file: str = "paper_extractor/prompts/gemini_page_ocr_prompt.txt") -> GeminiOCRService:
    """
    Factory function to create OCR service.
    
    Args:
        api_key: Google API key
        model: Gemini model name
        prompt_file: Path to prompt template
        
    Returns:
        Initialized GeminiOCRService
    """
    return GeminiOCRService(api_key=api_key, model=model, prompt_file=prompt_file)

