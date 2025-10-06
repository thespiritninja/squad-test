from abc import ABC, abstractmethod
from typing import List, Dict, Any
from pathlib import Path


class WebDriverInterface(ABC):
    """Interface for web driver operations following Interface Segregation Principle."""
    
    @abstractmethod
    def navigate_to_page(self, url: str) -> bool:
        """Navigate to specified URL."""
        pass
    
    @abstractmethod
    def download_pdf(self, download_path: Path) -> Path:
        """Download PDF from current page."""
        pass
    
    @abstractmethod
    def extract_form_questions(self) -> List[Dict[str, Any]]:
        """Extract form questions from the page."""
        pass
    
    @abstractmethod
    def fill_and_submit_form(self, answers: Dict[str, str]) -> bool:
        """Fill form with answers and submit."""
        pass
    
    @abstractmethod
    def close(self) -> None:
        """Close the web driver."""
        pass


class PDFProcessorInterface(ABC):
    """Interface for PDF processing operations."""
    
    @abstractmethod
    def extract_text(self, pdf_path: Path) -> str:
        """Extract text from PDF file."""
        pass


class LLMAnalyzerInterface(ABC):
    """Interface for LLM analysis operations."""
    
    @abstractmethod
    def analyze_text_and_answer_questions(
        self, 
        text: str, 
        questions: List[Dict[str, Any]]
    ) -> Dict[str, str]:
        """Analyze text and generate answers for questions."""
        pass