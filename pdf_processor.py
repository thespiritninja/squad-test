from pdf2image import convert_from_path
import pytesseract
from pathlib import Path
from typing import List
from PIL import Image

from interfaces import PDFProcessorInterface
from config import Config


class OCRPDFProcessor(PDFProcessorInterface):
    """PDF processor using OCR following Single Responsibility Principle."""
    
    def __init__(self, config: Config):
        self.config = config
        self._validate_dependencies()
    
    def _validate_dependencies(self) -> None:
        """Validate that required dependencies are available."""
        try:
            pytesseract.get_tesseract_version()
        except Exception as e:
            raise RuntimeError(f"Tesseract not found. Please install tesseract-ocr: {e}")
    
    def extract_text(self, pdf_path: Path) -> str:
        """Extract text from PDF using OCR."""
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        try:
            # Convert PDF to images
            images = self._convert_pdf_to_images(pdf_path)
            
            # Extract text from each page
            extracted_texts = []
            for page_num, image in enumerate(images, 1):
                page_text = self._extract_text_from_image(image, page_num)
                if page_text.strip():
                    extracted_texts.append(f"Page {page_num}:\n{page_text}")
            
            full_text = "\n\n".join(extracted_texts)
            
            if not full_text.strip():
                raise ValueError("No text could be extracted from the PDF")
                
            return full_text
            
        except Exception as e:
            raise RuntimeError(f"PDF text extraction failed: {e}")
    
    def _convert_pdf_to_images(self, pdf_path: Path) -> List[Image.Image]:
        """Convert PDF pages to images."""
        try:
            images = convert_from_path(
                str(pdf_path),
                dpi=300,  # High DPI for better OCR accuracy
                first_page=1,
                last_page=None,
                fmt='RGB'
            )
            
            if not images:
                raise ValueError("PDF conversion resulted in no images")
                
            return images
            
        except Exception as e:
            raise RuntimeError(f"PDF to image conversion failed: {e}")
    
    def _extract_text_from_image(self, image: Image.Image, page_num: int) -> str:
        """Extract text from a single image using OCR."""
        try:
            # Preprocess image for better OCR results (Optional but did this as wasnt getting good results)
            processed_image = self._preprocess_image(image)
            
            # Extract text using pytesseract
            text = pytesseract.image_to_string(
                processed_image,
                config=self.config.tesseract_config,
                lang='eng'
            )
            
            return self._clean_extracted_text(text)
            
        except Exception as e:
            print(f"OCR failed for page {page_num}: {e}")
            return ""
    
    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """Preprocess image to improve OCR accuracy."""
        try:
            # Convert to grayscale for better OCR
            if image.mode != 'L':
                image = image.convert('L')
            
            return image
            
        except Exception:
            # Return original image if preprocessing fails
            return image
    
    def _clean_extracted_text(self, text: str) -> str:
        """Clean and normalize extracted text."""
        if not text:
            return ""
        
        # Remove excessive whitespace
        lines = [line.strip() for line in text.split('\n')]
        cleaned_lines = [line for line in lines if line]
        
        # Join lines with single newlines
        cleaned_text = '\n'.join(cleaned_lines)
        
        return cleaned_text