#!/usr/bin/env python3
"""
Squad Health Assessment: PDF Data Extraction & LLM Analysis
Main orchestrator following SOLID principles and clean code practices.
"""

import sys
from pathlib import Path
import logging
import time
from typing import Optional

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from config import Config
from web_driver import SeleniumWebDriver
from pdf_processor import OCRPDFProcessor
from llm_analyzer import GeminiAnalyzer


class PDFAnalysisOrchestrator:
    """Main orchestrator class following Single Responsibility Principle."""
    
    def __init__(self, config: Config):
        self.config = config
        self.web_driver: Optional[SeleniumWebDriver] = None
        self.pdf_processor: Optional[OCRPDFProcessor] = None
        self.llm_analyzer: Optional[GeminiAnalyzer] = None
        self._setup_logging()
    
    def _setup_logging(self) -> None:
        """Setup logging configuration."""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('squad_assessment.log'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def run(self) -> bool:
        """Execute the complete workflow."""
        try:
            self.logger.info("Starting Squad Health Assessment workflow")
            
            # Validate configuration
            if not self.config.validate():
                self.logger.error("Configuration validation failed")
                return False
            
            # Initialize components
            self._initialize_components()
            
            # Execute workflow steps
            pdf_path = self._download_pdf()
            extracted_text = self._extract_text_from_pdf(pdf_path)
            success = self._handle_dynamic_form(extracted_text)
            
            if success:
                self.logger.info("Workflow completed successfully")
                return True
            else:
                self.logger.error("Workflow failed during form submission")
                return False
                
        except Exception as e:
            self.logger.error(f"Workflow failed: {e}")
            return False
        finally:
            self._cleanup()
    
    def _initialize_components(self) -> None:
        """Initialize all workflow components."""
        self.logger.info("Initializing components")
        
        self.web_driver = SeleniumWebDriver(self.config)
        self.pdf_processor = OCRPDFProcessor(self.config)
        self.llm_analyzer = GeminiAnalyzer(self.config)
        
        self.logger.info("Components initialized successfully")
    
    def _download_pdf(self) -> Path:
        """Download PDF from the target website."""
        self.logger.info(f"Navigating to {self.config.target_url}")
        
        if not self.web_driver.navigate_to_page(self.config.target_url):
            raise RuntimeError("Failed to navigate to target page")
        
        download_path = Path("downloads") / "interview.pdf"
        # download_path.parent.mkdir(exist_ok=True)
        
        self.logger.info("Downloading PDF")
        # Commenting this bit as not able to resolve cloudfare iframe challenge
        # pdf_path = self.web_driver.download_pdf(download_path)
        
        # if not pdf_path or not pdf_path.exists():
        #     raise RuntimeError("PDF download failed")
        
        # self.logger.info(f"PDF downloaded successfully: {pdf_path}")
        return download_path
    
    def _extract_text_from_pdf(self, pdf_path: Path) -> str:
        """Extract text from the downloaded PDF."""
        self.logger.info("Extracting text from PDF using OCR")
        
        extracted_text = self.pdf_processor.extract_text(pdf_path)
        
        if not extracted_text.strip():
            raise ValueError("No text could be extracted from PDF")
        
        self.logger.info(f"Text extracted successfully ({len(extracted_text)} characters)")
        return extracted_text
    
    def _extract_form_questions(self) -> list:
        """Extract form questions from the website."""
        self.logger.info("Extracting form questions")
        
        questions = self.web_driver.extract_form_questions()
        
        if not questions:
            raise ValueError("No form questions found on the page")
        
        self.logger.info(f"Found {len(questions)} form questions")
        return questions
    
    def _analyze_and_generate_answers(self, text: str, questions: list) -> dict:
        """Analyze text and generate answers using LLM."""
        self.logger.info("Analyzing text and generating answers using Gemini")
        
        answers = self.llm_analyzer.analyze_text_and_answer_questions(text, questions)
        
        if not answers:
            raise ValueError("No answers could be generated")
        
        self.logger.info(f"Generated {len(answers)} answers")
        return answers
    
    def _submit_form(self, answers: dict) -> bool:
        """Submit the form with generated answers."""
        self.logger.info("Submitting form with generated answers")
        
        success = self.web_driver.fill_and_submit_form(answers)
        
        if success:
            self.logger.info("Form submitted successfully")
        else:
            self.logger.error("Form submission failed")
        
        return success
    
    def _handle_dynamic_form(self, extracted_text: str) -> bool:
        """Handle dynamic form with progressive question loading."""
        self.logger.info("Starting dynamic form handling")
        
        filled_questions = set()
        max_iterations = 5  # Safety limit
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            self.logger.info(f"Form iteration {iteration}")
            
            # Extract current visible questions
            current_questions = self._extract_form_questions()
            
            if not current_questions:
                self.logger.info("No questions found, attempting to submit")
                break
            
            # Find new questions that haven't been filled
            new_questions = []
            for question in current_questions:
                question_id = question.get('id') or question.get('name', '')
                if question_id and question_id not in filled_questions:
                    new_questions.append(question)
            
            if not new_questions:
                self.logger.info("No new questions found, attempting to submit")
                break
            
            self.logger.info(f"Found {len(new_questions)} new questions to fill")
            
            # Generate answers for new questions
            answers = self._analyze_and_generate_answers(extracted_text, new_questions)
            
            if not answers:
                self.logger.warning("No answers generated for new questions")
                break
            
            # Fill the new questions
            for question_id, answer in answers.items():
                if self._fill_single_question(question_id, answer):
                    filled_questions.add(question_id)
                    self.logger.info(f"Filled question: {question_id}")
                    time.sleep(1)
            
            # Check if more questions appeared
            time.sleep(2)  # Wait for potential new questions to appear
        
        # Final submit attempt
        return self._attempt_form_submission()
    
    def _fill_single_question(self, question_id: str, answer: str) -> bool:
        """Fill a single form question, handling text inputs, dropdowns, and other elements."""
        try:
            self.web_driver._switch_to_main_content()
            
            element = None
            
            # Try to find element by ID first
            try:
                element = self.web_driver.driver.find_element(By.ID, question_id)
            except NoSuchElementException:
                # Try to find by name
                try:
                    element = self.web_driver.driver.find_element(By.NAME, question_id)
                except NoSuchElementException:
                    self.logger.warning(f"Could not find form field: {question_id}")
                    return False
            
            if not element:
                return False
            
            # Determine element type and handle accordingly
            element_tag = element.tag_name.lower()
            element_type = element.get_attribute("type")
            
            self.logger.info(f"Filling {element_tag} element with type='{element_type}' for {question_id}")
            
            if element_tag == "select":
                # Handle dropdown/select elements
                return self._fill_dropdown(element, answer, question_id)
            elif element_tag == "input" and element_type in ["text", "email", "password", None]:
                # Handle text inputs
                return self._fill_text_input(element, answer)
            elif element_tag == "textarea":
                # Handle textarea
                return self._fill_text_input(element, answer)
            else:
                self.logger.warning(f"Unsupported element type: {element_tag} with type={element_type}")
                return False
            
        except Exception as e:
            self.logger.error(f"Failed to fill question {question_id}: {e}")
            return False
    
    def _fill_text_input(self, element, answer: str) -> bool:
        """Fill text input or textarea."""
        try:
            element.clear()
            element.send_keys(answer)
            return True
        except Exception as e:
            self.logger.error(f"Failed to fill text input: {e}")
            return False
    
    def _fill_dropdown(self, element, answer: str, question_id: str) -> bool:
        """Fill dropdown/select element by finding the best matching option."""
        try:
            select = Select(element)
            options = select.options
            
            self.logger.info(f"Dropdown {question_id} has {len(options)} options")
            
            # Print available options for debugging
            option_texts = [opt.text for opt in options]
            self.logger.info(f"Available options: {option_texts}")
            
            # Try exact match first
            for option in options:
                if option.text.lower().strip() == answer.lower().strip():
                    select.select_by_visible_text(option.text)
                    self.logger.info(f"Selected exact match: {option.text}")
                    return True
            
            # Try partial match
            answer_lower = answer.lower().strip()
            for option in options:
                option_text_lower = option.text.lower().strip()
                if answer_lower in option_text_lower or option_text_lower in answer_lower:
                    select.select_by_visible_text(option.text)
                    self.logger.info(f"Selected partial match: {option.text}")
                    return True
            
            # Try yes/no/true/false logic for boolean-like answers
            if answer_lower in ["yes", "true", "1", "new", "new medication"]:
                for option in options:
                    if option.text.lower().strip() in ["yes", "true", "new", "new medication"]:
                        select.select_by_visible_text(option.text)
                        self.logger.info(f"Selected boolean match (yes): {option.text}")
                        return True
            elif answer_lower in ["no", "false", "0", "existing", "existing medication"]:
                for option in options:
                    if option.text.lower().strip() in ["no", "false", "existing", "existing medication"]:
                        select.select_by_visible_text(option.text)
                        self.logger.info(f"Selected boolean match (no): {option.text}")
                        return True
            
            # If no match found, select the first meaningful option (skip empty/placeholder)
            for option in options[1:]:  # Skip first option which is often placeholder
                if option.text.strip() and option.text.strip() != "Select...":
                    select.select_by_visible_text(option.text)
                    self.logger.warning(f"No match found, selected default: {option.text}")
                    return True
            
            self.logger.error(f"Could not find suitable option for answer: {answer}")
            return False
            
        except Exception as e:
            self.logger.error(f"Failed to fill dropdown: {e}")
            return False
    
    
    def _attempt_form_submission(self) -> bool:
        """Attempt to submit the form."""
        try:
            self.web_driver._switch_to_main_content()
            
            submit_selectors = [
                "//button[@type='submit']",
                "//input[@type='submit']", 
                "//button[contains(text(), 'Submit')]",
                "//button[contains(text(), 'Send')]"
            ]
            
            for selector in submit_selectors:
                try:
                    submit_btn = self.web_driver.wait.until(
                        EC.element_to_be_clickable((By.XPATH, selector))
                    )
                    submit_btn.click()
                    self.logger.info("Form submitted successfully")
                    return True
                except TimeoutException:
                    continue
            
            self.logger.error("Submit button not found")
            return False
            
        except Exception as e:
            self.logger.error(f"Form submission failed: {e}")
            return False
    
    def _cleanup(self) -> None:
        """Cleanup resources."""
        self.logger.info("Cleaning up resources")
        
        if self.web_driver:
            self.web_driver.close()


def main():
    """Main entry point."""
    try:
        # Load configuration
        config = Config()
        
        # Create and run orchestrator
        orchestrator = PDFAnalysisOrchestrator(config)
        success = orchestrator.run()
        
        if success:
            print("Squad Health Assessment completed successfully!")
            sys.exit(0)
        else:
            print("Squad Health Assessment failed. Check logs for details.")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\nProcess interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()