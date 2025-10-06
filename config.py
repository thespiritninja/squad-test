from dataclasses import dataclass
from typing import Optional
import os
from dotenv import load_dotenv


@dataclass
class Config:
    """Configuration class following Single Responsibility Principle."""
    
    target_url: str = "https://staging.squadhealth.ai/interview"
    download_timeout: int = 30
    page_load_timeout: int = 60
    implicit_wait: int = 10
    
    # OCR Configuration
    tesseract_config: str = "--oem 3 --psm 6"
    
    # API Configuration
    gemini_api_key: Optional[str] = None
    
    def __post_init__(self):
        """Initialize API key from environment."""
        # Load environment variables from .env file
        load_dotenv()
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        
    def validate(self) -> bool:
        """Validate configuration settings."""
        return self.gemini_api_key is not None